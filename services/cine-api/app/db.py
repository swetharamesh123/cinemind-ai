from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import settings
_url=settings.database_url
if _url.startswith("postgres://"): _url="postgresql://"+_url[len("postgres://"):]
connect_args={"check_same_thread":False} if _url.startswith("sqlite") else {}
engine=create_engine(_url,connect_args=connect_args)
SessionLocal=sessionmaker(bind=engine,autoflush=False)
class Base(DeclarativeBase): pass
def get_db():
    db=SessionLocal()
    try: yield db
    finally: db.close()
