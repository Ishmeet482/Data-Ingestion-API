from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(String(255), unique=True, nullable=False, index=True)
    store_external_id = Column(String(255), default="")
    name = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    store_brand_id = Column(Integer, ForeignKey("store_brands.id", ondelete="SET NULL"), nullable=True)
    store_type_id = Column(Integer, ForeignKey("store_types.id", ondelete="SET NULL"), nullable=True)
    city_id = Column(Integer, ForeignKey("cities.id", ondelete="SET NULL"), nullable=True)
    state_id = Column(Integer, ForeignKey("states.id", ondelete="SET NULL"), nullable=True)
    country_id = Column(Integer, ForeignKey("countries.id", ondelete="SET NULL"), nullable=True)
    region_id = Column(Integer, ForeignKey("regions.id", ondelete="SET NULL"), nullable=True)
    latitude = Column(Float, default=0.0)
    longitude = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_on = Column(DateTime, default=datetime.utcnow)
    modified_on = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    store_brand = relationship("StoreBrand", back_populates="stores")
    store_type = relationship("StoreType", back_populates="stores")
    city = relationship("City", back_populates="stores")
    state = relationship("State", back_populates="stores")
    country = relationship("Country", back_populates="stores")
    region = relationship("Region", back_populates="stores")
    journey_plans = relationship("PermanentJourneyPlan", back_populates="store")
