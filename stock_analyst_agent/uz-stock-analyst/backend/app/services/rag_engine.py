import openai
from sqlalchemy.orm import Session
from app.models.company import StockMetric, Bond
from app.config import config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGEngine:
    def __init__(self, db: Session):
        self.db = db
        openai.api_key = config.OPENAI_API_KEY
        
    def analyze_company(self, ticker: str, user_query: str):
        """Analyze a company based on scraped data and user query"""
        
        # Fetch company metrics
        metrics = self.db.query(StockMetric).filter(
            StockMetric.ticker == ticker
        ).order_by(StockMetric.date.desc()).limit(30).all()
        
        if not metrics:
            return {
                "ticker": ticker,
                "analysis": self._fallback_analysis(
                    ticker=ticker,
                    user_query=user_query,
                    recent_deals=0,
                    recent_volume=0,
                    data_points=0,
                    trend="unknown",
                ),
                "metrics": None,
            }
        
        # Calculate basic stats
        recent_deals = metrics[0].deal_count if metrics[0].deal_count else 0
        recent_volume = metrics[0].volume if metrics[0].volume else 0
        trend = self._trend_label(metrics)
        
        # Prepare context for AI
        context = f"""
Company: {ticker}
Recent Deal Count: {recent_deals}
Recent Trading Volume: {recent_volume:,.0f} UZS
Number of data points: {len(metrics)}
Trading activity trend: {trend}
"""

        if not config.OPENAI_API_KEY:
            analysis = self._fallback_analysis(
                ticker=ticker,
                user_query=user_query,
                recent_deals=recent_deals,
                recent_volume=recent_volume,
                data_points=len(metrics),
                trend=trend,
            )
        else:
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a financial analyst for Uzbekistan stock market. Provide concise, practical analysis. Always include: RECOMMENDATION (BUY/HOLD/SELL), KEY INSIGHTS, RISK FACTORS. End with: Not financial advice."},
                        {"role": "user", "content": f"Based on this data: {context}\n\nUser Question: {user_query}\n\nProvide analysis with clear recommendation."}
                    ],
                    temperature=0.3,
                    max_tokens=500
                )

                analysis = response.choices[0].message.content

            except Exception as e:
                logger.error(f"OpenAI API error: {e}")
                analysis = self._fallback_analysis(
                    ticker=ticker,
                    user_query=user_query,
                    recent_deals=recent_deals,
                    recent_volume=recent_volume,
                    data_points=len(metrics),
                    trend=trend,
                )
        
        return {
            "ticker": ticker,
            "analysis": analysis,
            "metrics": {
                "deal_count": recent_deals,
                "volume": recent_volume,
                "data_points": len(metrics),
                "trend": trend,
            }
        }

    def _trend_label(self, metrics):
        if len(metrics) < 2:
            return "insufficient data"

        latest = metrics[0].deal_count or 0
        previous = metrics[1].deal_count or 0
        if previous == 0:
            return "new activity" if latest else "flat"

        change_pct = ((latest - previous) / previous) * 100
        if change_pct > 15:
            return "improving"
        if change_pct < -15:
            return "weakening"
        return "stable"

    def _fallback_analysis(
        self,
        ticker: str,
        user_query: str,
        recent_deals: int,
        recent_volume: float,
        data_points: int,
        trend: str,
    ) -> str:
        if data_points == 0:
            return (
                f"RECOMMENDATION: HOLD / WATCHLIST\n\n"
                f"KEY INSIGHTS:\n"
                f"- I do not have scraped market data for {ticker} yet.\n"
                f"- Your question was: {user_query}\n"
                f"- Use Scrape Latest Data to populate local metrics, then ask again for a data-backed view.\n\n"
                f"RISK FACTORS:\n"
                f"- No local trading history is available yet.\n"
                f"- Uzbekistan market liquidity can be thin, so signals need confirmation.\n\n"
                f"Not financial advice."
            )

        recommendation = "HOLD"
        if trend == "improving" and recent_deals >= 5:
            recommendation = "BUY / ACCUMULATE CAREFULLY"
        elif trend == "weakening":
            recommendation = "HOLD / REDUCE RISK"

        return (
            f"RECOMMENDATION: {recommendation}\n\n"
            f"KEY INSIGHTS:\n"
            f"- {ticker} has {data_points} local data point(s).\n"
            f"- Latest deal count: {recent_deals}.\n"
            f"- Latest reported volume: {recent_volume:,.0f} UZS.\n"
            f"- Current activity trend: {trend}.\n\n"
            f"RISK FACTORS:\n"
            f"- This is based on limited scraped metrics, not full financial statements.\n"
            f"- Confirm liquidity, issuer disclosures, and recent news before acting.\n\n"
            f"Not financial advice."
        )
    
    def compare_companies(self, tickers: list, user_query: str):
        """Compare multiple companies"""
        analyses = []
        for ticker in tickers:
            analysis = self.analyze_company(ticker, "Provide key metrics for comparison")
            analyses.append(analysis)
        
        comparison_text = "\n\n".join([f"{a['ticker']}: {a['analysis'][:200]}" for a in analyses])
        
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Compare these companies and rank them for investment."},
                    {"role": "user", "content": f"Based on this data:\n{comparison_text}\n\nUser Question: {user_query}\n\nProvide ranking and reasoning."}
                ],
                temperature=0.3,
                max_tokens=400
            )
            
            comparison = response.choices[0].message.content
            
        except Exception as e:
            comparison = f"Comparison temporarily unavailable: {str(e)[:100]}"
        
        return {
            "comparison": comparison,
            "companies": analyses
        }
