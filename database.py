from sqlalchemy.orm import sessionmaker,DeclarativeBase
from sqlalchemy import create_engine
import os 
from dotenv import load_dotenv

load_dotenv()

SQLALCHEMY_DATABASE_URL=os.getenv("DATABASE_URL")

# DATABASE_URL="sqlite:///./hospital.db"
# DATABASE_URL="postgresql://postgres:0483420@localhost:5432/hospital"

engine=create_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal= sessionmaker(autoflush=False,autocommit=False,bind=engine)

class Base(DeclarativeBase):
    pass
