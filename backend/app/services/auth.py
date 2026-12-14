"""Auth business logic.

All password and token work lives here so the router stays thin.
Nothing in this file knows about HTTP — it only deals with data.
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User

# The algorithm used to sign JWTs. HS256 uses the secret as a symmetric key —
# good for a single-backend setup like ours.
ALGORITHM = "HS256"


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------

def hash_password(plain: str) -> str:
    """Hash a plain-text password with bcrypt. Returns a string for storage."""
    # bcrypt.hashpw needs bytes; encode the password first.
    # gensalt() picks a default work factor (currently 12) which is intentionally slow.
    hashed = bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if plain matches the stored bcrypt hash, False otherwise."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------

def create_access_token(user_id: int) -> str:
    """Create a signed JWT containing only the user id and expiry.

    Keeping the payload minimal means we never accidentally expose stale
    data (e.g. a changed email) cached inside the token.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(user_id),   # "sub" (subject) is the standard JWT claim for user identity
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int:
    """Decode a JWT and return the user id.

    Raises jwt.PyJWTError (or a subclass) if the token is invalid or expired.
    The caller (dependency) translates that into an HTTP 401.
    """
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    # "sub" was stored as a string; convert back to int for database lookups.
    return int(payload["sub"])


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_user_by_email(db: Session, email: str) -> User | None:
    """Look up a user by their (already-normalised) email."""
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, name: str, email: str, password: str) -> User:
    """Create and persist a new student account. Returns the saved User."""
    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role="student",
        has_completed_assessment=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
