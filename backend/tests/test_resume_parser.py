"""简历解析（services/resume_parser.py）测试：四格式抽取 + 40003 + LLM 画像 + 任务闭环。"""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest
from docx import Document as DocxDocument
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.core.errors import AppError
from app.models.orm import Interview, User
from app.models.schemas import ResumeProfile
from app.services.resume_parser import extract_github_refs, extract_text, parse_resume, run_parse

# --------------------------------------------------------------------------- #
# 文本抽取（无数据库依赖）
# --------------------------------------------------------------------------- #
def test_extract_txt_utf8(tmp_path: Path):
    path = tmp_path / "resume.txt"
    path.write_text("张三 后端开发 熟悉 Python、FastAPI", encoding="utf-8")
    assert "张三" in extract_text(path)


def test_extract_txt_gbk_fallback(tmp_path: Path):
    path = tmp_path / "resume_gbk.txt"
    path.write_bytes("张三 简历".encode("gbk"))
    assert "张三" in extract_text(path)


def test_extract_md(tmp_path: Path):
    path = tmp_path / "resume.md"
    path.write_text("# 李四\n- Go / Redis", encoding="utf-8")
    assert "李四" in extract_text(path)


def test_extract_docx_including_tables(tmp_path: Path):
    doc = DocxDocument()
    doc.add_paragraph("王五 2027 届")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "技能"
    table.rows[0].cells[1].text = "Java、Spring"
    path = tmp_path / "resume.docx"
    doc.save(path)
    text = extract_text(path)
    assert "王五" in text and "Spring" in text


def test_extract_pdf_with_text(tmp_path: Path, monkeypatch):
    def unexpected_ocr(_path):
        pytest.fail("文字版 PDF 不应调用云端 OCR")
    monkeypatch.setattr("app.services.resume_parser.ocr_pdf", unexpected_ocr)
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((72, 72), "Zhao Liu Python developer resume")
        pdf.save(tmp_path / "resume.pdf")
    assert "Zhao Liu" in extract_text(tmp_path / "resume.pdf")


def test_extract_pdf_without_text_layer(tmp_path: Path, monkeypatch):
    # OCR 后仍为空 → 40003；单测不调用真实服务。
    monkeypatch.setattr("app.services.resume_parser.ocr_pdf", lambda path: "")
    with fitz.open() as pdf:
        pdf.new_page()
        pdf.save(tmp_path / "scan.pdf")
    with pytest.raises(AppError) as exc_info:
        extract_text(tmp_path / "scan.pdf")
    assert exc_info.value.code == 40003
    assert "OCR" in exc_info.value.message


def test_extract_unsupported_extension(tmp_path: Path):
    path = tmp_path / "resume.doc"
    path.write_bytes(b"\xd0\xcf\x11\xe0")
    with pytest.raises(AppError) as exc_info:
        extract_text(path)
    assert exc_info.value.code == 40001


def test_extract_empty_plain_file(tmp_path: Path):
    path = tmp_path / "empty.txt"
    path.write_text("   ", encoding="utf-8")
    with pytest.raises(AppError) as exc_info:
        extract_text(path)
    assert exc_info.value.code == 40003


# --------------------------------------------------------------------------- #
# LLM 画像（假模型）
# --------------------------------------------------------------------------- #
_VALID_PROFILE_JSON = """
{
  "basic": {"name": "张三", "school": "某大学", "major": "计算机", "degree": "本科", "grad_date": "2027-06"},
  "skills": ["Python", "FastAPI", "MySQL"],
  "projects": [
    {"id": "P?", "name": "订单系统", "role": "后端负责人", "period": "2026.03-2026.09",
     "tech_stack": ["FastAPI", "Redis"], "description": "高并发订单模块", "repo_url": "https://github.com/u/order"},
    {"name": "博客", "role": null, "period": null, "tech_stack": [" ", "Vue", "Vue"], "description": null, "repo_url": null}
  ],
  "awards": [{"name": "蓝桥杯", "level": "省级", "date": "2025"}],
  "internships": [{"company": "某厂", "position": "后端实习", "period": "2026 夏", "description": " CRUD 开发"}]
}
"""


def test_parse_resume_normalizes_ids_and_dedupes():
    llm = GenericFakeChatModel(messages=iter([AIMessage(content=_VALID_PROFILE_JSON)]))
    profile, result = parse_resume(llm, "简历原文……")
    assert [p.id for p in profile.projects] == ["P1", "P2"]  # id 由代码统一重排
    assert profile.projects[1].tech_stack == ["Vue"]  # 空串与重复项被清理
    assert profile.basic.grad_date == "2027-06"
    assert result.parsed is not None


def test_parse_resume_llm_failure_raises():
    llm = GenericFakeChatModel(messages=iter([AIMessage(content="我不会"), AIMessage(content="still not json")]))
    with pytest.raises(AppError):
        parse_resume(llm, "简历原文……")


# --------------------------------------------------------------------------- #
# 后台任务闭环（数据库）
# --------------------------------------------------------------------------- #
def _make_user_and_interview(db, tmp_path: Path, filename: str) -> int:
    from app.core.security import hash_password

    user = User(username="parser01", password_hash=hash_password("password123"))
    db.add(user)
    db.commit()
    interview = Interview(
        user_id=user.id,
        resume_path=f"uploads/{filename}",
        repo_urls=["https://github.com/octocat/Hello-World"],
    )
    db.add(interview)
    db.commit()
    return interview.id


def test_run_parse_happy_path(db, monkeypatch, tmp_path: Path):
    interview_id = _make_user_and_interview(db, tmp_path, "a.txt")

    # 原件指向 tmp（绕开真实 uploads/ 目录）
    resume_file = tmp_path / "a.txt"
    resume_file.write_text("张三，Python 后端，做过订单系统", encoding="utf-8")
    monkeypatch.setattr("app.services.storage.resolve_resume_path", lambda rel: resume_file)

    llm = GenericFakeChatModel(messages=iter([AIMessage(content=_VALID_PROFILE_JSON)]))
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: llm)

    run_parse(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "done"
    assert interview.profile["basic"]["name"] == "张三"
    assert [p["id"] for p in interview.profile["projects"]] == ["P1", "P2"]


def test_run_parse_failure_sets_failed_and_warning(db, monkeypatch, tmp_path: Path):
    interview_id = _make_user_and_interview(db, tmp_path, "b.txt")
    resume_file = tmp_path / "b.txt"
    resume_file.write_text("内容", encoding="utf-8")
    monkeypatch.setattr("app.services.storage.resolve_resume_path", lambda rel: resume_file)

    llm = GenericFakeChatModel(messages=iter([AIMessage(content="坏输出"), AIMessage(content="还是坏")]))
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: llm)

    run_parse(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "failed"
    assert interview.warnings and interview.warnings[0]["task"] == "parse"
    assert interview.warnings[0]["code"] == 50000


def test_run_parse_pdf_scan_cloud_success(db, monkeypatch, tmp_path: Path):
    interview_id = _make_user_and_interview(db, tmp_path, "cloud.pdf")
    path = tmp_path / "cloud.pdf"
    with fitz.open() as pdf:
        pdf.new_page()
        pdf.save(path)
    monkeypatch.setattr("app.services.storage.resolve_resume_path", lambda rel: path)
    monkeypatch.setattr(
        "app.services.resume_parser.ocr_pdf",
        lambda path: "张三，计算机专业，熟悉 Python FastAPI MySQL，参与订单系统与博客开发",
    )
    llm = GenericFakeChatModel(messages=iter([AIMessage(content=_VALID_PROFILE_JSON)]))
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: llm)
    run_parse(interview_id)
    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "done"
    assert interview.profile["basic"]["name"] == "张三"
    assert len(interview.profile["projects"]) == 2


@pytest.mark.parametrize("code", [50000, 50401])
def test_run_parse_cloud_failure_records_warning(db, monkeypatch, tmp_path: Path, code):
    interview_id = _make_user_and_interview(db, tmp_path, "cloud.pdf")
    path = tmp_path / "cloud.pdf"
    with fitz.open() as pdf:
        pdf.new_page()
        pdf.save(path)
    monkeypatch.setattr("app.services.storage.resolve_resume_path", lambda rel: path)
    def fails(_path):
        raise AppError(code, "PaddleOCR-VL 暂不可用", status=502)
    monkeypatch.setattr("app.services.resume_parser.ocr_pdf", fails)
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: pytest.fail("OCR 失败时不应调用 LLM"))
    run_parse(interview_id)
    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "failed"
    assert interview.warnings[0]["code"] == code
    assert interview.warnings[0]["task"] == "parse"


def test_run_parse_pdf_scan_returns_40003_warning(db, monkeypatch, tmp_path: Path):
    monkeypatch.setattr("app.services.resume_parser.ocr_pdf", lambda path: "")
    interview_id = _make_user_and_interview(db, tmp_path, "scan.pdf")
    scan_file = tmp_path / "scan.pdf"
    with fitz.open() as pdf:
        pdf.new_page()
        pdf.save(scan_file)
    monkeypatch.setattr("app.services.storage.resolve_resume_path", lambda rel: scan_file)
    llm = GenericFakeChatModel(messages=iter([]))
    monkeypatch.setattr("app.services.resume_parser.get_llm", lambda *a, **k: llm)

    run_parse(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.parse_status == "failed"
    assert interview.warnings[0]["code"] == 40003


# --------------------------------------------------------------------------- #
# 超链接目标保真（PDF 链接注解 / DOCX hyperlink）与 GitHub 地址正则抽取
# --------------------------------------------------------------------------- #
def test_extract_pdf_keeps_link_annotation_target(tmp_path: Path):
    path = tmp_path / "annot.pdf"
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((72, 60), "Resume with enough visible text for text layer check.")
        page.insert_text((72, 90), "Project: GitHub link")
        page.insert_link({
            "kind": fitz.LINK_URI,
            "from": fitz.Rect(70, 80, 170, 100),
            "uri": "https://github.com/octocat/Hello-World",
        })
        pdf.save(path)
    text = extract_text(path)
    assert "https://github.com/octocat/Hello-World" in text
    assert extract_github_refs(text)[0] == ["https://github.com/octocat/Hello-World"]


def test_extract_docx_keeps_hyperlink_relationship_target(tmp_path: Path):
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def add_hyperlink(paragraph, url: str, label: str):
        rel_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), rel_id)
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = label
        run.append(text)
        link.append(run)
        paragraph._p.append(link)

    doc = DocxDocument()
    doc.add_paragraph("Resume with enough visible text.")
    para = doc.add_paragraph("仓库：")
    add_hyperlink(para, "https://github.com/octocat/Hello-World", "GitHub 链接")
    path = tmp_path / "annot.docx"
    doc.save(path)
    text = extract_text(path)
    assert "https://github.com/octocat/Hello-World" in text
    assert extract_github_refs(text)[0] == ["https://github.com/octocat/Hello-World"]


@pytest.mark.parametrize(
    ("text", "expected_repos", "expected_profiles"),
    [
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
        # 保留路径 / 其他域名 / 子域名不能误报
        ("https://github.com/features/copilot", [], []),
        ("https://notgithub.com/foo/bar", [], []),
        ("https://gist.github.com/foo/123", [], []),
    ],
)
def test_extract_github_refs_rules(text: str, expected_repos: list[str], expected_profiles: list[str]):
    repos, profiles = extract_github_refs(text)
    assert [u.lower() for u in repos] == [u.lower() for u in expected_repos]
    assert profiles == expected_profiles


def test_extract_github_refs_real_resume_samples():
    root = Path(__file__).resolve().parents[1] / "uploads"
    pdf_text = extract_text(root / "361d8d1834fb4ced83cd6e73101dc34f.pdf")
    repos, profiles = extract_github_refs(pdf_text)
    assert repos == []
    assert profiles == ["https://github.com/LiXin1229"]
    txt_text = extract_text(root / "5088eff41f9740da835dd5700a67bdcb.txt")
    repos, profiles = extract_github_refs(txt_text)
    assert repos == ["https://github.com/octocat/Hello-World"]
    assert profiles == []
