from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_ticker(ticker: str) -> str:
    return ticker.strip().upper()
