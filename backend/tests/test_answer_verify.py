from threading import Event
from types import SimpleNamespace

from app.models.schemas import Evidence
from app.services import answer_verify
from app.services.answer_verify import Conclusion, Lookup, Verification


def test_verification_keeps_only_retrieved_evidence(monkeypatch):
    verification = Verification(2, [], [])
    source = Evidence(url="https://example.org/doc", snippet="官方说明")
    monkeypatch.setattr(verification, "_fetch", lambda _: [source])
    draft = Conclusion(status="verified", note="与文档一致", source_indices=[-1, 0, 0, 2])
    item, tokens = verification.run([Lookup(tool="web_search", query="缓存")], "回答", lambda *_:
                                    SimpleNamespace(parsed=draft, input_tokens=4, output_tokens=2))
    assert item.id == "V-002" and item.evidence == [source] and item.status == "verified"
    assert tokens == (4, 2)


def test_verification_timeout_and_no_more_calls(monkeypatch):
    release, called = Event(), Event()
    verification = Verification(4, [], [])
    calls = []

    def fetch(target):
        calls.append(target)
        called.set()
        release.wait(2)
        return []

    monkeypatch.setattr(answer_verify, "ANSWER_VERIFY_TIMEOUT", 0.05)
    monkeypatch.setattr(verification, "_fetch", fetch)
    target = Lookup(tool="web_search", query="Redis")
    try:
        item, tokens = verification.run([target] * 3, "回答", lambda *_: None)
        assert called.is_set()
        assert item.status == "unverifiable" and "超时" in item.note and not item.evidence
        assert tokens == (0, 0)
    finally:
        release.set()
    assert calls == [target]


def test_lookup_scope_privacy_and_budget(monkeypatch):
    verification = Verification(2, ["https://github.com/org/repo"], ["张三"])

    def unexpected():
        raise AssertionError("不应调用上游")

    monkeypatch.setattr(answer_verify, "default_client", unexpected)
    monkeypatch.setattr(answer_verify, "default_search_client", unexpected)
    assert not verification._fetch(Lookup(tool="web_search", query="张三 Redis"))
    assert not verification._fetch(Lookup(tool="github_get_repo", repo_url="https://github.com/other/repo"))
    assert not verification._fetch(Lookup(tool="web_search", query="name@example.org"))
    assert verification.calls == 3
    assert not verification._fetch(Lookup(tool="web_search", query="Redis"))
    assert verification.calls == 3
