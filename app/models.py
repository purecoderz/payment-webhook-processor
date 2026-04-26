from app.database import Base
from sqlalchemy.orm import mapped_column, Mapped
from sqlalchemy import String, Integer

class WebhookEvent(Base):
    __tablename__ = "webhook_events"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    amount: Mapped[int] = mapped_column(Integer, nullable=False )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="NGN")
    customer_email: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="received")
    
