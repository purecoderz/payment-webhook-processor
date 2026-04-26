from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import dotenv as de
import os

de.load_dotenv()

URL = os.getenv("DATABASE_URL")

if not URL:
    raise RuntimeError("DATABASE_URL not set")


engine = create_engine(URL)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
