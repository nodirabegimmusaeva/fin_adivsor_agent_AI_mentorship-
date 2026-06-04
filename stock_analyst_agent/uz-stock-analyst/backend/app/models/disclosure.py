from sqlalchemy import Column, String, Text, DateTime, Integer
from app.models.database import Base

class Disclosure(Base):
    __tablename__ = "disclosures"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), index=True)
    disclosure_type = Column(Integer)
    description = Column(Text)
    date = Column(DateTime)
    embedding_json = Column(Text, nullable=True)
