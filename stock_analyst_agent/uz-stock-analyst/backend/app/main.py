from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import routes
from app.models.database import engine, Base
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="UZ Stock Analyst AI", version="1.0.0")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://localhost:80", "http://127.0.0.1", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(routes.router, prefix="/api/v1", tags=["stock-analyst"])

@app.on_event("startup")
async def startup_event():
    logger.info("Starting UZ Stock Analyst AI Agent...")
    # Optional: Run initial scrape on startup
    # from app.services.scraper import OpenInfoScraper
    # from app.models.database import SessionLocal
    # scraper = OpenInfoScraper(SessionLocal())
    # scraper.run_full_scrape()

@app.get("/")
def root():
    return {
        "service": "UZ Stock Analyst AI",
        "version": "1.0.0",
        "endpoints": [
            "/api/v1/analyze",
            "/api/v1/compare",
            "/api/v1/predict/{ticker}",
            "/api/v1/watchlist",
            "/api/v1/scrape"
        ]
    }