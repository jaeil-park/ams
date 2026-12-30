"""
app/api/v1/endpoints/auth.py — JWT 로그인 및 사용자 인증 엔드포인트
"""

import secrets

from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import AliasChoices, BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core import security
from app.core.deps import get_db, get_current_user
from app.core.config import settings
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.services import login_throttle
from app.services.nas_auth import NasAuthError, nas_login_enabled, verify_nas_login

router = APIRouter()


class RefreshRequest(BaseModel):
    """
    Refresh Token 요청 바디.
    - 프론트엔드(axios 인터셉터)는 {"refresh_token": "..."} 형태로 전송한다.
    - 과거 쿼리 파라미터 이름(refresh_token_input)도 바디 키로 함께 허용한다.
    """
    refresh_token: str = Field(
        ...,
        validation_alias=AliasChoices("refresh_token", "refresh_token_input"),
    )


@router.get("/config")
async def auth_config():
    """로그인 화면이 어떤 안내를 보일지 결정하는 값 (로그인 전 공개)"""
    return ResponseEnvelope(data={"nas_login": nas_login_enabled()})


async def _login_nas(db: AsyncSession, account: str, password: str, otp_code: str) -> User:
    """NAS 가 확인해 준 계정의 AMS 사용자. 처음이면 승인 대기(비활성)로 등록한다."""
    try:
        await verify_nas_login(account, password, otp_code)
    except NasAuthError as exc:
        if exc.counts:
            await login_throttle.record_failure(db, account)
        raise HTTPException(status_code=exc.status_code, detail=exc.detail,
                            headers={"X-Auth-Reason": exc.reason})

    await login_throttle.clear(db, account)
    user = (await db.execute(select(User).where(User.email == account))).scalars().first()
    if user is None:
        user = User(email=account, name=account, role="USER", is_active=False, auth_source="NAS",
                    password_hash=security.get_password_hash(secrets.token_urlsafe(32)))
        db.add(user)
        try:
            await db.commit()
        except IntegrityError:   # 같은 계정의 첫 로그인이 동시에 들어온 경우
            await db.rollback()
            user = (await db.execute(select(User).where(User.email == account))).scalars().one()
    if not user.is_active:
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="NAS 계정은 확인되었습니다. AMS 관리자가 사용자 관리에서 계정을 활성화하면 로그인할 수 있습니다.",
            headers={"X-Auth-Reason": "PENDING"},
        )
    return user


@router.post("/login")
async def login(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
    otp_code: str = Form(""),
):
    """
    이메일과 비밀번호로 로그인하여 Access 및 Refresh Token을 획득합니다.
    (OAuth2 규격 준수를 위해 username 필드를 이메일로 활용합니다)
    """
    username = form_data.username.strip()
    account = username.lower()[:255]
    if await login_throttle.is_locked(db, account):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            detail="로그인에 여러 번 실패해 잠겼습니다. 15분 뒤 다시 시도하세요.")

    result = await db.execute(select(User).where(
        User.email == username, User.auth_source == "LOCAL", User.deleted_at.is_(None)))
    user = result.scalars().first()

    # @ 가 없는 아이디는 NAS 계정, 이메일은 AMS 자체(비상용) 계정
    if user is None and nas_login_enabled() and "@" not in username:
        user = await _login_nas(db, account, form_data.password, otp_code.strip())
    elif not user or not security.verify_password(form_data.password, user.password_hash):
        await login_throttle.record_failure(db, account)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="아이디 또는 비밀번호가 올바르지 않습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="비활성화된 사용자 계정입니다."
        )
        
    await login_throttle.clear(db, account)
    access_token = security.create_access_token(data={"sub": user.email})
    refresh_token = security.create_refresh_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/refresh")
async def refresh_token(
    body: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    """Refresh Token으로 Access Token을 갱신합니다."""
    try:
        payload = security.jwt.decode(
            body.refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        email: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if email is None or token_type != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="유효하지 않은 토큰입니다."
            )
    except security.jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰 서명 검증 실패 또는 만료되었습니다."
        )
        
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalars().first()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="사용자를 찾을 수 없거나 비활성화되었습니다."
        )
        
    new_access_token = security.create_access_token(data={"sub": user.email})
    return {
        "access_token": new_access_token,
        "token_type": "bearer",
    }


@router.get("/me")
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """현재 로그인된 사용자의 프로필 정보를 조회합니다."""
    return ResponseEnvelope(
        data={
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "role": current_user.role,
            "is_active": current_user.is_active,
        }
    )


@router.post("/logout")
async def logout():
    """로그아웃을 시도합니다. 클라이언트 측 토큰 삭제를 권장합니다."""
    return {"message": "성공적으로 로그아웃되었습니다."}
