import hashlib
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.models.user import RefreshToken, User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password[:72])


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain[:72], hashed)


def create_access_token(user_id: str, is_guest: bool = False, email: str | None = None) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, object] = {"sub": user_id, "exp": expire, "is_guest": is_guest}
    if email:
        payload["email"] = email
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token_value() -> str:
    return uuid.uuid4().hex + uuid.uuid4().hex


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def decode_access_token(token: str) -> dict[str, object]:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return {}


async def signup(db: AsyncSession, email: str, password: str) -> User:
    user = User(email=email, password_hash=hash_password(password), is_guest=False)
    db.add(user)
    await db.flush()
    return user


async def login(db: AsyncSession, email: str, password: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None or user.password_hash is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


async def create_guest_user(db: AsyncSession) -> User:
    user = User(is_guest=True)
    db.add(user)
    await db.flush()
    return user


async def store_refresh_token(db: AsyncSession, user_id: uuid.UUID, token: str, is_guest: bool = False) -> None:
    days = 1 if is_guest else settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
    expires_at = datetime.now(UTC) + timedelta(days=days)
    rt = RefreshToken(user_id=user_id, token_hash=hash_token(token), expires_at=expires_at)
    db.add(rt)
    await db.flush()


async def validate_refresh_token(db: AsyncSession, token: str) -> User | None:
    token_hash = hash_token(token)
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked.is_(False),
            RefreshToken.expires_at > datetime.now(UTC),
        )
    )
    rt = result.scalar_one_or_none()
    if rt is None:
        return None

    user_result = await db.execute(select(User).where(User.id == rt.user_id, User.is_active.is_(True)))
    return user_result.scalar_one_or_none()


async def revoke_refresh_token(db: AsyncSession, token: str) -> None:
    token_hash = hash_token(token)
    result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    rt = result.scalar_one_or_none()
    if rt:
        rt.revoked = True
        await db.flush()
