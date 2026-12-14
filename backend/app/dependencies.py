"""FastAPI dependencies shared across routers.

get_current_user is used by any route that requires authentication.
Inject it with: current_user: User = Depends(get_current_user)
"""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.services.auth import decode_access_token, get_user_by_id

# HTTPBearer reads the "Authorization: Bearer <token>" header automatically.
# auto_error=False lets us return a nicer 401 instead of FastAPI's default.
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Extract and validate the JWT, then return the matching User row.

    Returns HTTP 401 for any of: missing header, bad token, expired token,
    or a user id that no longer exists in the database.
    """
    _unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise _unauthorized

    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        # Covers expired tokens, bad signatures, malformed tokens, etc.
        raise _unauthorized

    user = get_user_by_id(db, user_id)
    if user is None:
        raise _unauthorized

    return user
