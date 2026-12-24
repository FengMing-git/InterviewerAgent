"""简历仓库来源原型实验（可重复）。

默认运行离线实验：
  1. 简历文本抽取：旧抽取 vs 新抽取（PDF 链接注解 / DOCX hyperlink 关系目标）；
  2. GitHub 地址正则：旧朴素正则 vs 新规则（仓库/主页/归一化与误报控制）；
  3. 语料：真实 backend/uploads/ 简历 + 合成格式样例（PDF/DOCX 链接）。

可选联网实验（需要 backend/.env）：
  --live-match   用真实 GitHub API 列出 LiXin1229 / octocat 公开仓库并跑主页匹配；
  --live-timing  用真实 LLM + GitHub 测单人/并发仓库分析耗时（消耗 token）。

用法（仓库根目录）：
    uv run python backend/scripts/repo_source_experiments.py
    uv run python backend/scripts/repo_source_experiments.py --live-match
    uv run python backend/scripts/repo_source_experiments.py --live-timing
"""

from __future__ import annotations

import argparse
import base64
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import pymupdf  # noqa: E402
from docx import Document as DocxDocument  # noqa: E402
from docx.opc.constants import RELATIONSHIP_TYPE as RT  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

from app.services.resume_parser import extract_github_refs, extract_text  # noqa: E402


# --------------------------------------------------------------------------- #
# 旧抽取基线（用于对照，不进入业务流程）
# --------------------------------------------------------------------------- #
def old_extract_pdf(path: Path) -> str:
    with pymupdf.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)


def old_extract_docx(path: Path) -> str:
    doc = DocxDocument(path)
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)


def old_extract_plain(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gbk", errors="replace")


def add_docx_hyperlink(paragraph, url: str, label: str) -> None:
    rel_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rel_id)
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def build_format_cases(tmp: Path) -> list[tuple[str, Path, str, str, list[str]]]:
    """返回 (名称, 路径, 旧抽取, 新抽取, 期望 URL 列表) 列表。"""
    cases: list[tuple[str, Path, str, str, list[str]]] = []

    real_pdf = BACKEND / "uploads" / "361d8d1834fb4ced83cd6e73101dc34f.pdf"
    real_txt = BACKEND / "uploads" / "5088eff41f9740da835dd5700a67bdcb.txt"
    if real_pdf.is_file():
        cases.append(("real_pdf", real_pdf, "pdf", "https://github.com/LiXin1229", []))
    if real_txt.is_file():
        cases.append((
            "real_txt", real_txt, "txt", "https://github.com/octocat/Hello-World", []
        ))

    visible_pdf = tmp / "visible.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 60), "Resume with enough visible text for text layer check.")
        page.insert_text((72, 90), "GitHub: https://github.com/octocat/Hello-World")
        doc.save(visible_pdf)
    cases.append((
        "pdf_visible", visible_pdf, "pdf", "https://github.com/octocat/Hello-World", []
    ))

    annot_pdf = tmp / "annot.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 60), "Resume with enough visible text for text layer check.")
        page.insert_text((72, 90), "Project: code link")
        page.insert_link({
            "kind": pymupdf.LINK_URI,
            "from": pymupdf.Rect(70, 80, 170, 100),
            "uri": "https://github.com/octocat/Hello-World",
        })
        doc.save(annot_pdf)
    cases.append((
        "pdf_annotation", annot_pdf, "pdf", "https://github.com/octocat/Hello-World", []
    ))

    visible_docx = tmp / "visible.docx"
    doc = DocxDocument()
    doc.add_paragraph("Resume with enough visible text.")
    doc.add_paragraph("https://github.com/octocat/Hello-World")
    doc.save(visible_docx)
    cases.append((
        "docx_visible", visible_docx, "docx", "https://github.com/octocat/Hello-World", []
    ))

    annot_docx = tmp / "annot.docx"
    doc = DocxDocument()
    doc.add_paragraph("Resume with enough visible text.")
    para = doc.add_paragraph("仓库：")
    add_docx_hyperlink(para, "https://github.com/octocat/Hello-World", "GitHub 链接")
    doc.save(annot_docx)
    cases.append((
        "docx_hyperlink", annot_docx, "docx", "https://github.com/octocat/Hello-World", []
    ))

    table_docx = tmp / "table.docx"
    doc = DocxDocument()
    doc.add_paragraph("Resume with enough visible text.")
    table = doc.add_table(rows=1, cols=1)
    cell_para = table.rows[0].cells[0].paragraphs[0]
    cell_para.add_run("项目 ")
    add_docx_hyperlink(cell_para, "https://github.com/user.name/repo.name.git", "仓库")
    doc.save(table_docx)
    cases.append((
        "docx_table_hyperlink", table_docx, "docx",
        "https://github.com/user.name/repo.name.git", []
    ))
    return cases


def run_extraction_experiment() -> dict[str, object]:
    tmp = Path(tempfile.mkdtemp(prefix="repo-exp-"))
    cases = build_format_cases(tmp)
    rows = []
    old_hit = new_hit = 0
    for name, path, kind, expected, _extra in cases:
        old_text = (
            old_extract_pdf(path) if kind == "pdf"
            else old_extract_docx(path) if kind == "docx"
            else old_extract_plain(path)
        )
        new_text = extract_text(path)
        old_ok = expected in old_text
        new_ok = expected in new_text
        old_hit += int(old_ok)
        new_hit += int(new_ok)
        rows.append({
            "case": name,
            "old_recall": old_ok,
            "new_recall": new_ok,
            "old_len": len(old_text),
            "new_len": len(new_text),
        })
    print("\n== 1. 文本抽取保真（含 PDF 注解 / DOCX hyperlink） ==")
    print(f"{'case':22} {'old':6} {'new':6}")
    for row in rows:
        print(f"{row['case']:22} {str(row['old_recall']):6} {str(row['new_recall']):6}")
    print(f"总体召回（格式样例）: old {old_hit}/{len(cases)}，new {new_hit}/{len(cases)}")
    return {"rows": rows, "old_recall": old_hit, "new_recall": new_hit, "total": len(cases)}


# --------------------------------------------------------------------------- #
# 地址抽取规则实验
# --------------------------------------------------------------------------- #
NAIVE_REPO_RE = re.compile(r"https?://github\.com/[^\s)\]，。；]+")
NAIVE_PROFILE_RE = re.compile(r"^https?://github\.com/[\w.-]+$")


def naive_extract(text: str) -> tuple[list[str], list[str]]:
    repos: list[str] = []
    profiles: list[str] = []
    for match in NAIVE_REPO_RE.finditer(text):
        url = match.group(0).rstrip(".,;:!?")
        suffix = url.split("github.com/", 1)[1].split("/", 1)[1:]
        if len(suffix) == 0 or "/" not in url.split("github.com/", 1)[1]:
            if url.count("/") == 4:
                profiles.append(url)
            continue
        repos.append(url.removesuffix(".git") if url.endswith(".git") else url)
    return repos, profiles


def run_address_experiment() -> dict[str, object]:
    cases = [
        ("仓库：https://github.com/octocat/Hello-World",
         ["https://github.com/octocat/Hello-World"], []),
        ("Git 仓库：https://github.com/LiXin1229", [], ["https://github.com/LiXin1229"]),
        ("clone http://github.com/user.name/repo.name.git",
         ["https://github.com/user.name/repo.name"], []),
        ("github.com/foo/bar/tree/main", ["https://github.com/foo/bar"], []),
        ("链接：https://github.com/foo/bar/。", ["https://github.com/foo/bar"], []),
        ("[项目](https://github.com/foo/bar)", ["https://github.com/foo/bar"], []),
        ("git@github.com:foo/bar.git", ["https://github.com/foo/bar"], []),
        ("https://www.github.com/foo/bar", ["https://github.com/foo/bar"], []),
        ("主页 https://github.com/foo?tab=repositories", [], ["https://github.com/foo"]),
        ("https://github.com/Foo/Bar 和 https://github.com/foo/bar",
         ["https://github.com/Foo/Bar"], []),
        # 负例：不能把保留路径/其他域名/Gist 当仓库
        ("https://github.com/features/copilot", [], []),
        ("https://notgithub.com/foo/bar", [], []),
        ("https://gist.github.com/foo/123", [], []),
    ]
    old_ok = new_ok = 0
    for text, expected_repos, expected_profiles in cases:
        old_repos, old_profiles = naive_extract(text)
        new_repos, new_profiles = extract_github_refs(text)
        old_ok += int(
            [u.lower() for u in old_repos] == [u.lower() for u in expected_repos]
            and old_profiles == expected_profiles
        )
        new_ok += int(
            [u.lower() for u in new_repos] == [u.lower() for u in expected_repos]
            and new_profiles == expected_profiles
        )
    print("\n== 2. GitHub 地址抽取规则 ==")
    print(f"规则语料 13 条：旧朴素正则 {old_ok}/{len(cases)}，新规则 {new_ok}/{len(cases)}")
    # 真实简历语料
    print("\n== 2b. 真实简历（uploads/）抽取结果 ==")
    for name in ("361d8d1834fb4ced83cd6e73101dc34f.pdf", "5088eff41f9740da835dd5700a67bdcb.txt"):
        path = BACKEND / "uploads" / name
        if not path.is_file():
            continue
        text = extract_text(path)
        repos, profiles = extract_github_refs(text)
        print(f"{name}: repos={repos} profiles={profiles}")
    return {"old_ok": old_ok, "new_ok": new_ok, "total": len(cases)}


# --------------------------------------------------------------------------- #
# 主页→用户仓库→项目匹配（联网原型）
# --------------------------------------------------------------------------- #
def run_live_matching() -> None:
    from app.agent.tools.github import GitHubClient
    from app.config import settings
    from app.services.project_analysis import match_profile_to_repos

    projects_by_user = {
        "LiXin1229": [
            {
                "id": "P1", "name": "灵犀刷题", "tech_stack": ["vue3", "typescript", "pinia", "d3.js", "express", "mysql"],
                "description": "独立设计迭代开发，集 LLM 面试问答、可编辑思维导图、笔记管理、文件预览于一体的一站式面试准备平台；SSE fetch ReadableStream LRU AbortController Markdown 编辑器",
            },
            {
                "id": "P2", "name": "deep-blup3.0 后台管理系统", "tech_stack": ["element-plus", "echarts", "lodash-es"],
                "description": "后台管理系统菜单、账号等新页面开发，按需引入 element-plus 和 echarts",
            },
        ],
        "octocat": [
            {
                "id": "P1", "name": "Hello-World 示例系统", "tech_stack": ["Python"],
                "description": "基于 Python 的演示项目，包含核心脚本与 README 文档",
            },
            {
                "id": "P2", "name": "校园二手交易平台", "tech_stack": ["Vue", "Spring Boot", "MySQL"],
                "description": "校园二手交易",
            },
        ],
    }
    client = GitHubClient(token=settings.github_token, proxy=settings.proxy_url or None)
    print("\n== 3. GitHub 主页→公开仓库→项目匹配（真实 API） ==")
    try:
        for user, projects in projects_by_user.items():
            response = client._request(
                "GET", f"/users/{user}/repos",
                params={"per_page": 100, "sort": "updated", "type": "owner"},
            )
            raw = response.json()
            repos = [{
                "url": item.get("html_url"),
                "name": item.get("name"),
                "description": item.get("description"),
                "language": item.get("language"),
                "stars": item.get("stargazers_count"),
                "topics": item.get("topics") or [],
                "fork": bool(item.get("fork")),
            } for item in raw]
            print(f"\nuser={user} public_repos={len(repos)}")
            for project in projects:
                matched = match_profile_to_repos({"projects": [project]}, repos)
                top = matched[:3]
                print(f"  project={project['name']}: " + "; ".join(
                    f"{c['url'].rsplit('/', 1)[-1]} score={c['score']} project={c['project_id']}"
                    for c in top
                ))
    finally:
        client.close()


def run_live_timing() -> None:
    import threading

    from app.agent.llm import get_llm
    from app.agent.tools.github import default_client
    from app.services.project_analysis import analyze_repo
    from app.services.resume_parser import parse_resume

    txt = BACKEND / "uploads" / "5088eff41f9740da835dd5700a67bdcb.txt"
    text = extract_text(txt)

    t0 = time.perf_counter()
    profile, _ = parse_resume(get_llm(None, purpose="parse"), text)
    parse_s = time.perf_counter() - t0
    urls = ["https://github.com/octocat/Hello-World", "https://github.com/octocat/Spoon-Knife"]
    single: list[float] = []
    for url in urls:
        t0 = time.perf_counter()
        with default_client() as client:
            analyze_repo(get_llm(None, purpose="parse"), client, url, profile.model_dump())
        single.append(time.perf_counter() - t0)

    def analyze_one(url: str) -> None:
        with default_client() as client:
            analyze_repo(get_llm(None, purpose="parse"), client, url, profile.model_dump())

    t0 = time.perf_counter()
    threads = [threading.Thread(target=analyze_one, args=(u,)) for u in urls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    concurrent_s = time.perf_counter() - t0
    print("\n== 4. 真实 LLM/GitHub 耗时 ==")
    print(f"extract_text: <0.1s；LLM 画像解析 {parse_s:.2f}s")
    print(f"单仓库顺序分析 {[round(x, 2) for x in single]}s（合计 {sum(single):.2f}s）")
    print(f"2 仓库并发分析 {concurrent_s:.2f}s")
    print(f"解析 ∥ 并发分析 预估 {max(parse_s, concurrent_s):.2f}s；"
          f"先解析再并发分析 预估 {parse_s + concurrent_s:.2f}s")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-match", action="store_true", help="真实 GitHub API 主页匹配实验")
    parser.add_argument("--live-timing", action="store_true", help="真实 LLM 耗时实验")
    args = parser.parse_args()
    run_extraction_experiment()
    run_address_experiment()
    if args.live_match:
        run_live_matching()
    if args.live_timing:
        run_live_timing()


if __name__ == "__main__":
    main()
