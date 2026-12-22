import hashlib,hmac,os,time
import jwt
from fastapi import Depends,HTTPException,Header
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import User
def hash_password(pw):
    salt=os.urandom(16)
    dk=hashlib.pbkdf2_hmac("sha256",pw.encode(),salt,120_000)
    return salt.hex()+"$"+dk.hex()
def verify_password(pw,stored):
    try:
        salt_hex,dk_hex=stored.split("$")
        dk=hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(salt_hex),120_000)
        return hmac.compare_digest(dk.hex(),dk_hex)
    except Exception: return False
def make_token(user):
    return jwt.encode({"sub":user.email,"exp":int(time.time())+86400*7},settings.jwt_secret,algorithm="HS256")
def current_user(authorization:str|None=Header(default=None),db:Session=Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"Login required")
    try:
        payload=jwt.decode(authorization[7:],settings.jwt_secret,algorithms=["HS256"])
    except Exception:
        raise HTTPException(401,"Invalid token")
    user=db.query(User).filter(User.email==payload.get("sub")).first()
    if not user: raise HTTPException(401,"Unknown user")
    return user
def seed_admin(db):
    if not db.query(User).filter(User.email==settings.demo_admin_email).first():
        db.add(User(email=settings.demo_admin_email,password_hash=hash_password(settings.demo_admin_password)))
        db.commit()
