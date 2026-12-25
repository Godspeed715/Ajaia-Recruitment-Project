"""Authentication and demo-user endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import current_timestamp, get_current_user, get_db
from app.db.models import User
from app.schemas.auth import DemoUserOut, LoginRequest, UserOut

router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/demo-users", response_model=list[DemoUserOut])
def list_demo_users(db: Session = Depends(get_db)) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)))


@router.post("/login", response_model=UserOut)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, payload.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    request.session.clear()
    request.session["user_id"] = user.id
    request.session["last_seen"] = current_timestamp()
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request) -> Response:
    request.session.clear()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
