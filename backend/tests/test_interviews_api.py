"""interviews API（api/interviews.py）集成测试：走 TestClient 全链路。

LLM 与 GitHub 均为替身；BackgroundTasks 在 TestClient 中于响应后同步执行，
其中解析/分析两个任务线程各自开会话（SessionLocal 已被 conftest 替换到测试库）。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from sqlalchemy import select

from app.models.orm import Interview, Message
from tests.conftest import register_and_login

REPO_URL = "https://github.com/octocat/Hello-World"

_PROFILE_JSON = """
{
  "basic": {"name": "张三", "school": "某大学", "major": "计算机", "degree": "本科", "grad_date": "2027-06"},
  "skills": ["Python", "MySQL"],
  "projects": [
    {"id": "P1", "name": "订单系统", "role": "后端", "period": "2026",
     "tech_stack": ["FastAPI", "Redis"], "description": "订单模块", "repo_url": "REPO"}
  ],
  "awards": [{"name": "蓝桥杯", "level": "省级", "date": "2025"}],
  "internships": []
}
""".replace("REPO", REPO_URL)

_KEY_FILES_JSON = '{"files": ["main.py"]}'
_REPORT_JSON = """
{
  "readme_summary": "示例仓库。",
  "tech_stack": ["Python"],
  "key_modules": [{"name": "main", "path": "main.py", "summary": "入口"}],
  "findings": [{"text": "main.py 实现了入口逻辑", "source_url": "REPO/blob/main/main.py"}],
  "related_project_id": "P1"
}
""".replace("REPO/blob", f"{REPO_URL}/blob")


class StubGitHub:
    def __init__(self, *, fail: bool = False, user_repos: list[dict[str, Any]] | None = None) -> None:
        self.fail = fail
        self.user_repos = user_repos or []

    def __enter__(self):
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def get_repo(self, owner: str, repo: str) -> dict[str, Any]:
        if self.fail:
            from app.core.errors import AppError

            raise AppError(42201, f"仓库 {owner}/{repo} 不存在或不是公开仓库", status=422)
        return {
            "full_name": f"{owner}/{repo}", "description": "demo",
            "html_url": REPO_URL, "stars": 42, "forks": 7, "language": "Python",
            "topics": [], "default_branch": "main",
            "pushed_at": "2026-03-01T00:00:00Z", "size_kb": 10,
        }

    def get_languages(self, owner: str, repo: str) -> dict[str, float]:
        return {"Python": 100.0}

    def get_readme(self, owner: str, repo: str, *, max_bytes: int) -> str | None:
        return "# demo"

    def list_tree(self, owner: str, repo: str, ref: str, *, max_entries: int) -> list[dict[str, Any]]:
        return [
            {"path": "README.md", "type": "blob", "size": 5},
            {"path": "main.py", "type": "blob", "size": 100},
        ]

    def read_file(self, owner: str, repo: str, path: str, ref: str = "", *, max_bytes: int) -> str | None:
        return "print('hi')"

    def list_user_repos(self, username: str, *, limit: int = 100) -> list[dict[str, Any]]:
        return list(self.user_repos)


def _stub_llm() -> GenericFakeChatModel:
    return GenericFakeChatModel(
        messages=iter([AIMessage(content=_PROFILE_JSON)])
    )


def _stub_llm_analysis() -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=_KEY_FILES_JSON), AIMessage(content=_REPORT_JSON)]))


@pytest.fixture()
def patched_backend(monkeypatch, tmp_path: Path):
    """替换 LLM / GitHub / 落盘 / 确认后的后台派发，返回收集器。

    saved：写盘的简历文件名；dispatched：确认画像后派发的 interview_id
    （初始化/核验的服务逻辑在 test_interviewer_init / test_research_whitelist 里测，
    API 层只验证派发，避免 TestClient 同步跑后台任务时发生真实 LLM 调用）。
    """
    from types import SimpleNamespace

    saved: list[Path] = []
    dispatched: list[int] = []

    def fake_save(data: bytes, ext: str) -> str:
        path = tmp_path / f"resume-{len(saved)}{ext}"
        path.write_bytes(data)
        saved.append(path)
        return f"uploads/{path.name}"

    def fake_resolve(relative: str | None):
        if not relative:
            return None
        candidate = tmp_path / Path(relative).name
        return candidate if candidate.exists() else None

    monkeypatch.setattr("app.services.storage.save_resume", fake_save)
    monkeypatch.setattr("app.services.storage.resolve_resume_path", fake_resolve)
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: _stub_llm())
    monkeypatch.setattr(
        "app.services.project_analysis.get_llm", lambda *a, **k: _stub_llm_analysis()
    )
    monkeypatch.setattr(
        "app.services.project_analysis.default_client", lambda: StubGitHub()
    )
    monkeypatch.setattr(
        "app.api.interviews.run_confirmation_tasks", lambda iid: dispatched.append(iid)
    )
    return SimpleNamespace(saved=saved, dispatched=dispatched)


def _sync(db) -> None:
    """结束当前读事务快照并失效缓存实例。

    MySQL 默认 REPEATABLE READ：本测试复用同一个会话，POST 请求里最后一次
    SELECT 会开启一个一直挂着的读事务，后台任务线程的提交在该快照里不可见
    （生产环境每个请求都是新会话，无此问题）。rollback 即开新快照。
    """
    db.rollback()
    db.expire_all()


def _create(client, headers, *, filename="resume.txt", content="张三的简历内容" * 5,
            repos: list[str] | None = None) -> Any:
    data: dict[str, Any] = {}
    if repos is not None:
        data["repo_urls"] = repos
    return client.post(
        "/api/v1/interviews",
        files={"resume": (filename, content.encode("utf-8"), "application/octet-stream")},
        data=data,
        headers=headers,
    )


def test_create_full_pipeline_to_awaiting_confirm(client, db, patched_backend):
    headers = register_and_login(client)
    response = _create(client, headers)
    assert response.status_code == 202, response.text
    interview_id = response.json()["id"]
    assert response.json()["status"] == "preparing"
    assert patched_backend.saved and patched_backend.saved[0].name.startswith("resume-")  # uuid 落盘，非原名

    # BackgroundTasks 已在响应后同步跑完 → 两任务完成，状态推进
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "done"
    assert interview.analysis_status == "done"
    assert interview.status == "awaiting_confirm"
    assert interview.profile["basic"]["name"] == "张三"
    assert interview.project_reports[0]["repo"]["stars"] == 42
    assert interview.project_reports[0]["findings"][0]["id"] == "F-001"


def test_create_validation_errors(client, db, patched_backend):
    headers = register_and_login(client, "validator")

    # 格式不支持 → 40001
    response = _create(client, headers, filename="resume.doc")
    assert response.status_code == 400
    assert response.json()["code"] == 40001

    # 超过 10MB → 40002
    response = _create(client, headers, content="x" * (10 * 1024 * 1024 + 1))
    assert response.status_code == 400
    assert response.json()["code"] == 40002

    # 空文件 → 40001
    response = _create(client, headers, content="")
    assert response.status_code == 400

    # 仓库地址改为简历识别：不传 repo_urls 仍可创建（202）
    response = _create(client, headers, repos=[])
    assert response.status_code == 202, response.text

    # 手工 repo_urls 若提供则仍校验：不合法 → 40000
    response = _create(client, headers, repos=["https://gitee.com/a/b"])
    assert response.status_code == 400
    assert response.json()["code"] == 40000

    # 仓库数量超上限 → 40000
    response = _create(client, headers, repos=[REPO_URL] * 4)
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_get_detail_and_list(client, db, patched_backend):
    headers = register_and_login(client, "reader")
    interview_id = _create(client, headers).json()["id"]
    _sync(db)  # 让复用会话丢弃创建请求时的旧实例（后台任务已提交新状态）

    detail = client.get(f"/api/v1/interviews/{interview_id}", headers=headers).json()
    assert detail["id"] == interview_id
    assert detail["status"] == "awaiting_confirm"
    assert detail["profile"]["basic"]["name"] == "张三"
    assert detail["project_reports"][0]["findings"][0]["source_url"].startswith(REPO_URL)
    assert detail["config"] is None  # 尚未确认

    listing = client.get("/api/v1/interviews", headers=headers).json()
    assert len(listing) == 1
    assert listing[0]["id"] == interview_id
    assert listing[0]["status"] == "awaiting_confirm"


def test_confirm_profile_saves_and_moves_to_initializing(client, db, patched_backend):
    headers = register_and_login(client, "confirmer")
    interview_id = _create(client, headers).json()["id"]
    _sync(db)

    body = {
        "profile": {
            "basic": {"name": "张三丰", "school": "新大学", "major": "软件工程",
                      "degree": "硕士", "grad_date": "2028"},
            "skills": ["Python", "Rust"],
            "projects": [
                {"id": "P1", "name": "订单系统 v2", "role": "后端", "period": "2026",
                 "tech_stack": ["FastAPI"], "description": "改过", "repo_url": REPO_URL},
                {"id": "P9", "name": "新项目", "role": None, "period": None,
                 "tech_stack": ["Vue"], "description": None, "repo_url": None},
            ],
            "awards": [], "internships": [],
        },
        "config": {"style": "犀利", "difficulty": 3, "position": "算法"},
    }
    response = client.put(f"/api/v1/interviews/{interview_id}/profile", json=body, headers=headers)
    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["status"] == "initializing"
    assert detail["config"]["difficulty"] == 3
    # 项目 id 重新归一化
    assert [p["id"] for p in detail["profile"]["projects"]] == ["P1", "P2"]

    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.profile["projects"][0]["name"] == "订单系统 v2"
    assert interview.config == {"style": "犀利", "difficulty": 3, "position": "算法"}

    # 重复确认 → 42202
    response = client.put(f"/api/v1/interviews/{interview_id}/profile", json=body, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == 42202

    # P2：确认后派发了「初始化 ∥ 核验」后台任务（只派发一次）
    assert patched_backend.dispatched == [interview_id]


def test_confirm_before_ready_rejected(client, db, patched_backend):
    headers = register_and_login(client, "earlybird")
    body = {"profile": {"basic": {}, "skills": [], "projects": [], "awards": [], "internships": []},
            "config": {"style": "严谨", "difficulty": 2, "position": "后端"}}
    response = client.post("/api/v1/interviews",
                           files={"resume": ("r.txt", b"resume", "application/octet-stream")},
                           data={"repo_urls": [REPO_URL]}, headers=headers)
    interview_id = response.json()["id"]
    # 任务已完成推进到 awaiting_confirm 之前（status=preparing）时不可确认 ——
    # 这里直接用尚未确认的状态：先造一个 failed 的分析任务场景
    _sync(db)
    interview = db.get(Interview, interview_id)
    interview.analysis_status = "failed"
    interview.status = "preparing"
    db.commit()

    response = client.put(f"/api/v1/interviews/{interview_id}/profile", json=body, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == 42202


def test_retry_parse_recovers_from_failure(client, db, patched_backend, monkeypatch):
    headers = register_and_login(client, "retrier")

    # 先让简历解析失败（LLM 输出不可解析）
    bad_llm = GenericFakeChatModel(messages=iter([AIMessage(content="坏"), AIMessage(content="还是坏")]))
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: bad_llm)
    interview_id = _create(client, headers).json()["id"]

    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "failed"
    assert interview.warnings[0]["task"] == "parse"
    assert interview.status == "preparing"  # 未推进

    # 不允许重试未失败的任务 / 未知任务
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/analysis", headers=headers)
    assert response.status_code == 422 and response.json()["code"] == 42202
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/bogus", headers=headers)
    assert response.status_code == 400

    # 换回正常 LLM 后重试 parse → 成功并推进 awaiting_confirm
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: _stub_llm())
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/parse", headers=headers)
    assert response.status_code == 202

    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "done"
    assert interview.status == "awaiting_confirm"


def test_delete_cascades_and_removes_file(client, db, patched_backend, monkeypatch, tmp_path):
    headers = register_and_login(client, "deleter")
    interview_id = _create(client, headers).json()["id"]

    _sync(db)
    interview = db.get(Interview, interview_id)
    db.add(Message(interview_id=interview_id, seq=1, role="interviewer", content="你好"))
    db.commit()

    removed: list[str] = []
    monkeypatch.setattr("app.services.storage.remove_resume", lambda rel: removed.append(rel) or True)

    response = client.delete(f"/api/v1/interviews/{interview_id}", headers=headers)
    assert response.status_code == 204
    _sync(db)
    assert db.get(Interview, interview_id) is None
    assert db.scalars(select(Message).where(Message.interview_id == interview_id)).all() == []
    assert removed and removed[0].startswith("uploads/")


def test_access_other_users_interview_forbidden(client, db, patched_backend):
    owner_headers = register_and_login(client, "owner01")
    other_headers = register_and_login(client, "other01")
    interview_id = _create(client, owner_headers).json()["id"]

    response = client.get(f"/api/v1/interviews/{interview_id}", headers=other_headers)
    assert response.status_code == 403
    assert response.json()["code"] == 40301

    response = client.delete(f"/api/v1/interviews/{interview_id}", headers=other_headers)
    assert response.status_code == 403


def test_end_to_end_flow_pages_data(client, db, patched_backend):
    """P1 完成标志链路：上传 → 画像 + 项目分析 → 编辑确认。"""
    headers = register_and_login(client, "flow01")
    created = _create(client, headers).json()
    interview_id = created["id"]
    _sync(db)

    detail = client.get(f"/api/v1/interviews/{interview_id}", headers=headers).json()
    assert detail["parse_status"] == "done" and detail["analysis_status"] == "done"

    # 用户在画像里修正了姓名并确认
    profile = detail["profile"]
    profile["basic"]["name"] = "张三（已核对）"
    body = {"profile": profile, "config": {"style": "温和", "difficulty": 1, "position": "前端"}}
    response = client.put(f"/api/v1/interviews/{interview_id}/profile", json=body, headers=headers)
    assert response.status_code == 200
    detail = response.json()
    assert detail["status"] == "initializing"
    assert detail["profile"]["basic"]["name"] == "张三（已核对）"
    # 响应在后台任务执行前构建：init/research 仍为 pending（派发已记录，
    # 服务逻辑由 test_interviewer_init / test_research_whitelist 覆盖）
    assert detail["init_status"] == "pending"
    assert detail["research_status"] == "pending"
    assert patched_backend.dispatched == [interview_id]


def test_retry_research_and_init_state_rules(client, db, patched_backend, monkeypatch):
    """P2：research / init 可在 initializing/ready 状态重试；preparing 时拒绝。"""
    headers = register_and_login(client, "retrier2")
    interview_id = _create(client, headers).json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    interview.status = "ready"
    interview.init_status = "done"
    interview.research_status = "failed"
    db.commit()

    calls: list[str] = []
    monkeypatch.setattr("app.services.research.run_research", lambda iid: calls.append("research"))
    monkeypatch.setattr("app.services.interviewer_init.run_init", lambda iid: calls.append("init"))

    # research 失败 → 可重试
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/research", headers=headers)
    assert response.status_code == 202, response.text
    assert calls == ["research"]

    # init 未失败 → 42202
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/init", headers=headers)
    assert response.status_code == 422 and response.json()["code"] == 42202

    # init 失败后可重试；parse 在 ready 状态不允许重试
    _sync(db)
    interview = db.get(Interview, interview_id)
    interview.init_status = "failed"
    interview.research_status = "done"
    db.commit()
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/init", headers=headers)
    assert response.status_code == 202
    assert calls == ["research", "init"]
    response = client.post(f"/api/v1/interviews/{interview_id}/retry/parse", headers=headers)
    assert response.status_code == 422 and response.json()["code"] == 42202


# --------------------------------------------------------------------------- #
# 仓库来源改为简历：正则抽取 / 并发分析 / needs_repos / 主页候选
# --------------------------------------------------------------------------- #
_PROFILE_NO_REPO_JSON = """
{
  "basic": {"name": "张三", "school": "某大学", "major": "计算机", "degree": "本科", "grad_date": "2027-06"},
  "skills": ["Python", "Vue"],
  "projects": [
    {"id": "P1", "name": "Hello-World 示例系统", "role": "后端", "period": "2026",
     "tech_stack": ["Python"], "description": "hello world 演示项目", "repo_url": null}
  ],
  "awards": [], "internships": []
}
"""


def test_create_extracts_repo_from_resume_text(client, db, patched_backend):
    headers = register_and_login(client, "resumerepo")
    content = f"张三的简历\n项目：Hello-World 示例系统\n仓库地址 {REPO_URL}\n"
    response = _create(client, headers, content=content)
    assert response.status_code == 202, response.text
    interview_id = response.json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.status == "awaiting_confirm"
    assert interview.parse_status == "done"
    assert interview.analysis_status == "done"
    assert interview.repo_urls == [REPO_URL]
    assert interview.project_reports and interview.project_reports[0]["repo"]["url"] == REPO_URL
    assert interview.repo_candidates
    assert interview.repo_candidates[0]["source"] == "resume_regex"


def test_create_too_many_repos_needs_selection_and_can_select(client, db, patched_backend):
    headers = register_and_login(client, "manyrepos")
    urls = [f"https://github.com/octocat/Repo{i}" for i in range(1, 5)]
    content = "项目仓库：\n" + "\n".join(urls) + "\n"
    interview_id = _create(client, headers, content=content).json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.analysis_status == "needs_repos"
    assert interview.status == "awaiting_confirm"
    assert interview.repo_candidates
    regex_candidates = [c for c in interview.repo_candidates if c["source"] == "resume_regex"]
    assert len(regex_candidates) == 4
    assert any(c["source"] == "llm_profile" for c in interview.repo_candidates)  # 补充候选合并
    assert interview.project_reports is None

    # 超过 3 个候选时由用户自己把仓库匹配到项目，再重新触发分析
    response = client.put(
        f"/api/v1/interviews/{interview_id}/repos",
        json={
            "repo_urls": [REPO_URL],
            "project_matches": [{"url": REPO_URL, "project_id": "P1"}],
        },
        headers=headers,
    )
    assert response.status_code == 202, response.text
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.repo_urls == [REPO_URL]
    assert interview.analysis_status == "done"
    assert interview.project_reports and len(interview.project_reports) == 1
    assert interview.profile["projects"][0]["repo_url"] == REPO_URL
    candidate = next(c for c in interview.repo_candidates if c["url"] == REPO_URL)
    assert candidate["project_id"] == "P1"


def test_create_no_repo_needs_repos_and_confirm_without_repo(
    client, db, patched_backend, monkeypatch
):
    headers = register_and_login(client, "norepo")
    monkeypatch.setattr(
        "app.services.resume_parser.get_llm",
        lambda *a, **k: GenericFakeChatModel(messages=iter([AIMessage(content=_PROFILE_NO_REPO_JSON)])),
    )
    content = "张三的简历，没有任何 GitHub 地址"
    interview_id = _create(client, headers, content=content).json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "done"
    assert interview.analysis_status == "needs_repos"
    assert interview.status == "awaiting_confirm"
    assert not interview.project_reports

    detail = client.get(f"/api/v1/interviews/{interview_id}", headers=headers).json()
    assert detail["analysis_status"] == "needs_repos"
    assert detail["repo_candidates"] is None

    # 不填仓库也能确认画像进入面试初始化
    body = {
        "profile": _json_loads_profile(),
        "config": {"style": "严谨", "difficulty": 2, "position": "后端"},
    }
    response = client.put(f"/api/v1/interviews/{interview_id}/profile", json=body, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "initializing"


def test_create_homepage_only_auto_binds_matched_repo(
    client, db, patched_backend, monkeypatch
):
    headers = register_and_login(client, "homepage")
    monkeypatch.setattr(
        "app.services.resume_parser.get_llm",
        lambda *a, **k: GenericFakeChatModel(messages=iter([AIMessage(content=_PROFILE_NO_REPO_JSON)])),
    )
    user_repos = [
        {
            "name": "Hello-World", "full_name": "octocat/Hello-World",
            "description": "My first repository on GitHub!",
            "html_url": REPO_URL, "topics": [], "language": "Python",
            "stars": 42, "forks": 1, "fork": False,
            "pushed_at": "2026-03-01T00:00:00Z", "default_branch": "main",
        },
        {
            "name": "Unrelated-Repo", "full_name": "octocat/Unrelated-Repo",
            "description": "something else", "html_url": "https://github.com/octocat/Unrelated-Repo",
            "topics": [], "language": "Go", "stars": 1, "forks": 0, "fork": False,
            "pushed_at": "2026-01-01T00:00:00Z", "default_branch": "main",
        },
    ]
    monkeypatch.setattr(
        "app.services.project_analysis.default_client",
        lambda: StubGitHub(user_repos=user_repos),
    )
    content = "主页 https://github.com/octocat"
    interview_id = _create(client, headers, content=content).json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.status == "awaiting_confirm"
    assert interview.homepage_urls == ["https://github.com/octocat"]
    assert interview.repo_candidates and len(interview.repo_candidates) == 2
    assert all(c["source"] == "homepage_match" for c in interview.repo_candidates)
    assert interview.repo_candidates[0]["url"] == REPO_URL
    assert interview.repo_candidates[0]["project_id"] == "P1"
    # 负责人确认：主页匹配出的仓库自动绑定并分析，无需二次确认
    assert interview.repo_urls == [REPO_URL]
    assert interview.analysis_status == "done"
    assert interview.project_reports and interview.project_reports[0]["repo"]["url"] == REPO_URL
    assert interview.profile["projects"][0]["repo_url"] == REPO_URL


def test_create_homepage_only_unmatched_stays_needs_repos(
    client, db, patched_backend, monkeypatch
):
    headers = register_and_login(client, "homepagenomatch")
    monkeypatch.setattr(
        "app.services.resume_parser.get_llm",
        lambda *a, **k: GenericFakeChatModel(messages=iter([AIMessage(content=_PROFILE_NO_REPO_JSON)])),
    )
    user_repos = [{
        "name": "Unrelated-Repo", "full_name": "octocat/Unrelated-Repo",
        "description": "something else", "html_url": "https://github.com/octocat/Unrelated-Repo",
        "topics": [], "language": "Go", "stars": 1, "forks": 0, "fork": False,
        "pushed_at": "2026-01-01T00:00:00Z", "default_branch": "main",
    }]
    monkeypatch.setattr(
        "app.services.project_analysis.default_client",
        lambda: StubGitHub(user_repos=user_repos),
    )
    interview_id = _create(client, headers, content="主页 https://github.com/octocat").json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.status == "awaiting_confirm"
    assert interview.analysis_status == "needs_repos"
    assert not interview.repo_urls
    assert not interview.project_reports
    assert interview.repo_candidates and interview.repo_candidates[0]["project_id"] is None


def test_create_homepage_more_than_three_matched_requires_user_matching(
    client, db, patched_backend, monkeypatch
):
    headers = register_and_login(client, "homepagemany")
    profile = {
        "basic": {"name": "张三"}, "skills": ["Python"],
        "projects": [
            {"id": f"P{i}", "name": f"alpha{i} 项目" if i == 1 else f"{name} 项目",
             "tech_stack": [], "description": None, "repo_url": None}
            for i, name in enumerate(["alpha1", "beta2", "gamma3", "delta4"], start=1)
        ],
        "awards": [], "internships": [],
    }
    import json as _json
    monkeypatch.setattr(
        "app.services.resume_parser.get_llm",
        lambda *a, **k: GenericFakeChatModel(
            messages=iter([AIMessage(content=_json.dumps(profile, ensure_ascii=False))])
        ),
    )
    names = ["alpha1", "beta2", "gamma3", "delta4"]
    user_repos = [{
        "name": name, "full_name": f"octocat/{name}",
        "description": f"{name} description", "html_url": f"https://github.com/octocat/{name}",
        "topics": [], "language": "Python", "stars": 1, "forks": 0, "fork": False,
        "pushed_at": "2026-01-01T00:00:00Z", "default_branch": "main",
    } for name in names]
    monkeypatch.setattr(
        "app.services.project_analysis.default_client",
        lambda: StubGitHub(user_repos=user_repos),
    )
    interview_id = _create(client, headers, content="主页 https://github.com/octocat").json()["id"]
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.status == "awaiting_confirm"
    assert interview.analysis_status == "needs_repos"
    assert not interview.repo_urls
    assert not interview.project_reports
    # 4 个匹配候选超过上限，交用户自己匹配项目
    assert sum(1 for c in interview.repo_candidates if c.get("project_id")) == 4


def test_update_repos_validation_and_state_rules(client, db, patched_backend):
    headers = register_and_login(client, "reposupdate")
    interview_id = _create(client, headers).json()["id"]
    _sync(db)
    # 当前已是 awaiting_confirm；空/非法/超量均拒绝
    for payload in ({"repo_urls": []}, {"repo_urls": ["https://gitee.com/a/b"]},
                    {"repo_urls": [REPO_URL] * 4}):
        response = client.put(
            f"/api/v1/interviews/{interview_id}/repos", json=payload, headers=headers
        )
        assert response.status_code == 400
        assert response.json()["code"] == 40000

    response = client.put(
        f"/api/v1/interviews/{interview_id}/repos",
        json={"repo_urls": [REPO_URL]},
        headers=headers,
    )
    assert response.status_code == 202, response.text
    _sync(db)
    interview = db.get(Interview, interview_id)
    assert interview.analysis_status == "done"

    # 确认进入 initializing 后不允许再改仓库
    body = {
        "profile": _json_loads_profile(),
        "config": {"style": "严谨", "difficulty": 2, "position": "后端"},
    }
    assert client.put(f"/api/v1/interviews/{interview_id}/profile", json=body, headers=headers).status_code == 200
    response = client.put(
        f"/api/v1/interviews/{interview_id}/repos",
        json={"repo_urls": [REPO_URL]},
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["code"] == 42202


def _json_loads_profile() -> dict[str, Any]:
    import json as _json

    return _json.loads(_PROFILE_NO_REPO_JSON)
