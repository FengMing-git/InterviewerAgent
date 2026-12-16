# 文档体系原型对比实验

> 由 `backend/scripts/spec_prototype_bench.py` 在临时目录自动构造并实测；输出可重复。

## 原型与场景

| 原型 | 布局 | 机器事实来源 | 防漂移检查 |
| --- | --- | --- | --- |
| P1 按章节手写拆分 | `requirements/ traceability/api/data/errors-config/tests` 全部手写 | 无（靠人同步） | 仅 Markdown 断链/需求 ID 唯一性 |
| P2 单一生成事实文件 | 手写规范层 + `generated/facts.md` 一个生成文件 | `code/facts.json` + 前端类型 + `requirements.yaml` | 重新生成比对 + 前端字段一致 + 链接/测试引用 |
| P3 分域生成事实文件 | 手写规范层 + 4 个分域生成文件 + 生成需求/追溯矩阵 | 同 P2 | 同 P2 |

同一组变更场景（小原型用 6 字段模型、2 个错误码、3 条路由、2 个测试节点做受控实验）：
1. 新增字段：后端模型加 `InterviewSummary.source_len`（同时改前端类型），观察文档同步与漏改检出；
2. 修改错误码：`REGISTRATION_CLOSED` 由 40302 改为 40309；
3. 新增需求并更新验证状态：把 REQ-002 从 partial 改 implemented，并新增 REQ-099；
4. 辅助场景：注入断链、只改后端漏改前端类型、重复生成一致性、从索引入口查找契约。

## 实测结果

| 指标 | P1 手写拆分 | P2 单一生成文件 | P3 分域生成（推荐） |
| --- | --- | --- | --- |
| 新增字段：漏改文档时检查是否失败 | 否（漏检 ❌） | 是（检出 ✅） | 是（检出 ✅） |
| 新增字段：修复后改动文件总数（代码+前端+文档） | 3（文档 1） | 3（文档 1） | 3（文档 1） |
| 新增字段：改动文件明细 | `code/facts.json`, `docs/data.md`, `frontend/types.ts` | `code/facts.json`, `docs/generated/facts.md`, `frontend/types.ts` | `code/facts.json`, `docs/generated/data.md`, `frontend/types.ts` |
| 修改错误码：漏改文档时检查是否失败 | 否（漏检 ❌） | 是（检出 ✅） | 是（检出 ✅） |
| 修改错误码：修复后改动文件总数 | 2（文档 1） | 2（文档 1） | 2（文档 1） |
| 新增需求/改状态：漏改追溯时检查是否失败 | 否（漏检 ❌） | 是（检出 ✅） | 是（检出 ✅） |
| 新增需求/改状态：修复后改动文件总数 | 2（文档 2） | 3（文档 3） | 3（文档 3） |
| 3 个主场景漏改检出率 | 0/3 | 3/3 | 3/3 |
| 主场景文档改动合计（修复后） | 4 | 5 | 5 |
| 手工维护的机器事实副本数（字段/路由/错误码/测试/状态） | 5 类（可相互漂移） | 0（由生成器派生） | 0（由生成器派生） |
| 断链注入是否被检出 | 是 ✅ | 是 ✅ | 是 ✅ |
| 仅后端加字段（前端类型漏改）是否检出 | 否 ❌ | 是 ✅ | 是 ✅ |
| 重复生成可复现（两次生成哈希一致） | N/A（手写） | 是 ✅ | 是 ✅ |
| 查找错误码 40302：入口到目标文件跳数 / 目标文件行数 | 1 跳 / 7 行（`docs/errors-config.md`） | 1 跳 / 32 行（`docs/generated/facts.md`） | 1 跳 / 11 行（`docs/generated/errors-config.md`） |

## 原型检查原始输出摘录

### P1

- 新增字段漏改检查：exit→ `OK`
- 修改错误码漏改检查：exit→ `OK`
- 需求状态漏改检查：exit→ `OK`

### P2

- 新增字段漏改检查：exit→ `FAIL: stale:docs/generated/facts.md`
- 修改错误码漏改检查：exit→ `FAIL: stale:docs/generated/facts.md`
- 需求状态漏改检查：exit→ `FAIL: stale:docs/requirements.md | stale:docs/traceability.md`

### P3

- 新增字段漏改检查：exit→ `FAIL: stale:docs/generated/data.md`
- 修改错误码漏改检查：exit→ `FAIL: stale:docs/generated/errors-config.md`
- 需求状态漏改检查：exit→ `FAIL: stale:docs/requirements.md | stale:docs/traceability.md`

## 结论与推荐

- **推荐 P3（分域生成事实文件 + 手写规范层）**：与 P2 同样做到 3/3 漏改检出与 0 手工机器事实副本，但把 API、数据、错误码/配置、测试清单拆成小文件；从入口查错误码只需打开几十行的小文件（实测见上表），避免 P2 单文件随契约增长后变成新的巨型单一文档。
- 代价：修复文档时 P3 与 P2 的改动文件数接近（字段/错误码场景均 1 个生成文件；新增需求因源 YAML + 2 个派生视图为 3 个文件，P2 同为 3 个），P3 的额外成本只是多两个文件入口；一旦路由/响应模型名变化，P3 会分别更新 `api.md` 与 `data.md`，仍由一条 `spec_gen.py` 命令完成，换来更小阅读面与更少合并冲突。
- P1 不推荐：字段、错误码、测试清单和需求状态均有手工副本，3 个场景全部漏检；只能靠评审发现。
- 生成物提交到版本库（当前 P3 落地方式）并纳入 `spec_check.py`：既能阅读/评审 diff，又能机器验证与代码同步；重复生成哈希一致，可复现。
- 实验不能决定的部分见 [../decisions.md](../decisions.md) 的 OPEN-001/002/003/004/006/007/008/009/010。
