from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import DATA_DIR, HEADLINES_CSV_PATH, PRICE_DB_PATH


def ensure_data_files() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not PRICE_DB_PATH.exists():
        PRICE_DB_PATH.write_text(
            json.dumps({"laptops": {}, "history": []}, indent=2),
            encoding="utf-8",
        )

    if not HEADLINES_CSV_PATH.exists():
        pd.DataFrame(columns=["feed", "title", "link", "published"]).to_csv(
            HEADLINES_CSV_PATH, index=False
        )


def load_price_store() -> dict:
    ensure_data_files()
    try:
        return json.loads(PRICE_DB_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"laptops": {}, "history": []}


def save_price_store(store: dict) -> None:
    PRICE_DB_PATH.write_text(json.dumps(store, indent=2), encoding="utf-8")


def append_laptop_snapshot(name: str, current_price: float, previous_price: float | None) -> None:
    store = load_price_store()

    if "laptops" not in store:
        store["laptops"] = {}
    if "history" not in store:
        store["history"] = []

    store["laptops"][name] = {
        "current_price": current_price,
        "previous_price": previous_price,
    }

    store["history"].append(
        {
            "name": name,
            "current_price": current_price,
            "previous_price": previous_price,
        }
    )

    save_price_store(store)


def load_laptop_history_frame() -> pd.DataFrame:
    store = load_price_store()
    history = store.get("history", [])
    if not history:
        return pd.DataFrame(columns=["name", "current_price", "previous_price"])
    return pd.DataFrame(history)


def save_headlines_frame(frame: pd.DataFrame) -> None:
    frame.to_csv(HEADLINES_CSV_PATH, index=False)


def load_headlines_frame() -> pd.DataFrame:
    ensure_data_files()
    try:
        return pd.read_csv(HEADLINES_CSV_PATH)
    except Exception:
        return pd.DataFrame(columns=["feed", "title", "link", "published"])