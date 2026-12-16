# 决策、豁免与已拍板口径

> 手写规范层。`DEC-*` 记录已决定的事实/口径，`EXEMPT-*` 为正式豁免项；所有偏好与 SRS 冲突已按负责人授权拍板，不再保留待决问题。
> 每条决策尽量链接到代码/测试/实验；需求状态与追溯见 [requirements.md](requirements.md)、[traceability.md](traceability.md)。

## 一、体系与维护决策

### DEC-001 机器契约以代码和测试为唯一权威，文档快照由脚本生成

- 背景：Plan.md 单文件维护导致 API、错误码、配置、测试清单与实现脱节（详见 [audit/drift-audit.md](audit/drift-audit.md)）。
- 决策：OpenAPI/路由、Pydantic/ORM、错误码/配置、pytest 收集清单、需求追溯矩阵由 `backend/scripts/spec_gen.py` 从代码与 `requirements.yaml` 生成到 `docs/spec/generated/` 与 `docs/spec/traceability.md`；`spec_check.py` 比对重新生成结果，漂移即失败。
- 依据：原型实验中生成式方案对“新增字段/改错误码”的漏改检出率为 3/3，手写方案为 0/3（见 [experiments/prototype-comparison.md](experiments/prototype-comparison.md)）。

### DEC-002 目录结构与文档粒度（原 OPEN-001 / OPEN-002）

- 负责人选择：使用当前目录命名 `docs/spec/` 与 `backend/scripts/spec_*.py`；**不合并** API/数据/错误码配置/测试文档。
- 维护约定：生成物提交到版本库并纳入 `spec_check.py`，不把机器事实复制进多个手写文件。

### DEC-003 中文行文风格与课程模板（原 OPEN-006 / OPEN-007）

- 保持当前工程简洁 + 表格化中文规范风格；通过 [README.md](README.md) 的来源归属表与课程文档章节对应，不按课程模板重排规范文档。
- 术语统一：`partial` 译“部分完成/部分实现”；`implemented/partial/not_implemented/deferred/manual/exempt` 为需求状态字段合法值。

### DEC-004 生成物入库与校验强度（原 OPEN-008）

- 生成物入库；`spec_check.py` 对生成文档、前端共享模型字段缺失/多出、`.env.example` 键、链接与测试引用严格失败。
- 前端类型检查中必填性/枚举写法为 `warn`；当前保留 `Persona.difficulty`（后端 `Literal[1,2,3]`、前端 `number`）1 条提示，不在本次修改前端代码，接受为宽松类型提示。

### DEC-005 Plan.md 只留迁移表（负责人选择 9）

- `Plan.md` 仅保留新体系入口、命令、变更工作流与旧章节迁移表；**不再保留旧章节标题占位锚点**。旧 `Plan.md#...` 锚点不再兼容，历史内容见 [audit/Plan.pre-migration.md](audit/Plan.pre-migration.md)。

### DEC-006 课程文档直接修订并保留基线快照（负责人选择 10）

- 已直接修订 `docs/需求规格说明书.docx`、`docs/概要设计说明书.docx`、`docs/详细设计说明书.docx`、`docs/测试计划.docx` 与 [`docs/部署文档.md`](../部署文档.md)，使表述与当前 P4 代码事实及下述裁决一致；不改变课程模板结构与排版风格。
- 重构前文档保存在 [audit/pre-migration/](audit/pre-migration/) 供漂移审计复现；`spec_audit.py` 默认读取该基线。

## 二、实现事实决策

### DEC-007 评估报告总分与引文校验由代码确定性完成

- 事实：`services/report.py` 使用 `Decimal` 权重与 `ROUND_HALF_UP` 计算总分；模型只提交五维整数分与引文 ID，不提交总分与引文原文；`ReportDraft` 拒绝缺维/重复维/非整数分；`insufficient_reason` 与无有效作答时 `total_score=null`、`report_status=partial`。
- 对应不变量：[behavior.md](behavior.md) `INV-010`、`INV-011`。

### DEC-008 报告触发恰好一次、断连后定稿与重试状态转换

- 事实：`finish` 仅在 `report_status=pending` 时派发；`run_report` 行锁领取 `pending→running`；成功有分置 `done`、无分置 `partial`、异常置 `failed`；`retry/report` 仅接受 `finished + failed`，受理置 `pending`；SSE 后台线程断连后继续定稿并在 finished 时派发报告。
- 对应不变量：[behavior.md](behavior.md) `INV-003`、`INV-012`。

### DEC-009 结构化输出采用 `structured_generate` 而非 `with_structured_output`

- 事实：`agent/llm.py` 手写 JSON 约束 + Pydantic 校验 + 带错误重试一次（`max_attempts=2`），满足“校验失败带错误重生成一次”；`with_structured_output` 无此重试语义。概要设计/Plan 旧表述已修订。

### DEC-010 实现范围与未实现项登记

- 所有未实现/仅预留功能在 `requirements.yaml` 如实登记；不把字段/常量写成已实现流程。
- 当前代码行为不变，未新增产品功能；已存在的 P4 报告/回放/报告重试与断连续答均在规范中补全。

## 三、需求口径裁决（原 OPEN-003 及其它冲突）

### DEC-011 SRS 冲突裁决（已写回 SRS/概要/详细/测试计划）

| 议题 | 裁决 | 依据/影响 |
| --- | --- | --- |
| PDF 扫描件 | **按详细设计采用云端 OCR**：文字层去空白 <20 字符时调用 PaddleOCR-VL，最多前 10 页，不回退本地 OCR；OCR 后仍无有效文字返回 40003 | 负责人选择 3；已更新 SRS 3.3 I2、故障表；隐私告知补齐列为 P5 待办 |
| 初始化失败 | **不兜底**：整项超时/失败置 `init_status=failed` + warning，由用户重试；不自动生成默认人设/通用方向 | 负责人选择 3；已更新 SRS 3.2.2 与概要/详细设计 |
| 面试轮次 | **每场上限 30 轮**；用户可跳过当前阶段或提前结束，允许少于 15 轮；不再要求“至少 15 轮” | 不改产品行为；已更新 SRS 3.2.1/3.3 I5 与设计文档 |
| 跳过粒度 | **跳过当前阶段**（整阶段方向置 done），不是单方向 | 同代码 `skip` 行为；已更新 SRS 4.4 与设计文档 |
| 核验/方向数量 | 核验条目**最多 20 条（目标 10～20 条，不强制下限）**；提问方向**按证据/风险动态生成（6～13 条，目标 8～13 条）**，不伪造证据补足数量 | 同代码限制；已更新 SRS 表3-1-4/3-1-5/D3/D5 与设计文档 |
| 证据引用率 100% | 口径限定为**有可用证据的业务问题引用率 100%**；无可用证据或开场/收尾模板降级为明确标记的通用/备选问题，允许 `evidence_ids=[]` 且不计入有证据问题分母 | 已更新 SRS 3.2.1 与详细设计 §9 |
| 材料不足 | **不计算总分**：无作答不调用模型；`insufficient_reason` 或无有效作答引文时 `total_score=null`、`report_status=partial`，保留记录、可查看导出，不伪造分值 | 已更新 SRS O3 与详细设计 §10 |
| 上传字段名 | 统一为 **`resume`**（当前前端与接口事实）；概要设计表3-7/表4-2 与详细设计同步修订 | 已更新设计文档 |
| 岗位区分 | `position` 仅保存并进入提示词，不调整评分权重/考察侧重，归入暂不实现/后续迭代 | SRS 可选功能 |
| 实现来源 | 以当前代码与测试行为为准；课程文档只做一致性修订，不改变产品行为 | 初始约束 |

### DEC-012 P5 后续迭代范围（原 OPEN-005）

- 负责人授权决定：以下**延期至后续迭代 P5，不纳入本期验收**，不修改当前产品代码：
  1. 每日免费面试额度 4 场（`REQ-004`）；
  2. 活动会话上限 10 与排队（`REQ-030`）；
  3. 简历原件 30 天自动清理（`REQ-029`）；
  4. 自定义模型配置写入接口 `PUT/DELETE /users/me/llm-config` 与设置页（计入 `REQ-003 partial`）；
  5. 应用层请求限流（计入 `REQ-031 partial`，上游 42901 映射已实现）；
  6. 停止生成控制（从 SRS 用户控制中移除并延期 P5，`REQ-023` 按跳过/结束验收）。
- 文档处理：SRS、概要设计、详细设计、测试计划已把这些项标为 P5 后续/不纳入本期；`requirements.yaml` 对应条目状态改为 `deferred` 或带说明的 `partial`。
- 已知遗留：新建页隐私告知仍写“保留 30 天后自动删除”，与当前不自动清理的实现不一致，记录在 `REQ-035` 缺口，作为 P5 前必须修复的合规事项；本期不改前端源码。

### DEC-013 正式豁免 EXEMPT-001：P90 时间指标

- **豁免内容**：SRS 表3-2-2 的全部 P90 时间目标（首字 3 s/15 s、解析 30 s、项目分析 60 s、核验 90 s、初始化 20 s、报告 120 s、导出 PDF 10 s、登录/跳转 2 s、恢复 3 s、消息入库 500 ms 等）正式作为优化目标与实测记录项，不纳入本期自动化硬验收。
- **不豁免**：硬超时与重试仍为硬性实现约束并测试覆盖（LLM 120 s/重试 2 次、核验 120 s、回答核实 10 s、OCR 180 s、HTTP 10 s、僵尸任务 5 分钟、MAX_TURNS=30 等）。
- **原因**：当前 token 事件是对已定稿文本切片而非模型实时流式，首字指标天然不满足；且未在 ECS 2 vCPU/2 GiB、10 并发下完成每项 ≥20 次实测。对应 `REQ-039` 状态 `exempt`。

### DEC-014 正式豁免 EXEMPT-002：准确率/一致率硬验收

- **豁免内容**：SRS 3.2.1 的“简历字段抽取准确率 ≥90%（≥10 份人工标注简历）”与“核验状态与人工判断一致率 ≥80%（四状态样本）”不纳入本期自动化/硬验收，列为后续 T4 人工评估目标；不得在验收中宣称已达成。
- **原因**：缺少标注样本库与人工判断记录，实验无法验证；对应 `REQ-038` 状态 `exempt`（其证据引用口径另按 DEC-011 限定）。

## 四、原 OPEN 项裁决对照（便于审计追溯）

| 原编号 | 决定 |
| --- | --- |
| OPEN-001 目录命名 | 保持当前 `docs/spec/` 与 `backend/scripts/spec_*.py`（DEC-002） |
| OPEN-002 文档合并/粒度 | 不合并，保持分域（DEC-002） |
| OPEN-003 SRS 冲突 | 按 DEC-011 逐项裁决并写回 docx |
| OPEN-004 指标豁免 | 正式豁免 EXEMPT-001/002（DEC-013/014） |
| OPEN-005 缺口组合 | P5 后续迭代，不改产品行为（DEC-012） |
| OPEN-006 课程模板 | 保持工程规范 + 来源映射（DEC-003） |
| OPEN-007 中文风格 | 保持当前简洁表格风格（DEC-003） |
| OPEN-008 生成物与校验 | 生成物入库、严格校验；1 条前端类型 warn 保留（DEC-004） |
| OPEN-009 Plan 旧锚点 | 只留迁移表，不保留旧标题占位（DEC-005） |
| OPEN-010 课程 docx | 直接修订四份课程 docx 与部署文档（DEC-006） |
