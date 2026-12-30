from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .config import SECRET
from .db import get_db
from .models import User, Audit

hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)


def verify_password(password, encoded):
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def token_for(user):
    return jwt.encode({"sub": user.id, "ver": password_version(user), "exp": datetime.now(timezone.utc) + timedelta(hours=8),
                       "iss": "promptly"}, SECRET, algorithm="HS256")


def password_version(user):
    return hashlib.sha256(user.password_hash.encode()).hexdigest()


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    try:
        if not credentials:
            raise ValueError()
        claims = jwt.decode(credentials.credentials, SECRET, algorithms=["HS256"], issuer="promptly",
                            options={"require": ["sub", "ver", "exp", "iss"]})
        user = db.get(User, claims["sub"])
        if not user or not hmac.compare_digest(claims["ver"], password_version(user)):
            raise ValueError()
        return user
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})


def owner(user=Depends(current_user)):
    if user.role != "owner":
        raise HTTPException(403, "Workspace owner access required")
    return user


def writer(user=Depends(current_user)):
    if user.role not in ("owner", "recruiter"):
        raise HTTPException(403, "Recruiter access required")
    return user


def audit(db, user, action, resource_id=""):
    db.add(Audit(org_id=user.org_id, actor_id=user.id, action=action, resource_id=resource_id))
