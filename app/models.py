from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from .database import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True)
    coincap_id = Column(String(64), unique=True, nullable=False)
    binance_symbol = Column(String(32), nullable=False)
    name = Column(String(128), nullable=False)

    comparisons = relationship("Comparison", back_populates="asset")


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    event_key = Column(String(64), unique=True, nullable=False)
    label = Column(String(255), nullable=False)
    event_date = Column(Date, nullable=False)

    comparisons = relationship("Comparison", back_populates="event")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    comparisons = relationship("Comparison", back_populates="owner")


class Comparison(Base):
    __tablename__ = "comparisons"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=True)
    interval = Column(String(8), nullable=False)
    start_date = Column(String(32), nullable=False)
    end_date = Column(String(32), nullable=False)
    payload = Column(Text, nullable=False)
    isolation_level = Column(String(32), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    owner = relationship("User", back_populates="comparisons")
    asset = relationship("Asset", back_populates="comparisons")
    event = relationship("Event", back_populates="comparisons")
