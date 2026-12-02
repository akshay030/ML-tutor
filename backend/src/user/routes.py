from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from src.user.security import create_access_token
from src.user.dependencies import get_current_user
from src.user.model import User
from src.database import get_db
from src.user.schemas import (
    UserRegisterSchema,
    UserLoginSchema,
    UserResponseSchema,
    TokenResponseSchema
)
from src.user.controller import register_user, login_user

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/register", response_model=UserResponseSchema)
async def register(
    payload: UserRegisterSchema,
    db: AsyncSession = Depends(get_db)
):
    try:
        user = await register_user(payload, db)

        return UserResponseSchema(
            id=str(user.id),
            email=user.email
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


@router.post("/login", response_model=TokenResponseSchema)
async def login(
    payload: UserLoginSchema,
    db: AsyncSession = Depends(get_db)
):
    try:
        user = await login_user(payload, db)

        access_token = create_access_token(str(user.id))

        return TokenResponseSchema(
            access_token=access_token
        )

    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user)
):
    return {
        "message": "Logout successful"
    }