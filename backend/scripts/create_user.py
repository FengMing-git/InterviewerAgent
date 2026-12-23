"""从部署机为闭测创建账号（不开放 HTTP 注册）。

用法：cd backend && uv run python -m scripts.create_user tester01
"""

from __future__ import annotations

import argparse
import sys
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models.orm import User
from app.models.schemas import RegisterRequest


def main() -> int:
    parser = argparse.ArgumentParser(description="为闭测创建一个登录账号")
    parser.add_argument("username", help="4~32 位字母、数字或下划线")
    parser.add_argument("--display-name", help="可选昵称")
    args = parser.parse_args()

    if not sys.stdin.isatty():
        parser.error("请在交互式终端运行，以安全地输入密码")
    password = getpass("新密码：")
    if password != getpass("确认密码："):
        parser.error("两次输入的密码不一致")

    try:
        data = RegisterRequest(username=args.username, password=password, display_name=args.display_name)
    except ValidationError as exc:
        err = exc.errors(include_input=False, include_url=False)[0]
        parser.error(f"{err['loc'][0]}: {err['msg']}")
    if len(data.password.encode("utf-8")) > 72:
        parser.error("密码的 UTF-8 长度不能超过 72 字节")

    with SessionLocal() as db:
        db.add(User(
            username=data.username, password_hash=hash_password(data.password), display_name=data.display_name,
        ))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            parser.error("账号无法创建，请检查用户名是否已存在")

    print(f"已创建账号：{data.username}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
