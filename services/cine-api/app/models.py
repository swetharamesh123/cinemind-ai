from sqlalchemy import String,Integer,Float,Text,DateTime,ForeignKey
from sqlalchemy.orm import Mapped,mapped_column
from datetime import datetime,timezone
from .db import Base
def now(): return datetime.now(timezone.utc)
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(255),unique=True)
    password_hash:Mapped[str]=mapped_column(String(255))
class Profile(Base):
    __tablename__="profiles"
    id:Mapped[int]=mapped_column(primary_key=True)
    guest_id:Mapped[str]=mapped_column(String(128),unique=True,index=True)
    weights:Mapped[str]=mapped_column(Text,default="{}")
    picks:Mapped[str]=mapped_column(Text,default="[]")
    created_at:Mapped[datetime]=mapped_column(DateTime,default=now)
class Feedback(Base):
    __tablename__="feedback"
    id:Mapped[int]=mapped_column(primary_key=True)
    profile_id:Mapped[int]=mapped_column(ForeignKey("profiles.id"),index=True)
    movie_id:Mapped[str]=mapped_column(String(128),index=True)
    action:Mapped[str]=mapped_column(String(32))  # like|dislike|watched|watchlist|unwatchlist
    created_at:Mapped[datetime]=mapped_column(DateTime,default=now)
class Run(Base):
    __tablename__="runs"
    id:Mapped[int]=mapped_column(primary_key=True)
    guest_id:Mapped[str]=mapped_column(String(128),index=True)
    query:Mapped[str]=mapped_column(Text)
    result_ids:Mapped[str]=mapped_column(Text,default="[]")
    trace:Mapped[str]=mapped_column(Text,default="[]")
    latency_ms:Mapped[float]=mapped_column(Float,default=0)
    provider:Mapped[str]=mapped_column(String(64),default="mock")
    created_at:Mapped[datetime]=mapped_column(DateTime,default=now)
class EvalRun(Base):
    __tablename__="eval_runs"
    id:Mapped[int]=mapped_column(primary_key=True)
    summary:Mapped[str]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=now)
