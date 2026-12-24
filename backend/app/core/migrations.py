"""兼容已有数据库的最小结构升级（P5）。

项目仍使用 create_all 建表；create_all 不会为已存在的表补列。
新增列时在 lifespan 中做幂等 ALTER，避免必须删库重建。
"""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.core.logger import get_logger

log = get_logger(__name__)

# 列名 -> 兼容 MySQL 8 / SQLite 的 ADD COLUMN DDL
_P5_COLUMNS: dict[str, dict[str, str]] = {
    "interviews": {
        "generation_id": "INTEGER NOT NULL DEFAULT 0",
        # 简历仓库来源功能：候选仓库与个人主页地址（JSON，可空）
        "repo_candidates": "JSON NULL",
        "homepage_urls": "JSON NULL",
    },
}


def ensure_compatible_columns(engine: Engine) -> list[str]:
    """幂等补齐已有表缺失的 P5 列；返回执行的 DDL 描述（仅日志）。"""
    applied: list[str] = []
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    for table, columns in _P5_COLUMNS.items():
        if table not in tables:
            continue
        column_info = {column["name"]: column for column in inspector.get_columns(table)}
        for name, ddl in columns.items():
            if name in column_info:
                continue
            statement = f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"
            with engine.begin() as conn:
                conn.execute(text(statement))
            applied.append(statement)
            log.info("数据库结构兼容升级已执行：%s.%s", table, name)
    # needs_repos 长度 11 超出原 analysis_status VARCHAR(10)：已有库幂等扩容
    if "interviews" in tables and engine.dialect.name == "mysql":
        column_info = {column["name"]: column for column in inspector.get_columns("interviews")}
        analysis_col = column_info.get("analysis_status")
        if analysis_col is not None:
            length = getattr(analysis_col.get("type"), "length", None)
            if length is not None and length < 16:
                statement = (
                    "ALTER TABLE interviews MODIFY COLUMN analysis_status "
                    "VARCHAR(16) NOT NULL DEFAULT 'pending'"
                )
                with engine.begin() as conn:
                    conn.execute(text(statement))
                applied.append(statement)
                log.info("数据库结构兼容升级已执行：interviews.analysis_status 扩容至 VARCHAR(16)")
    return applied
