from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from src.config import HEADLINES_CSV_PATH, LAPTOPS_URL
from src.scrapers import (
    fetch_laptops_webscraper,
    fetch_news,
    laptop_items_to_frame,
    news_items_to_frame,
)
from src.storage import ensure_data_files, load_headlines_frame

st.set_page_config(
    page_title="Laptop Price & News Monitor",
    page_icon="💻",
    layout="wide",
)

ensure_data_files()


@st.cache_data(ttl=900, show_spinner=False)
def cached_news_scan(limit: int) -> pd.DataFrame:
    return news_items_to_frame(fetch_news(limit=limit))


@st.cache_data(ttl=900, show_spinner=False)
def cached_laptop_scan() -> pd.DataFrame:
    return laptop_items_to_frame(fetch_laptops_webscraper())


def refresh_all(news_limit: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    cached_news_scan.clear()
    cached_laptop_scan.clear()

    news_df = cached_news_scan(news_limit)
    laptops_df = cached_laptop_scan()

    return news_df, laptops_df


def money_usd(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"${value:,.2f}"


def build_summary(laptops_df: pd.DataFrame) -> None:
    total_laptops = len(laptops_df)
    min_price = float(laptops_df["price"].min()) if not laptops_df.empty else 0.0
    max_price = float(laptops_df["price"].max()) if not laptops_df.empty else 0.0
    avg_price = float(laptops_df["price"].mean()) if not laptops_df.empty else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Laptops found", total_laptops)
    c2.metric("Cheapest", money_usd(min_price))
    c3.metric("Most expensive", money_usd(max_price))
    c4.metric("Average price", money_usd(avg_price))


def render_news(news_df: pd.DataFrame) -> None:
    st.subheader("Latest headlines")
    if news_df.empty:
        st.info("No headlines yet. Refresh the dashboard to fetch the RSS feed.")
        return

    display_df = news_df.copy()
    if "published" in display_df.columns:
        parsed = pd.to_datetime(display_df["published"], errors="coerce", utc=True)
        display_df["published"] = parsed.dt.tz_convert("Africa/Cairo").dt.strftime("%Y-%m-%d %I:%M %p")

    keyword = st.text_input("Filter headlines", placeholder="AI, startup, Python...")
    filtered = display_df.copy()
    if keyword:
        filtered = filtered[filtered["title"].str.contains(keyword, case=False, na=False)]

    st.dataframe(filtered, use_container_width=True, hide_index=True)

    for row in filtered.head(8).itertuples(index=False):
        with st.container(border=True):
            st.markdown(f"**{row.title}**")
            st.caption(f"{row.feed} • {row.published}")
            st.link_button("Open story", row.link)


def render_laptop_comparison(laptops_df: pd.DataFrame) -> None:
    st.subheader("Laptop price comparison")

    if laptops_df.empty:
        st.info("No laptop data yet. Click refresh in the sidebar.")
        return

    display_df = laptops_df.copy()

    # time formatting
    display_df["checked_at"] = pd.to_datetime(display_df["checked_at"], errors="coerce", utc=True)
    display_df["checked_at"] = display_df["checked_at"].dt.tz_convert("Africa/Cairo")
    display_df["checked_at"] = display_df["checked_at"].dt.strftime("%Y-%m-%d %I:%M %p (Cairo)")

    # normalize rating to numeric if possible
    display_df["rating_num"] = pd.to_numeric(display_df["rating"], errors="coerce")

    # ---------- filters / controls ----------
    c1, c2 = st.columns([2, 1])

    with c1:
        search_term = st.text_input("Search by laptop name", placeholder="Type laptop name...")

    with c2:
        sort_option = st.selectbox(
            "Sort by price",
            options=[
                "Price: Low to High",
                "Price: High to Low",
                "Name: A to Z",
                "Name: Z to A",
            ],
        )

    c3, c4 = st.columns([1, 1])

    with c3:
        rating_options = sorted(
            [int(x) for x in display_df["rating_num"].dropna().unique().tolist()]
        )
        selected_ratings = st.multiselect(
            "Filter by rating",
            options=rating_options,
            default=rating_options,
        )

    with c4:
        rows_per_page = st.selectbox("Rows per page", [5, 10, 15, 20, 25], index=1)

    # ---------- search ----------
    if search_term:
        display_df = display_df[
            display_df["name"].str.contains(search_term, case=False, na=False)
        ]

    # ---------- rating filter ----------
    if selected_ratings:
        display_df = display_df[
            display_df["rating_num"].isin(selected_ratings)
        ]
    else:
        display_df = display_df.iloc[0:0]

    if display_df.empty:
        st.warning("No laptops match the selected filters.")
        return

    # ---------- sorting ----------
    if sort_option == "Price: Low to High":
        display_df = display_df.sort_values("price", ascending=True)
    elif sort_option == "Price: High to Low":
        display_df = display_df.sort_values("price", ascending=False)
    elif sort_option == "Name: A to Z":
        display_df = display_df.sort_values("name", ascending=True)
    elif sort_option == "Name: Z to A":
        display_df = display_df.sort_values("name", ascending=False)

    # ---------- stats ----------
    display_df["price_label"] = display_df["price"].apply(money_usd)
    display_df["previous_price_label"] = display_df["previous_price"].apply(money_usd)
    display_df["price_change_label"] = display_df["price_change"].apply(
    lambda x: "—" if pd.isna(x) else f"{x:+.2f}")
    
    c5, c6, c7 = st.columns(3)
    c5.metric("Matching laptops", len(display_df))
    c6.metric("Cheapest match", money_usd(display_df["price"].min()))
    c7.metric("Most expensive match", money_usd(display_df["price"].max()))

    # ---------- pagination ----------
    total_rows = len(display_df)
    total_pages = max(1, (total_rows + rows_per_page - 1) // rows_per_page)

    page = st.number_input(
        "Page",
        min_value=1,
        max_value=total_pages,
        value=1,
        step=1,
    )

    start_idx = (page - 1) * rows_per_page
    end_idx = start_idx + rows_per_page
    page_df = display_df.iloc[start_idx:end_idx].copy()

    st.caption(f"Showing {start_idx + 1}-{min(end_idx, total_rows)} of {total_rows} laptops")

    # ---------- table ----------
    st.dataframe(
    page_df[
        [
            "name",
            "price_label",
            "previous_price_label",
            "price_change_label",
            "status",
            "reviews",
            "rating",
            "description",
            "checked_at",
            "link",
        ]
    ].rename(
        columns={
            "name": "Laptop",
            "price_label": "Current Price",
            "previous_price_label": "Previous Price",
            "price_change_label": "Change",
            "status": "Status",
            "reviews": "Reviews",
            "rating": "Rating",
            "description": "Description",
            "checked_at": "Checked At",
            "link": "Product URL",
        }
    ),
    use_container_width=True,
    hide_index=True,
)
       

    # ---------- chart ----------
    chart_df = page_df.set_index("name")["price"]
    st.bar_chart(chart_df)
  

def render_cv_section() -> None:
    st.subheader("Project description")
    st.markdown(
        """
- Built an interactive **Streamlit dashboard** to compare laptop prices from a live e-commerce demo site.
- Implemented **web scraping with Requests and BeautifulSoup** to collect laptop names, prices, reviews, ratings, and links.
- Added **news aggregation from RSS feeds**, caching, filters, charts, and a portfolio-ready interface.
        """
    )


st.title("💻 Laptop Price & News Monitor")
st.caption(
    "A portfolio-ready Python + Streamlit dashboard for comparing laptop prices and monitoring news."
)

with st.sidebar:
    st.header("Controls")
    news_limit = st.slider("Headlines per feed", min_value=5, max_value=25, value=12, step=1)
    auto_load = st.toggle("Load cached data on start", value=True)

    if st.button("🔄 Refresh now", use_container_width=True):
        news_df, laptops_df = refresh_all(news_limit)
        st.session_state["news_df"] = news_df
        st.session_state["laptops_df"] = laptops_df
        st.success("Dashboard refreshed.")

    st.divider()
    st.markdown("**Laptop source**")
    st.caption(LAPTOPS_URL)
    st.divider()
    st.caption(f"UTC now: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}")

if auto_load and "news_df" not in st.session_state:
    try:
        st.session_state["news_df"] = cached_news_scan(news_limit)
    except Exception:
        st.session_state["news_df"] = load_headlines_frame()

if auto_load and "laptops_df" not in st.session_state:
    try:
        st.session_state["laptops_df"] = cached_laptop_scan()
    except Exception:
        st.session_state["laptops_df"] = pd.DataFrame()

news_df = st.session_state.get("news_df", load_headlines_frame())
laptops_df = st.session_state.get("laptops_df", pd.DataFrame())

build_summary(laptops_df)

tab1, tab2, tab3 = st.tabs(["Laptop Comparison", "News", "How to present it"])

with tab1:
    render_laptop_comparison(laptops_df)

with tab2:
    render_news(news_df)

with tab3:
    render_cv_section()
    st.subheader("Stored files")
    st.write(f"CSV headlines: `{HEADLINES_CSV_PATH.name}`")

    st.subheader("Run locally")
    st.code("pip install -r requirements.txt\nstreamlit run app.py", language="bash")