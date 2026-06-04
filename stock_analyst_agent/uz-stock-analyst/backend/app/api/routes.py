from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.models.database import get_db
from app.services.scraper import OpenInfoScraper
from app.services.rag_engine import RAGEngine
from app.services.analyst import StockAnalyst  # This line must be correct
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class QueryRequest(BaseModel):
    ticker: str
    question: str

class CompareRequest(BaseModel):
    tickers: List[str]
    question: str

@router.get("/health")
def health_check():
    return {"status": "healthy", "service": "UZ Stock Analyst"}

@router.post("/scrape")
def scrape_data(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Trigger data scraping from openinfo.uz"""
    scraper = OpenInfoScraper(db)
    background_tasks.add_task(scraper.run_full_scrape)
    return {"message": "Scraping started in background"}

@router.post("/analyze")
def analyze_company(request: QueryRequest, db: Session = Depends(get_db)):
    """Get AI analysis for a specific company"""
    rag = RAGEngine(db)
    try:
        result = rag.analyze_company(request.ticker.upper(), request.question)
        return result
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/compare")
def compare_companies(request: CompareRequest, db: Session = Depends(get_db)):
    """Compare multiple companies"""
    rag = RAGEngine(db)
    try:
        result = rag.compare_companies(request.tickers, request.question)
        return result
    except Exception as e:
        logger.error(f"Comparison error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/predict/{ticker}")
def get_prediction(ticker: str, db: Session = Depends(get_db)):
    """Get short-term prediction for a company"""
    analyst = StockAnalyst(db)
    return analyst.predict_short_term(ticker.upper())

@router.get("/watchlist")
def get_watchlist(db: Session = Depends(get_db)):
    """Get recommended watchlist"""
    analyst = StockAnalyst(db)
    return analyst.get_watchlist()

@router.get("/metrics/{ticker}")
def get_metrics(ticker: str, db: Session = Depends(get_db)):
    """Get raw metrics for a company"""
    from app.models.company import StockMetric
    metrics = db.query(StockMetric).filter(
        StockMetric.ticker == ticker.upper()
    ).order_by(StockMetric.date.desc()).limit(30).all()
    
    return [
        {
            "date": m.date.isoformat(),
            "deal_count": m.deal_count,
            "volume": m.volume
        }
        for m in metrics
    ]