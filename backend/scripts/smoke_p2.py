"""P2 冒烟脚本（真实环境，消耗 token：核验 Agent 最多 12 次外部检索）：
上传 → 解析/分析 → 确认画像 → 初始化 ∥ 核验 → 展示 D3/D4/D5。

用法：后端起来后 `cd backend && uv run python scripts/smoke_p2.py`
复用 smoke_p1 的简历样例与创建流程。
"""

from __future__ import annotations

import sys
import time

import httpx

from smoke_p1 import BASE, RESUME

STAGE_NAMES = {1: "开场", 2: "项目深挖", 3: "原理追问", 4: "挑战提问", 5: "收尾"}


def _create_and_confirm(client: httpx.Client) -> tuple[int, dict[str, str]]:
    username = f"smoke2{int(time.time()) % 100000}"
    res = client.post(f"{BASE}/auth/register", json={"username": username, "password": "password123"})
    res.raise_for_status()
    headers = {"Authorization": f"Bearer {res.json()['token']}"}
    print(f"[1] 注册成功：{username}")

    res = client.post(
        f"{BASE}/interviews",
        files={"resume": ("resume.txt", RESUME.encode("utf-8"), "text/plain")},
        data={"repo_urls": ["https://github.com/octocat/Hello-World"]},
        headers=headers,
    )
    res.raise_for_status()
    interview_id = res.json()["id"]
    print(f"[2] 创建面试：#{interview_id}")

    deadline = time.time() + 300
    while time.time() < deadline:
        detail = client.get(f"{BASE}/interviews/{interview_id}", headers=headers).json()
        if detail["status"] == "awaiting_confirm":
            break
        if detail["parse_status"] == "failed" or detail["analysis_status"] == "failed":
            print(f"[!] 准备任务失败：{detail['warnings']}")
            sys.exit(1)
        time.sleep(3)
    else:
        print("[!] 超时未进入 awaiting_confirm")
        sys.exit(1)

    body = {"profile": detail["profile"], "config": {"style": "严谨", "difficulty": 2, "position": "后端"}}
    res = client.put(f"{BASE}/interviews/{interview_id}/profile", json=body, headers=headers)
    res.raise_for_status()
    print(f"[3] 画像已确认：status={res.json()['status']}（初始化 ∥ 核验已派发）")
    return interview_id, headers


def main() -> int:
    with httpx.Client(timeout=30) as client:
        interview_id, headers = _create_and_confirm(client)

        # 轮询直到 init 结束且 research 结束（done/partial/failed），最长 6 分钟
        deadline = time.time() + 360
        last = ""
        detail: dict = {}
        while time.time() < deadline:
            detail = client.get(f"{BASE}/interviews/{interview_id}", headers=headers).json()
            marker = f"status={detail['status']} init={detail['init_status']} research={detail['research_status']}"
            if marker != last:
                print(f"[4] {marker}")
                last = marker
            init_settled = detail["init_status"] in ("done", "failed")
            research_settled = detail["research_status"] in ("done", "partial", "failed")
            if init_settled and research_settled:
                break
            time.sleep(3)

        if detail["init_status"] != "done":
            print(f"[!] 初始化未成功：{detail['warnings']}")
            return 1

        persona = detail["persona"]
        print(f"\n[5] 人设 D4：{persona['name']}（{persona['style']} / 难度 {persona['difficulty']} / {persona['position']}）")
        print(f"    开场白：{persona['opening']}")

        print(f"\n[6] 提问方向 D5（{len(detail['directions'] or [])} 条）：")
        for d in detail["directions"] or []:
            print(f"    {d['id']} [第{d['stage']}阶段·{STAGE_NAMES[d['stage']]}] {d['topic']}  证据={d['evidence_ids']}")

        items = detail["verification_items"] or []
        print(f"\n[7] 核验条目 D3（{len(items)} 条，research={detail['research_status']}）：")
        for item in items:
            print(f"    {item['id']} [{item['status']}/{item['risk_level']}] {item['claim']}")
            for e in item["evidence"]:
                print(f"        -> {e['url']}")
        if detail["warnings"]:
            print(f"\n[8] warnings：{[w['message'] for w in detail['warnings']]}")

        stages = {d["stage"] for d in detail["directions"] or []}
        ok = detail["status"] == "ready" and {1, 2, 3, 5} <= stages
        risk = [i for i in items if i["status"] in ("contradicted", "suspicious")]
        if risk and 4 not in stages:
            print("[!] 存在风险条目但缺少第 4 阶段方向")
            ok = False
        print("\n冒烟通过：确认画像 → 核验条目 + 两批提问方向 [OK]" if ok else "\n冒烟未通过 [FAIL]")
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())