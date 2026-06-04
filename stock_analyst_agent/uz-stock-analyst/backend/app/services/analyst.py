from datetime import datetime

import numpy as np
from sqlalchemy.orm import Session

from app.models.company import StockMetric


class StockAnalyst:
    def __init__(self, db: Session):
        self.db = db

    def predict_short_term(self, ticker: str) -> dict[str, object]:
        metrics = (
            self.db.query(StockMetric)
            .filter(StockMetric.ticker == ticker)
            .order_by(StockMetric.date.desc())
            .limit(14)
            .all()
        )

        if len(metrics) < 2:
            return {
                "ticker": ticker,
                "signal": "NEUTRAL",
                "reason": "Not enough scraped market history yet. Use Scrape Latest Data, then try again.",
                "confidence": 0.15,
                "timestamp": datetime.now().isoformat(),
            }

        recent_values = [m.deal_count or 0 for m in metrics[:7]]
        older_values = [m.deal_count or 0 for m in metrics[7:14]]
        recent_avg = float(np.mean(recent_values)) if recent_values else 0.0
        older_avg = float(np.mean(older_values)) if older_values else recent_avg
        change_pct = ((recent_avg - older_avg) / older_avg * 100) if older_avg else 0.0

        if change_pct > 20:
            signal = "BUY"
            reason = f"Deal activity is up {change_pct:.1f}% versus the prior window."
        elif change_pct < -20:
            signal = "SELL"
            reason = f"Deal activity is down {abs(change_pct):.1f}% versus the prior window."
        else:
            signal = "HOLD"
            reason = f"Deal activity is stable, changing {change_pct:.1f}% versus the prior window."

        return {
            "ticker": ticker,
            "signal": signal,
            "reason": reason,
            "confidence": min(0.85, max(0.25, len(metrics) / 20)),
            "timestamp": datetime.now().isoformat(),
        }

    def get_watchlist(self) -> list[dict[str, object]]:
        latest_by_ticker: dict[str, StockMetric] = {}
        metrics = (
            self.db.query(StockMetric)
            .order_by(StockMetric.date.desc())
            .limit(100)
            .all()
        )

        for metric in metrics:
            latest_by_ticker.setdefault(metric.ticker, metric)

        watchlist = []
        for ticker, metric in latest_by_ticker.items():
            prediction = self.predict_short_term(ticker)
            if prediction["signal"] in {"BUY", "HOLD", "NEUTRAL"}:
                watchlist.append(
                    {
                        "ticker": ticker,
                        "signal": prediction["signal"],
                        "reason": prediction["reason"],
                        "volume": metric.volume or 0,
                        "confidence": prediction["confidence"],
                    }
                )

        if watchlist:
            return sorted(watchlist, key=lambda item: item["confidence"], reverse=True)

        return [
            {
                "ticker": "HMKB",
                "signal": "NEUTRAL",
                "reason": "Starter watchlist item. Scrape data to replace sample signals.",
                "volume": 0,
                "confidence": 0.15,
            },
            {
                "ticker": "UZNF",
                "signal": "NEUTRAL",
                "reason": "Starter watchlist item. Scrape data to replace sample signals.",
                "volume": 0,
                "confidence": 0.15,
            },
        ]
