# InterviewerAgent 规范索引入口（原 Plan.md 迁移说明）

> 原单文件《编码方案（Plan）》已重构为 `docs/spec/` 多文档规范体系；**机器契约以代码 + 测试为唯一权威**，每个事实只在权威文档保留一份。
> 本文件只保留新规范索引入口、命令、变更工作流与旧章节迁移表；不再承载事实正文，也不保留旧章节标题占位锚点。

## 1. 新规范入口

完整目录、权威来源表与课程文档分工见 [`docs/spec/README.md`](docs/spec/README.md)。

| 主题 | 权威文档 | 说明 |
| --- | --- | --- |
| 需求与可测验收条件 | [`docs/spec/requirements.md`](docs/spec/requirements.md)（源：[`requirements.yaml`](docs/spec/requirements.yaml)） | 43 条需求：来源、状态、验收条件、测试引用、缺口/豁免（含 P5 停止生成 REQ-043） |
| 数据与 API 契约 | [`generated/api.md`](docs/spec/generated/api.md)、[`generated/data.md`](docs/spec/generated/data.md)、[`generated/errors-config.md`](docs/spec/generated/errors-config.md) | 由 OpenAPI/路由/ORM/Pydantic/config/errors 生成，带源码位置 |
| 行为与状态机不变量 | [`docs/spec/behavior.md`](docs/spec/behavior.md) | 当前代码实际保证的 `INV-001`～`INV-022` 与已知缺口（含 P5 额度/排队/清理/限流/停止生成） |
| 测试覆盖与需求追溯 | [`docs/spec/traceability.md`](docs/spec/traceability.md)、[`generated/tests.md`](docs/spec/generated/tests.md) | 需求→测试映射；测试清单由 `pytest --collect-only` 生成 |
| 决策与正式豁免 | [`docs/spec/decisions.md`](docs/spec/decisions.md) | `DEC-001`～`DEC-017`（DEC-012 为 P4 历史范围，DEC-015 起为 P5 实施）与 `EXEMPT-001`～`EXEMPT-002` |
| 重构前漂移审计 | [`docs/spec/audit/drift-audit.md`](docs/spec/audit/drift-audit.md) | 30 项带文件/行号差异；基线快照 [`Plan.pre-migration.md`](docs/spec/audit/Plan.pre-migration.md) 与 `audit/pre-migration/` |
| 负向验证记录 | [`docs/spec/audit/negative-validation.md`](docs/spec/audit/negative-validation.md) | 故意改坏错误码/Pydantic 字段后 `spec_check.py` 失败的实际输出 |
| 文档体系原型对比 | [`docs/spec/experiments/prototype-comparison.md`](docs/spec/experiments/prototype-comparison.md) | P1/P2/P3 同场景实测与推荐依据 |
| P5 关键方案实验 | [`docs/spec/experiments/p5-experiments.md`](docs/spec/experiments/p5-experiments.md) | 额度/排队并发、停止生成、限流算法、清理调度对照实验与真实观测 |

## 2. 可重复命令（仓库根目录）

```bash
uv run python backend/scripts/spec_gen.py          # 从代码/测试/需求登记册生成派生文档
uv run python backend/scripts/spec_check.py        # 防漂移校验，退出码 0/1
uv run python backend/scripts/spec_audit.py        # 重构前漂移审计（默认读取基线快照）
uv run python backend/scripts/spec_prototype_bench.py  # 复现原型实验
uv run pytest -q -k "not ping"                     # 后端离线回归（当前 216 passed, 1 deselected）
uv run pytest backend/tests/live_p5.py -s          # P5 真实 LLM 在线验证（独立手工执行）
uv run --with playwright python backend/tests/e2e_p5_browser.py  # P5 Chrome 浏览器验收
uv run python backend/scripts/p5_experiments.py    # P5 并发/限流/清理/停止实验
```

## 3. 变更工作流（摘要）

- 改字段/路由/错误码/配置/测试：改代码（字段同步 `frontend/src/types/api.ts`）→ `spec_gen.py` → `spec_check.py`。
- 改需求/验证状态：改 `docs/spec/requirements.yaml` → `spec_gen.py` → `spec_check.py`。
- 改行为不变量：改代码+测试并同步 `docs/spec/behavior.md`；口径/豁免记录到 `docs/spec/decisions.md`。
- 不得手改 `docs/spec/generated/*.md`、`requirements.md`、`traceability.md`；不得在多个手写文档复制同一机器事实。

## 4. 旧章节迁移表

| 旧章节 | 原内容 | 现在去哪里看 |
| --- | --- | --- |
| §1 技术栈 | 依赖与选型 | [详细设计说明书](docs/详细设计说明书.docx) 软件环境 + [规范索引](docs/spec/README.md)；实现差异见 [drift-audit](docs/spec/audit/drift-audit.md) |
| §2 总体架构与模块对应 | 模块 M 编号映射 | [模块划分报告](docs/模块划分报告.md)、[概要设计说明书](docs/概要设计说明书.docx) |
| §3 目录结构 | 后端/前端目录 | 以实际仓库为准；结构说明见 [详细设计说明书](docs/详细设计说明书.docx)；不存在的 `quota.py`/`cleanup.py` 见审计 |
| §4 数据库 | 三张表字段 | [generated/data.md](docs/spec/generated/data.md)（ORM 表）+ [behavior.md](docs/spec/behavior.md) 持久化不变量 |
| §5 数据契约 | D1～D5 / 报告字段 | [generated/data.md](docs/spec/generated/data.md)（Pydantic 模型）+ `behavior.md` 报告不变量 |
| §6 核心流程 | 准备/核验/面试/报告/LLM/启动 | [behavior.md](docs/spec/behavior.md) + [详细设计说明书](docs/详细设计说明书.docx)；差异与缺口见审计/决策 |
| §7 API | 路由、SSE、错误码 | [generated/api.md](docs/spec/generated/api.md) + [generated/errors-config.md](docs/spec/generated/errors-config.md) + [behavior.md](docs/spec/behavior.md) SSE 不变量 |
| §8 前端 | 页面与前端工具 | 实际 `frontend/src/app/`（9 个页面，P5 新增 `/settings`）+ [behavior.md](docs/spec/behavior.md)；历史差异见审计 |
| §9 配置 | .env 与常量 | [generated/errors-config.md](docs/spec/generated/errors-config.md) |
| §10 测试 | 测试文件清单 | [generated/tests.md](docs/spec/generated/tests.md) + [traceability.md](docs/spec/traceability.md) |
| §11 里程碑 | P0～P5 | [requirements.yaml](docs/spec/requirements.yaml) 的 status + [decisions.md](docs/spec/decisions.md)（P5 按 DEC-015 实现，DEC-016 待确认默认口径） |
| §12 暂不实现 | 可选项 / 后续 | [requirements.yaml](docs/spec/requirements.yaml) `REQ-041` + [decisions.md](docs/spec/decisions.md) |
