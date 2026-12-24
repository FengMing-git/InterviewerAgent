"""P5 真实浏览器端到端验收（Playwright + 系统 Chrome + 隔离 E2E MySQL 库）。

运行：
    uv run --with playwright python backend/tests/e2e_p5_browser.py

不打印/保存任何密钥；使用合成简历与临时测试账号，结束后删除隔离库与合成上传文件。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from dotenv import dotenv_values
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
ENV = dotenv_values(BACKEND / ".env")
E2E_DB = "intervieweragent_e2e"
PORT = 8012
BASE = f"http://127.0.0.1:{PORT}"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
USERNAME = "e2euser01"
PASSWORD = "password123"


def create_e2e_db():
    base = make_url(ENV["DATABASE_URL"])
    server = create_engine(base.set(database=""))
    with server.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {E2E_DB}"))
        conn.execute(text(f"CREATE DATABASE {E2E_DB} CHARACTER SET utf8mb4"))
        conn.commit()
    server.dispose()
    return base.set(database=E2E_DB)


def wait_health(timeout=40):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/api/v1/health", timeout=2) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("后端服务未在预期时间内就绪")


def main() -> None:
    e2e_url = create_e2e_db()
    env = dict(os.environ)
    env["DATABASE_URL"] = e2e_url.render_as_string(hide_password=False)
    env["REGISTRATION_ENABLED"] = "true"
    log_file = open(tempfile.NamedTemporaryFile(delete=False, suffix=".log").name, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(PORT), "--log-level", "warning"],
        cwd=BACKEND, env=env, stdout=log_file, stderr=subprocess.STDOUT,
    )
    resume_file = Path(tempfile.gettempdir()) / "p5_e2e_synthetic_resume.txt"
    resume_file.write_text(
        "张测试\n某大学 计算机科学与技术 本科 2027-06\n技能：Python、MySQL、缓存\n"
        "项目：Hello-World 示例项目，负责使用 Python 实现缓存优化查询，降低重复数据库访问。\n",
        encoding="utf-8",
    )
    engine = create_engine(e2e_url)
    uploaded_name: str | None = None
    try:
        wait_health()
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, headless=True)
            context = browser.new_context(accept_downloads=True, viewport={"width": 1280, "height": 900})
            page = context.new_page()
            page.set_default_timeout(20000)
            page.on("dialog", lambda dialog: dialog.accept())

            # 1. 注册
            page.goto(f"{BASE}/register")
            page.locator("#username").fill(USERNAME)
            page.locator("#password").fill(PASSWORD)
            page.locator("#password2").fill(PASSWORD)
            page.get_by_role("button", name="注册并登录").click()
            page.wait_for_url(f"{BASE}/", timeout=15000)
            expect(page.get_by_role("link", name="模型设置")).to_be_visible()

            # 2. 设置页保存并删除自定义模型
            page.goto(f"{BASE}/settings")
            expect(page.get_by_text("当前状态")).to_be_visible()
            page.locator("#baseUrl").fill(ENV["LLM_BASE_URL"])
            page.locator("#model").fill(ENV["LLM_MODEL"])
            page.locator("#apiKey").fill(ENV["LLM_API_KEY"])
            page.get_by_role("button", name="保存配置").click()
            expect(page.get_by_text("自定义模型配置已保存")).to_be_visible()
            expect(page.get_by_text(f"自定义模型（{ENV['LLM_MODEL']}）")).to_be_visible()
            page.get_by_role("button", name="删除自定义配置").click()
            expect(page.get_by_text("已删除自定义模型配置")).to_be_visible()
            expect(page.get_by_text("项目默认模型", exact=True)).to_be_visible()
            assert ENV["LLM_API_KEY"] not in page.content()

            # 3. 新建面试：隐私告知、未勾选不可提交、上传合成简历
            page.goto(f"{BASE}/new")
            expect(page.get_by_text("30 天后自动删除")).to_be_visible()
            expect(page.get_by_text("最多前 10 页会发送至 AI Studio")).to_be_visible()
            page.locator("#resume").set_input_files(str(resume_file))
            page.locator('input[placeholder="https://github.com/<owner>/<repo>"]').fill(
                "https://github.com/octocat/Hello-World")
            submit_btn = page.get_by_role("button", name="上传并开始解析")
            expect(submit_btn).to_be_disabled()
            page.locator('input[type="checkbox"]').check()
            expect(submit_btn).to_be_enabled()
            submit_btn.click()
            page.wait_for_url("**/prepare?id=*", timeout=20000)
            interview_id = int(parse_qs(urlparse(page.url).query)["id"][0])
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_prepare.png"), full_page=True)

            # 4. 完成准备：确认画像 → 初始化 → 进入面试
            confirm = page.get_by_role("button", name="确认画像，开始初始化")
            expect(confirm).to_be_visible(timeout=180000)
            confirm.click()
            enter = page.get_by_role("link", name="进入面试")
            expect(enter).to_be_visible(timeout=180000)
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_ready.png"), full_page=True)

            # 触发排队：直接向隔离 E2E 库写入 10 个 running 会话
            with engine.begin() as conn:
                uid = conn.execute(text("SELECT id FROM users WHERE username=:u"),
                                   {"u": USERNAME}).scalar_one()
                for _ in range(10):
                    conn.execute(text("INSERT INTO interviews (user_id, status) VALUES (:u, 'running')"),
                                 {"u": uid})
            enter.click()
            page.wait_for_url("**/interview?id=*", timeout=15000)
            page.get_by_role("button", name="开始面试").click()
            expect(page.get_by_text("已进入排队")).to_be_visible(timeout=15000)
            expect(page.get_by_text("排队期间不消耗免费额度")).to_be_visible()
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_queued.png"), full_page=True)
            # 释放一个空位，页面应自动轮询 start 后进入 running
            with engine.begin() as conn:
                seeded = conn.execute(text(
                    "SELECT id FROM interviews WHERE user_id=:u AND status='running' AND id<>:i ORDER BY id LIMIT 1"),
                    {"u": uid, "i": interview_id}).scalar_one()
                conn.execute(text("UPDATE interviews SET status='finished' WHERE id=:id"), {"id": seeded})
            textarea = page.get_by_label("你的回答")
            expect(textarea).to_be_visible(timeout=25000)
            expect(page.get_by_text("面试进行中")).to_be_visible()

            # 5. 回答问题并停止生成，然后重试本轮
            textarea.fill("我负责使用 Python 实现缓存模块，并优化了数据库查询性能。")
            page.get_by_role("button", name="提交回答").click()
            stop_btn = page.get_by_role("button", name="停止生成")
            expect(stop_btn).to_be_visible(timeout=5000)
            stop_btn.click()
            # 同步后应看到待重试回答或已完成的新提问
            page.wait_for_timeout(1500)
            retry_btn = page.get_by_role("button", name="重试本轮回答")
            if retry_btn.count() > 0 and retry_btn.is_visible():
                retry_btn.click()
            else:
                # 若模型在停止点击前已完成，则继续提交下一轮回答
                if textarea.is_visible():
                    textarea.fill("缓存采用失效策略避免脏数据，并记录命中率。")
                    page.get_by_role("button", name="提交回答").click()
            # 等待至少 3 条消息（开场 + 回答 + 面试官提问）
            page.wait_for_function(
                "document.querySelectorAll('section[aria-label=\"面试对话\"] article').length >= 3",
                timeout=180000,
            )
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_interview.png"), full_page=True)

            # 6. 正常结束面试 → 报告页
            page.get_by_role("button", name="结束面试").click()
            page.wait_for_url("**/report?id=*", timeout=30000)
            expect(page.locator("h1", has_text="面试评估报告")).to_be_visible(timeout=30000)
            expect(page.get_by_text("内容由 AI 生成，仅供训练参考")).to_be_visible()
            page.wait_for_function(
                "document.body.innerText.includes('综合得分') || document.body.innerText.includes('材料不足，未评分')",
                timeout=180000,
            )
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_report.png"), full_page=True)

            # 下载 Markdown 导出
            with page.expect_download(timeout=30000) as download_info:
                page.get_by_role("button", name="下载 Markdown").click()
            download = download_info.value
            downloaded_path = Path(tempfile.gettempdir()) / download.suggested_filename
            download.save_as(str(downloaded_path))
            md = downloaded_path.read_text(encoding="utf-8")
            assert "内容由 AI 生成，仅供训练参考" in md and "面试评估报告" in md

            # 7. 回放页与首页额度展示
            page.get_by_role("link", name="面试回放").click()
            page.wait_for_url("**/replay?id=*", timeout=15000)
            expect(page.get_by_text("内容由 AI 生成，仅供训练参考")).to_be_visible()
            expect(page.get_by_text("我负责使用 Python 实现缓存模块").first).to_be_visible(timeout=15000)
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_replay.png"), full_page=True)
            page.goto(f"{BASE}/")
            expect(page.get_by_text("今日免费面试额度剩余 3 / 4 场")).to_be_visible(timeout=15000)
            page.screenshot(path=str(Path(tempfile.gettempdir()) / "p5_e2e_home.png"), full_page=True)

            # 记录上传文件用于清理
            with engine.connect() as conn:
                uploaded_name = conn.execute(
                    text("SELECT resume_path FROM interviews WHERE id=:i"),
                    {"i": interview_id}).scalar()
            browser.close()
        print("E2E_BROWSER_ACCEPTANCE_OK")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()
        engine.dispose()
        # 清理本次 E2E 在隔离库中记录的上传原件（仅限 backend/uploads 内）
        try:
            with engine.connect() as conn:
                paths = [row[0] for row in conn.execute(text(
                    "SELECT resume_path FROM interviews WHERE resume_path IS NOT NULL")).all()]
            for rel in paths:
                candidate = BACKEND / rel
                if candidate.parent.resolve() == (BACKEND / "uploads").resolve() and candidate.is_file():
                    candidate.unlink()
        except Exception:
            pass
        resume_file.unlink(missing_ok=True)
        base = make_url(ENV["DATABASE_URL"])
        server = create_engine(base.set(database=""))
        try:
            with server.connect() as conn:
                conn.execute(text(f"DROP DATABASE IF EXISTS {E2E_DB}"))
                conn.commit()
        finally:
            server.dispose()


if __name__ == "__main__":
    main()
