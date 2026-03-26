from datetime import datetime
from sqlalchemy import Column, Integer, Boolean, DateTime, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class PermanentJourneyPlan(Base):
    __tablename__ = "permanent_journey_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True)
    created_on = Column(DateTime, default=datetime.utcnow)
    modified_on = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "store_id", "date", name="unique_user_store_date"),
    )

    user = relationship("User", back_populates="journey_plans")
    store = relationship("Store", back_populates="journey_plans")
