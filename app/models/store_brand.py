from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class StoreBrand(Base):
    __tablename__ = "store_brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)

    stores = relationship("Store", back_populates="store_brand")
