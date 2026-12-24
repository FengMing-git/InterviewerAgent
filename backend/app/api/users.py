"""个人资料与自定义模型配置（P5：PUT/DELETE /users/me/llm-config）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.config import RATE_LIMIT_LLM_CONFIG_PER_USER
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.logger import get_logger
from app.core.rate_limit import enforce
from app.core.security import encrypt_secret
from app.models.orm import User
from app.models.schemas import LLMConfigUpdate, UserOut, UserProfileUpdate
from app.services.quota import quota_remaining, today

log = get_logger(__name__)

router = APIRouter(prefix="/users", tags=["用户"])


def _user_out(user: User) -> UserOut:
    on_date = today()
    used = 0 if user.quota_date != on_date else max(0, int(user.quota_used or 0))
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        target_position=user.target_position,
        has_custom_llm=user.has_custom_llm,
        llm_base_url=user.llm_base_url if user.has_custom_llm else None,
        llm_model=user.llm_model if user.has_custom_llm else None,
        quota_date=on_date,
        quota_used=used,
        quota_remaining=quota_remaining(user, on_date=on_date),
    )


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(user)


@router.put("/me", response_model=UserOut)
def update_me(
    body: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """部分更新：请求里没给的字段（None）不动。"""
    if body.display_name is not None:
        user.display_name = body.display_name
    if body.target_position is not None:
        user.target_position = body.target_position
    db.commit()
    db.refresh(user)
    return _user_out(user)


@router.put("/me/llm-config", response_model=UserOut)
def update_llm_config(
    request: Request,
    body: LLMConfigUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """保存/修改自定义模型配置；API Key 仅以 AES-256-GCM 密文入库且不回传。"""
    enforce(request, "llm-config", limit=RATE_LIMIT_LLM_CONFIG_PER_USER, user_id=user.id)
    cipher, nonce = encrypt_secret(body.api_key)
    user.llm_base_url = body.base_url
    user.llm_model = body.model
    user.llm_key_cipher = cipher
    user.llm_key_nonce = nonce
    db.commit()
    db.refresh(user)
    log.info("用户更新自定义模型配置：user_id=%s model=%s", user.id, user.llm_model)
    return _user_out(user)


@router.delete("/me/llm-config", status_code=204)
def delete_llm_config(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """删除自定义模型配置，后续请求回退项目默认模型。"""
    enforce(request, "llm-config", limit=RATE_LIMIT_LLM_CONFIG_PER_USER, user_id=user.id)
    user.llm_base_url = None
    user.llm_model = None
    user.llm_key_cipher = None
    user.llm_key_nonce = None
    db.commit()
    log.info("用户删除自定义模型配置：user_id=%s", user.id)
