from fastapi import FastAPI, Depends, HTTPException, status, Response
from sqlalchemy import text, select
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.database import Base, engine
from app.models import WebhookEvent
import app.schemas as ws
from app.security import verify_signature

# Base.metadata.create_all(bind=engine)


app = FastAPI()

@app.get("/health/db")
def check_db_health(db: Session=Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"database": "connected"}
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="database service is down")
    


@app.post("/webhooks", status_code=201, response_model=ws.WebhookEventResponse, dependencies=[Depends(verify_signature)])
def create_webhook_event(payload:ws.WebhookEventCreate, response:Response, db: Session=Depends(get_db)):
    
    new_event = WebhookEvent(**payload.model_dump())
    db.add(new_event)
    try:
        db.commit()
        db.refresh(new_event)
        return new_event
    except IntegrityError:
        db.rollback()
        event_query = select(WebhookEvent).where(WebhookEvent.event_id == payload.event_id)
        existing_data = db.execute(event_query).scalar_one_or_none()
        if existing_data:
            response.status_code = status.HTTP_200_OK
            return existing_data
        
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="conflit in db")
        
