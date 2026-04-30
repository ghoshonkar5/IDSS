from sqlalchemy.orm import Session
from data.models import get_engine, get_session_factory
from dotenv import load_dotenv
import os

load_dotenv()

db_path = os.getenv("DB_PATH", "data/idss.db")
engine = get_engine(db_path)
SessionFactory = get_session_factory(engine)


def get_db():
    db: Session = SessionFactory()
    try:
        yield db
    finally:
        db.close()