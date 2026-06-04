import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.company import Company, StockMetric, Bond
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OpenInfoScraper:
    def __init__(self, db: Session):
        self.db = db
        self.base_url = "https://openinfo.uz"
        
    def scrape_top_issuers(self):
        """Scrape top 5 issuers by deals and volume"""
        url = f"{self.base_url}/ru?tab=stock&type=stocks"
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Parse top issuers by deals
            deals_table = soup.find_all('table')[0]  # First table is deals
            for row in deals_table.find_all('tr')[1:6]:  # Skip header, get top 5
                cols = row.find_all('td')
                if len(cols) >= 2:
                    ticker = self._extract_ticker(cols[0].text)
                    deals = int(cols[1].text.replace(',', ''))
                    
                    # Save to database
                    metric = StockMetric(
                        ticker=ticker,
                        deal_count=deals,
                        volume=0,
                        date=datetime.now()
                    )
                    self.db.add(metric)
                    
            # Parse top issuers by volume (second table)
            volume_table = soup.find_all('table')[1]
            for row in volume_table.find_all('tr')[1:6]:
                cols = row.find_all('td')
                if len(cols) >= 2:
                    ticker = self._extract_ticker(cols[0].text)
                    volume_text = cols[1].text.replace(' ', '').replace('млрд', '')
                    volume = float(volume_text) * 1e9 if 'млрд' in cols[1].text else float(volume_text)
                    
                    # Update existing metric or create new
                    existing = self.db.query(StockMetric).filter(
                        StockMetric.ticker == ticker,
                        StockMetric.date >= datetime.now().replace(hour=0, minute=0, second=0)
                    ).first()
                    
                    if existing:
                        existing.volume = volume
                    else:
                        metric = StockMetric(ticker=ticker, deal_count=0, volume=volume, date=datetime.now())
                        self.db.add(metric)
            
            self.db.commit()
            logger.info(f"Scraped {len(deals_table.find_all('tr')[1:6])} companies")
            
        except Exception as e:
            logger.error(f"Error scraping openinfo.uz: {e}")
            self.db.rollback()
    
    def scrape_bonds(self):
        """Scrape bond calendar"""
        try:
            # This is simplified - you'll need to navigate to the bond page
            # The actual bond data might be on a different tab
            bonds_data = [
                # Example data - replace with actual scraping
                {"issuer": "Olmazor kichik sanoat zonasi", "amount": 983, "rate": 21.6},
                {"issuer": "Qiziltepa un zavodi", "amount": 415.07, "rate": 20.75},
            ]
            
            for bond_data in bonds_data:
                bond = Bond(
                    issuer=bond_data["issuer"],
                    amount=bond_data["amount"],
                    interest_rate=bond_data["rate"],
                    start_date=datetime.now(),
                    end_date=datetime.now()
                )
                self.db.add(bond)
            
            self.db.commit()
            logger.info(f"Added {len(bonds_data)} bonds")
            
        except Exception as e:
            logger.error(f"Error scraping bonds: {e}")
    
    def _extract_ticker(self, company_text):
        """Extract ticker symbol from company text (e.g., 'UzMIJ' AJ(UZNF) -> UZNF)"""
        import re
        match = re.search(r'\(([A-Z0-9]+)\)', company_text)
        if match:
            return match.group(1)
        return company_text.strip().split()[0][:10]
    
    def run_full_scrape(self):
        """Run all scraping tasks"""
        logger.info("Starting full scrape of openinfo.uz...")
        self.scrape_top_issuers()
        self.scrape_bonds()
        logger.info("Scraping completed")