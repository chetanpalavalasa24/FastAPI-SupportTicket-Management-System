from pwdlib import PasswordHash

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from database import get_db
from models import User
from logging_config import logger


# ==========================================
# PASSWORD HASHING
# ==========================================

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:

    return password_hash.hash(password)


# ==========================================
# PASSWORD VERIFICATION
# ==========================================

def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    try:
        return password_hash.verify(
            plain_password,
            hashed_password
        )

    except Exception:
        return False


# ==========================================
# GET CURRENT USER
# ==========================================

def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):

    user_id = request.session.get("user_id")

    if not isinstance(user_id, int) or isinstance(user_id, bool):

        logger.warning(
            "Unauthorized access: no valid session"
        )

        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user or not user.is_active:

        request.session.clear()

        logger.warning(
            "Unauthorized access: invalid or inactive account"
        )

        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    return user


# ==========================================
# REQUIRE ADMINISTRATOR
# ==========================================

def require_admin(
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "admin":

        logger.warning(
            "Forbidden administrator access: user_id=%s",
            current_user.id
        )

        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this resource"
        )

    return current_user


# ==========================================
# REQUIRE NORMAL USER
# ==========================================

def require_normal_user(
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "user":

        logger.warning(
            "Forbidden normal-user endpoint access: user_id=%s",
            current_user.id
        )

        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this resource"
        )

    return current_user