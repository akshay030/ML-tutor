from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pwdlib import PasswordHash

from src.user.model import User
from src.user.schemas import UserRegisterSchema, UserLoginSchema


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


async def register_user(
    payload: UserRegisterSchema,
    db: AsyncSession
):
    result = await db.execute(
        select(User).where(User.email == payload.email)
    )

    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise ValueError("Email already registered")

    user = User(
        email=payload.email,
        password=hash_password(payload.password)
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


async def login_user(
    payload: UserLoginSchema,
    db: AsyncSession
):
    result = await db.execute(
        select(User).where(User.email == payload.email)
    )

    user = result.scalar_one_or_none()

    if not user or not verify_password(
        payload.password,
        user.password
    ):
        raise ValueError("Invalid email or password")

    return user