from sqlalchemy import Column, String, Float, Integer, DateTime
from app.models.database import Base
from datetime import datetime

class Company(Base):
    __tablename__ = "companies"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), unique=True, index=True)
    name = Column(String(200))
    sector = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class StockMetric(Base):
    __tablename__ = "stock_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), index=True)
    deal_count = Column(Integer)
    volume = Column(Float)
    date = Column(DateTime)
    
class Bond(Base):
    __tablename__ = "bonds"
    
    id = Column(Integer, primary_key=True, index=True)
    issuer = Column(String(200))
    amount = Column(Float)
    interest_rate = Column(Float)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
