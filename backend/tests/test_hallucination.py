import pytest

from app.services.hallucination import check, fallback

EVIDENCE = {"F-001": "src/api.py 定义了 ApiClient 和 fetch_items()。", "F-002": "项目使用缓存。"}
# 标识出现在证据里的不同位置：路径中间、句尾标点前
BOUNDARY = {"F-010": "入口见 src/app/main.py。", "F-011": "Uses AppClient.", "F-012": "包内 __init__.py 导出公共接口。"}


@pytest.mark.parametrize("text,ids", [
    ("请解释设计", []), ("请解释设计", ["F-003"]), ("问" * 301, ["F-001"]),
    ("# 标题", ["F-001"]), ("**重点**", ["F-001"]), ("[参考](https://example.com)", ["F-001"]),
    ("你的籍贯是哪里？", ["F-001"]), ("你是否已婚？", ["F-001"]),
    ("请介绍 ApiClient。", ["F-002"]), ("请介绍 com.example.app。", ["F-001"]),
    ("请说明 src/fake.py 的功能。", ["F-001"]),
])
def test_invalid_questions(text, ids):
    assert check(text, ids, EVIDENCE)


@pytest.mark.parametrize("text,ids", [
    ("请谈谈 FastAPI 的依赖注入原理。", ["F-001"]),
    ("你如何理解 TypeScript 的类型系统？", ["F-001"]),
    ("MySQL 与 PostgreSQL 怎么取舍？", ["F-001"]),
    ("WebSocket 和 gRPC 分别适用什么场景？", ["F-001"]),
    ("请说明 main.py 的职责。", ["F-010"]),
    ("请介绍 AppClient 的用法。", ["F-011"]),
    ("请解释 __init__.py 的作用。", ["F-012"]),
])
def test_generic_terms_and_punctuation_boundaries(text, ids):
    # 通用技术词是公共知识，不算仓库标识；标识两侧的 / . 等标点不阻断证据匹配；
    # __init__.py 里的下划线不是 Markdown。
    assert not check(text, ids, {**EVIDENCE, **BOUNDARY})


def test_grounded_question_and_fallback():
    assert not check("请解释 src/api.py 中 ApiClient 的 fetch_items() 方法。", ["F-001"], EVIDENCE)
    text, ids = fallback(2, "**编造路径 src/fake.py**", EVIDENCE)
    assert not check(text, ids, EVIDENCE)
    assert "fake.py" not in text


def test_stage4_fallback_quotes_the_claim():
    claim = "简历称项目缓存命中率达到 95%"
    text, ids = fallback(4, claim, {"C-001": claim})
    assert claim in text
    assert not check(text, ids, {"C-001": claim})
