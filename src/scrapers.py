from __future__ import annotations

import re
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import urljoin
from xml.etree import ElementTree

import pandas as pd
import requests
from bs4 import BeautifulSoup

from .config import LAPTOPS_URL, NEWS_FEEDS, REQUEST_HEADERS, TIMEOUT
from .storage import save_headlines_frame, load_price_store, append_laptop_snapshot

@dataclass(slots=True)
class NewsItem:
    feed: str
    title: str
    link: str
    published: str


@dataclass(slots=True)
class LaptopItem:
    name: str
    price: float
    previous_price: float | None
    price_change: float | None
    status: str
    description: str
    reviews: str
    rating: str
    link: str
    checked_at: str


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update(REQUEST_HEADERS)
    return session


def _parse_price(price_text: str) -> float:
    cleaned = price_text.replace("Â", "").replace("£", "").replace("$", "").strip()
    match = re.search(r"\d+\.?\d*", cleaned)
    if match:
        return float(match.group())
    raise ValueError(f"Could not parse price: {price_text}")


def fetch_news(feeds: Iterable[dict] | None = None, limit: int = 15) -> list[NewsItem]:
    feeds = list(feeds or NEWS_FEEDS)
    session = _session()
    all_items: list[NewsItem] = []

    for feed in feeds:
        response = session.get(feed["url"], timeout=TIMEOUT)
        response.raise_for_status()
        root = ElementTree.fromstring(response.content)
        channel = root.find("channel")
        if channel is None:
            continue

        for item in channel.findall("item")[:limit]:
            title = item.findtext("title", default="Untitled").strip()
            link = item.findtext("link", default="").strip()
            published = item.findtext("pubDate", default="").strip()

            all_items.append(
                NewsItem(
                    feed=feed["name"],
                    title=title,
                    link=link,
                    published=published,
                )
            )

    frame = news_items_to_frame(all_items)
    if not frame.empty:
        save_headlines_frame(frame)

    return all_items


def news_items_to_frame(items: list[NewsItem]) -> pd.DataFrame:
    if not items:
        return pd.DataFrame(columns=["feed", "title", "link", "published"])

    rows = []
    for item in items:
        if is_dataclass(item):
            rows.append(asdict(item))
        else:
            rows.append(
                {
                    key: getattr(item, key)
                    for key in dir(item)
                    if not key.startswith("_") and not callable(getattr(item, key))
                }
            )

    return pd.DataFrame(rows)


def fetch_laptops_webscraper() -> list[LaptopItem]:
    session = _session()
    response = session.get(LAPTOPS_URL, timeout=TIMEOUT)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    items = soup.select("div.thumbnail")

    store = load_price_store()
    known_laptops = store.get("laptops", {})

    laptops: list[LaptopItem] = []
    now_utc = datetime.now(timezone.utc).isoformat()

    for item in items:
        title_tag = item.select_one("a.title")
        price_tag = item.select_one("h4.price")
        description_tag = item.select_one("p.description")
        review_tag = item.select_one("p.review-count")
        rating_tag = item.select_one("div.ratings p[data-rating]")

        if not title_tag or not price_tag:
            continue

        name = title_tag.get("title", "").strip() or title_tag.get_text(strip=True)
        current_price = _parse_price(price_tag.get_text(strip=True))
        description = description_tag.get_text(" ", strip=True) if description_tag else ""
        reviews = review_tag.get_text(strip=True) if review_tag else ""
        rating = rating_tag.get("data-rating", "") if rating_tag else ""
        link = urljoin(LAPTOPS_URL, title_tag.get("href", ""))

        previous_price = known_laptops.get(name, {}).get("current_price")
        price_change = None if previous_price is None else round(current_price - previous_price, 2)

        if previous_price is None:
            status = "Baseline saved"
        elif current_price < previous_price:
            status = "Price dropped"
        elif current_price > previous_price:
            status = "Price increased"
        else:
            status = "No change"

        append_laptop_snapshot(
            name=name,
            current_price=current_price,
            previous_price=previous_price,
        )

        laptops.append(
            LaptopItem(
                name=name,
                price=current_price,
                previous_price=previous_price,
                price_change=price_change,
                status=status,
                description=description,
                reviews=reviews,
                rating=rating,
                link=link,
                checked_at=now_utc,
            )
        )

    return laptops


def laptop_items_to_frame(items: list[LaptopItem]) -> pd.DataFrame:
    if not items:
        return pd.DataFrame(columns=["name", "price", "description", "reviews", "rating", "link", "checked_at"])

    rows = []
    for item in items:
        if is_dataclass(item):
            rows.append(asdict(item))
        else:
            rows.append(
                {
                    key: getattr(item, key)
                    for key in dir(item)
                    if not key.startswith("_") and not callable(getattr(item, key))
                }
            )

    frame = pd.DataFrame(rows).sort_values("price", ascending=True)
    frame["checked_at"] = pd.to_datetime(frame["checked_at"], errors="coerce", utc=True)
    return frame