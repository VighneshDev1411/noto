from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.auth import LoginRequest, SignupRequest, TokenResponse
from src.services import auth as auth_service
from src.services.seed import seed_guest_data

router = APIRouter()


@router.post("/auth/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: SignupRequest, response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        user = await auth_service.signup(db, body.email, body.password)
    except IntegrityError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered") from e

    access_token = auth_service.create_access_token(str(user.id), email=user.email)
    refresh_token = auth_service.create_refresh_token_value()
    await auth_service.store_refresh_token(db, user.id, refresh_token)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(access_token=access_token)


@router.post("/auth/login", response_model=TokenResponse)
async def login(body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    user = await auth_service.login(db, body.email, body.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = auth_service.create_access_token(str(user.id), email=user.email)
    refresh_token = auth_service.create_refresh_token_value()
    await auth_service.store_refresh_token(db, user.id, refresh_token)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(access_token=access_token)


@router.post("/auth/guest", response_model=TokenResponse)
async def guest_login(response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    user = await auth_service.create_guest_user(db)
    await seed_guest_data(db, user)

    access_token = auth_service.create_access_token(str(user.id), is_guest=True)
    refresh_token = auth_service.create_refresh_token_value()
    await auth_service.store_refresh_token(db, user.id, refresh_token, is_guest=True)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24,
    )

    return TokenResponse(access_token=access_token)


@router.post("/auth/refresh", response_model=TokenResponse)
async def refresh(request: Request, response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token")

    user = await auth_service.validate_refresh_token(db, token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    await auth_service.revoke_refresh_token(db, token)

    access_token = auth_service.create_access_token(str(user.id), is_guest=user.is_guest, email=user.email)
    new_refresh = auth_service.create_refresh_token_value()
    await auth_service.store_refresh_token(db, user.id, new_refresh, is_guest=user.is_guest)

    max_age = 60 * 60 * 24 if user.is_guest else 60 * 60 * 24 * 7
    response.set_cookie(
        key="refresh_token",
        value=new_refresh,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=max_age,
    )

    return TokenResponse(access_token=access_token)
