# InterviewerAgent 规范体系索引

> Spec-driven 的多文档规范入口：**需求与验收、数据/API 契约、行为与状态机不变量、测试追溯、决策与豁免**各有一个权威归属；其余位置只链接或引用，不复制事实。
> 课程文档（SRS / 概要设计 / 详细设计 / 测试计划 / 部署文档）继续作为课程交付物保留，本规范只补充**实现事实与可校验性**，来源分工见下表。

## 1. 文档地图（权威来源一览）

| 文档 | 类型 | 权威内容 | 维护方式 |
| --- | --- | --- | --- |
| [requirements.yaml](requirements.yaml) | 手写源 | 需求 ID、来源、优先级、状态、可测试验收条件、验证入口、缺口 | 人工编辑；生成器渲染为 [requirements.md](requirements.md) |
| [requirements.md](requirements.md) | 生成视图 | 需求清单与验收条件（由 YAML 渲染，标注来源） | 不手改，运行 `spec_gen.py` |
| [behavior.md](behavior.md) | 手写规范 | 当前代码实际保证的行为与状态机不变量 `INV-xxx`、已知缺口 | 人工维护；引用代码/测试必须存在 |
| [decisions.md](decisions.md) | 手写规范 | 已记录决策 `DEC-xxx`、正式豁免 `EXEMPT-xxx`、SRS 冲突与 P5 后续迭代范围（原 `OPEN-*` 已全部拍板） | 人工维护；口径变更需同步 `requirements.yaml` 与课程 docx |
| [generated/api.md](generated/api.md) | 生成快照 | FastAPI/OpenAPI 路由、认证依赖、请求/响应模型名、状态码、源码位置 | 不手改，运行 `spec_gen.py` |
| [generated/data.md](generated/data.md) | 生成快照 | 全部 Pydantic 模型字段/类型/必填/默认/约束 + ORM 三表列/索引/外键 | 不手改，运行 `spec_gen.py` |
| [generated/errors-config.md](generated/errors-config.md) | 生成快照 | 错误码常量、config.py 调参常量、Settings 环境变量及 `.env.example` 键 | 不手改，运行 `spec_gen.py` |
| [generated/tests.md](generated/tests.md) | 生成快照 | `pytest --collect-only` 的实际测试节点清单（含手工在线文件说明） | 不手改，运行 `spec_gen.py` |
| [traceability.md](traceability.md) | 生成视图 | 需求 → 测试节点/人工验证/缺口对照矩阵 | 不手改，运行 `spec_gen.py` |
| [audit/drift-audit.md](audit/drift-audit.md) | 审计结果 | 重构前 Plan/课程文档与代码的带文件/行号差异清单（30 项） | 由 `spec_audit.py` 对 `Plan.pre-migration.md` 基线生成 |
| [audit/negative-validation.md](audit/negative-validation.md) | 验证记录 | 故意改坏错误码/Pydantic 字段后 `spec_check.py` 失败的实际输出与恢复复验 | 人工执行并记录 |
| [experiments/prototype-comparison.md](experiments/prototype-comparison.md) | 实验记录 | P1/P2/P3 三种文档体系原型的同场景实测对比 | 由 `spec_prototype_bench.py` 生成 |
| [experiments/repo-source-experiments.md](experiments/repo-source-experiments.md) | 实验记录 | 简历仓库来源：抽取保真/正则/并发耗时/竞态/主页匹配误配实验（REQ-044、DEC-018） | 由 `repo_source_experiments.py` 复现 |
| [Plan.md](../../Plan.md) | 索引入口 | 旧章节迁移表 + 新体系入口（不再承载事实正文与旧标题锚点） | 人工维护 |
| `audit/pre-migration/` | 审计基线 | 重构前 SRS/概要设计/详细设计/测试计划/部署文档快照 | 只读，供 `spec_audit.py` 复现 |

## 2. 与课程文档的共存规则

**事实/要求只有一个权威来源，其他文档链接而不复制：**

| 内容 | 权威来源 | 本规范的处理 |
| --- | --- | --- |
| 功能/性能/接口/数据原始要求 | [需求规格说明书](../需求规格说明书.docx) | `requirements.yaml` 逐条抽取并回链章节；验收条件改写为可测试表述 |
| 需求探索、用户角色、可选功能优先级 | [需求分析.md](../需求分析.md) | 仅作来源；不重复业务流程/风险叙述 |
| 模块编号 M1～M14、职责/功能矩阵 | [模块划分报告.md](../模块划分报告.md) | 索引引用；不重复矩阵 |
| 架构、模块调用、接口设计、数据逻辑/物理结构 | [概要设计说明书](../概要设计说明书.docx) | 链接引用；机器契约以代码生成物为准；过期表述列入审计/OPEN |
| 算法、流程、字段级设计、异常表、测试要点 | [详细设计说明书](../详细设计说明书.docx) | 行为不变量引用其已记录的待确认项；不复制各章叙述 |
| 测试策略 T1～T5、进度、通过准则、评价尺度 | [测试计划.docx](../测试计划.docx) | 追溯矩阵链接测试文件；具体用例清单由 pytest 生成 |
| 部署拓扑、systemd/Caddy HTTPS、闭测账号、备份回滚 | [部署文档.md](../部署文档.md) | 链接引用；不重复命令；清理/告知冲突登记 OPEN |
| 机器契约与实现事实 | **代码 + 测试** | 由 `spec_gen.py` 生成快照；`spec_check.py` 防漂移 |
| 需求验收/行为不变量/决策偏好 | `requirements.yaml`、`behavior.md`、`decisions.md` | 手写维护，经 `spec_check.py` 引用与链接校验 |

## 3. 可重复命令

在仓库根目录执行（Windows Git Bash / PowerShell 均可）：

```bash
# 1) 从代码/测试/需求登记册重新生成派生文档
uv run python backend/scripts/spec_gen.py

# 2) 防漂移校验（OpenAPI/路由、schema、错误码、配置、测试清单、前端类型、链接、需求引用）
uv run python backend/scripts/spec_check.py
# 退出码 0 = 全部一致；1 = 有漂移/断链/引用失效

# 3) 重构前漂移审计（读取 audit/Plan.pre-migration.md 基线，输出 audit/drift-audit.md）
uv run python backend/scripts/spec_audit.py

# 4) 复现文档体系原型对比实验（输出 experiments/prototype-comparison.md）
uv run python backend/scripts/spec_prototype_bench.py

# 5) 后端默认离线回归（排除真实 LLM ping；当前实测 190 passed, 1 deselected）
uv run pytest -q -k "not ping"
```

> `spec_gen.py` / `spec_check.py` 会自动把仓库 `backend/` 加入导入路径，并在缺少真实 `.env` 时用占位值完成静态契约提取；不会调用 LLM 或外部服务。

## 4. 常见变更该改哪里

| 变更 | 必须修改的权威源 | 生成/验证 |
| --- | --- | --- |
| 新增/修改字段或 ORM 列 | `backend/app/models/schemas.py` / `orm.py`；同步 `frontend/src/types/api.ts` | `spec_gen.py` 更新 `generated/data.md`；若影响 OpenAPI 组件/路由则更新 `generated/api.md`；`spec_check.py` 校验前端字段一致性 |
| 新增/修改路由、状态码、响应模型 | `backend/app/api/*.py`（FastAPI 装饰器/模型） | `spec_gen.py` 更新 `generated/api.md`；`spec_check.py` 比对 `app.openapi()` + 路由表 |
| 修改错误码/新增错误码 | `backend/app/core/errors.py` | `spec_gen.py` 更新 `generated/errors-config.md`；`spec_check.py` 比对 |
| 修改配置常量 / `.env` 配置 | `backend/app/config.py`、`backend/.env.example` | `spec_gen.py` 更新 `generated/errors-config.md`；`spec_check.py` 还校验 `.env.example` 键与 Settings 一致 |
| 新增/删除测试或手工在线测试 | `backend/tests/` | `spec_gen.py` 更新 `generated/tests.md`；`requirements.yaml` 引用节点必须存在 |
| 新增需求 / 更新验证状态 / 验收条件 | `docs/spec/requirements.yaml` | `spec_gen.py` 更新 `requirements.md` 与 `traceability.md`；`spec_check.py` 校验 ID/状态/测试引用 |
| 改变行为/状态机不变量 | 代码 + 测试，并同步 `docs/spec/behavior.md` | `spec_check.py` 校验 Markdown 链接与引用的测试节点存在 |
| 新增偏好/口径/豁免 | 在 `docs/spec/decisions.md` 追加 `DEC-*`/`EXEMPT-*` | 同步 `requirements.yaml` 状态/说明与课程 docx |

**负面约束**：不得只在 `generated/*.md` 或 `requirements.md`/`traceability.md` 手改内容；不得让同一事实在多个手写文档各存一份。若发现生成物需要特殊展示，改生成器而不是改生成物。

## 5. 状态语义（requirements.yaml）

- `implemented`：代码已实现且有自动化或明确人工验证入口；
- `partial`：部分实现，或实现存在但指标/接口/口径未验证；
- `not_implemented`：需求已登记、当前代码无实现（不得在文档中写成已完成）；
- `manual`：由部署/人工验收覆盖（如 HTTPS/系统部署）；
- `deferred`：明确延期/暂不实现（含 P5 后续迭代项）；
- `exempt`：主体已实现，但指定指标按 `EXEMPT-*` 正式豁免硬验收。

当前基线（2026-12-23，见 `requirements.yaml`）：44 条需求（新增 REQ-044 简历仓库来源与准备阶段并发，见 DEC-018）；P5 六项功能已按 DEC-015 实现（`REQ-003`/`REQ-004`/`REQ-029`/`REQ-030`/`REQ-031`/`REQ-043`），`REQ-033`/`REQ-034`/`REQ-035` 补齐；`REQ-038`/`REQ-039` 仍为 `exempt`（EXEMPT-002/001），`REQ-041` 保留暂不实现项（TTS/ASR 等），`REQ-040` 为人工部署验证。P5 默认产品口径与实验结论见 `decisions.md` DEC-016/017 与 [experiments/p5-experiments.md](experiments/p5-experiments.md)。
