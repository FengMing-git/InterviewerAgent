# 漂移审计结果（Plan / 课程文档 vs 真实代码）

> 由 `backend/scripts/spec_audit.py` 生成。代码事实来自 `app.openapi()`、路由依赖、Pydantic/ORM 反射、config/errors AST、pytest 收集、前端类型与源码检索；行号基于审计时工作区。
> 表中 `Plan.md:<行号>` 指重构前快照 `docs/spec/audit/Plan.pre-migration.md` 的行号；`docs/*.docx` 位置基于 `docs/spec/audit/pre-migration/` 快照；加 `--live` 可审计当前 Plan.md（迁移后预期不再出现旧的超前表述）。

## 审计命令与基线

```bash
uv run python backend/scripts/spec_audit.py
uv run pytest --collect-only -q   # 191 items collected
uv run pytest -q -k 'not ping'    # 190 passed, 1 deselected, exit 0
```

- 自动收集测试：191 项 / 17 个测试文件；另有手工在线文件 ['backend/tests/live_report.py']。
- 业务路由：19 条；Pydantic 模型：37 个；ORM 表：3 张；错误码：16 个；config 常量：41 个；Settings：11 个。

## 差异清单（带文件/行号）

| # | 类别 | 结论 | 差异点 | Plan/文档位置 | 代码/测试事实位置 | 说明 |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | API/路由 | 漂移 | Plan 记载的路由 /users/me/llm-config 在代码中不存在 | Plan.md:299 | backend/app/api/users.py（无 llm-config 路由） | Plan 表格行：\| PUT / DELETE \| `/users/me/llm-config` \| 自定义模型配置；GET `/users/me` 只返回 `has_custom_llm` 和脱敏后的 key \| |
| 2 | 错误码 | 遗漏 | 代码已定义但 Plan 未登记的错误码 | Plan.md §7 错误表 | backend/app/core/errors.py:28 等 | 缺失：40000（PARAM_INVALID）, 40902（USERNAME_TAKEN） |
| 3 | 错误码 | 细节漂移 | 错误响应格式：Plan 写 {code, message, detail}，实现中 detail 为空时省略 | docs/spec/audit/Plan.pre-migration.md:315 | backend/app/core/errors.py:63；tests/test_health.py::test_unknown_api_route_404_format | `_error_body` 仅在 detail 非 None 时加入 detail；其余字段一致。 |
| 4 | 配置 | 覆盖不足 | Plan §9 未覆盖当前 config.py 全部常量/环境变量 | Plan.md:353 §9 | backend/app/config.py:36 | 未列出常量 26 个：UPLOAD_MAX_BYTES, LLM_TIMEOUT, LLM_MAX_RETRIES, HTTP_TIMEOUT, RESEARCH_TIMEOUT, RESEARCH_MAX_TOOL_CALLS, SQL_ECHO, ANSWER_VERIFY_TIMEOUT, VERIFICATION_ITEMS_MAX, VERIFICATION_ITEMS_TARGET, SEARCH_MAX_RESULTS, WEB_FETCH_MAX_BYTES…；未列出 Settings 环境变量：LLM_API_KEY, LLM_MODEL, LLM_BASE_URL, TAVILY_API_KEY, REGISTRATION_ENABLED, GITHUB_TOKEN, HTTP_PROXY, DATABASE_URL。权威清单见 generated/errors-config.md。 |
| 5 | 目录/文件 | 漂移 | Plan §3 目录结构引用了不存在的文件 | Plan.md:86 | backend/app/services/（无 quota.py / cleanup.py） | Plan.md:86 引用 `quota.py` 不存在; Plan.md:87 引用 `cleanup.py` 不存在 |
| 6 | 测试清单 | 漂移 | Plan §10 与实际 pytest 收集清单不一致（实际 191 项 / 17 个文件） | Plan.md:376 §10 | docs/spec/generated/tests.md（由 pytest --collect-only 生成） | Plan 未列出的实际测试文件：test_answer_verify.py, test_auth.py, test_health.py, test_interviewer_init.py, test_interviews_api.py, test_llm_structured.py, test_project_analysis.py；Plan 列出但仓库不存在的文件：test_quota.py；默认收集之外的手工/在线文件：live_report.py。 |
| 7 | 前端 | 漂移 | Plan §8 列出但前端未实现的页面 | Plan.md:344 | frontend/src/app/（实际目录仅 8 个页面，无 settings） | 缺失页面：/settings；对应后端 /users/me/llm-config 也不存在。 |
| 8 | 状态机 | 文档超前 | Plan §4 把 queued/aborted 列为会话状态，但后端没有写入路径 | docs/spec/audit/Plan.pre-migration.md:129 | backend/app/models/orm.py:105；backend/app/services/interviewer_init.py:325 | 全仓库 `status = "queued"` / `status = "aborted"` 无赋值；`queued` 仅前端按钮兼容，`aborted` 仅被若干条件检查，永不产生。 |
| 9 | 状态机 | 语义漂移 | 准备完成条件：Plan 写“两项都结束→awaiting_confirm”，实现要求 parse=done 且 analysis∈{done,partial} | docs/spec/audit/Plan.pre-migration.md:203 | backend/app/services/tasks.py:9；backend/app/services/tasks.py:112 | parse 失败或 analysis 全部失败时停在 preparing；analysis=partial 可推进。 |
| 10 | 状态机 | 边界漂移 | Plan §6.3 写“总轮数达到 30 时强制进入第 5 阶段”，实现提前一轮收尾 | docs/spec/audit/Plan.pre-migration.md:236 | backend/app/services/state_machine.py:47 | `force_closing = stage < 5 and turns >= MAX_TURNS - 1`：已有 29 条面试官提问时下一问即进入第 5 阶段，确保总提问不超过 30。 |
| 11 | 状态机 | 语义漂移 | Plan §6.3 写“当前阶段的方向全部 done 就进入下一阶段”，实现按 pending 方向逐条推进 | docs/spec/audit/Plan.pre-migration.md:233 | backend/app/services/state_machine.py:67 | advance 选择当前/下一阶段 priority 最小的 pending 方向并置 active；skip 才把整阶段置 done。 |
| 12 | SSE/面试 | 细节漂移 | Plan §6.4 step10 写 done{message_id}，实现为 done{message_id, interview_status}；§7 已写对，Plan 内部不一致 | docs/spec/audit/Plan.pre-migration.md:259 | backend/app/api/stream.py:33 | `_message_events` 输出 `{message_id, interview_status}`；前端 `sse.ts` 类型定义同款。 |
| 13 | SSE/面试 | 遗漏 | Plan 未描述 SSE 断连后后台继续定稿/报告派发；实现使用独立线程并在 finished 时调用 run_report | docs/spec/audit/Plan.pre-migration.md:239 | backend/app/api/stream.py:69；backend/app/api/stream.py:64；backend/app/api/stream.py:65 | Plan 只写最后 finally generating=0，未写浏览器断开不取消线程与自动派发报告；详见 behavior.md INV-003/INV-012。 |
| 14 | API/流程 | 文档超前 | Plan §6.4 写 start 检查免费额度与 10 活动会话排队，实现完全没有这两项检查 | docs/spec/audit/Plan.pre-migration.md:86 | backend/app/config.py:47（仅常量）；backend/app/config.py:48（仅常量） | 无 services/quota.py；全仓库无 quota_used 写入、无 queued 赋值；详细设计表2-8 与部署文档也确认属于 P5。 |
| 15 | 数据契约 | 遗漏 | Plan §5 报告字段不完整（缺 citations/notice/answer_count 等；未提 insufficient_reason/partial） | docs/spec/audit/Plan.pre-migration.md:185 | backend/app/models/schemas.py:458；backend/app/models/schemas.py:423 | Plan §5 未列出字段：interview_id, config, started_at, ended_at, duration_s, answer_count, citations, notice；实际 InterviewReport 固定 notice、citations[]、total_score 可空；ReportDraft 有 insufficient_reason 且材料不足不能给分。 |
| 16 | 数据契约 | 校验缺口 | Plan §5 写 D5 evidence_ids[≥1]，Pydantic 未强制非空；无发现时固定方向可为空列表 | docs/spec/audit/Plan.pre-migration.md:138 | backend/app/models/schemas.py:257；backend/app/services/interviewer_init.py:175 | QuestionDirection.evidence_ids 默认空列表；init 第 1/5 阶段在 findings 为空时 evidence_ids=[]，无模型级 min_length 约束。 |
| 17 | 报告 | 遗漏 | Plan §6.5 只写“LLM 生成报告+校验引文+计算总分”，未写材料不足/partial、无作答不调模型、缺作答引文移除维度语义 | docs/spec/audit/Plan.pre-migration.md:267 | backend/app/services/report.py:146；backend/app/services/report.py:153；backend/app/services/report.py:190 | 无作答：不调用 LLM、total_score=null、report_status=partial；insufficient_reason 时不给分；维度/问题点必须引用候选人作答，否则移除并 warning，不足五维不算总分。见 behavior.md INV-011。 |
| 18 | 报告 | 遗漏 | Plan 未写报告自动触发/恰好一次领取/断连续派/retry 状态转换 | docs/spec/audit/Plan.pre-migration.md:267 | backend/app/api/stream.py:118；backend/app/services/report.py:162；backend/app/api/interviews.py:179；backend/app/services/report.py:192 | finish 仅 pending 派发；run_report FOR UPDATE 领取 pending→running，状态非 pending 直接返回；retry/report 仅 finished+failed，受理置 pending 返回 202；report_status done/partial 可读，failed 不可读。见 behavior.md INV-012。 |
| 19 | 配置/实现 | 技术选型漂移 | Plan §1 写结构化输出用 with_structured_output；实现明确不用它而用 structured_generate（JSON 约束+Pydantic+带错重试一次） | docs/spec/audit/Plan.pre-migration.md:15 | backend/app/agent/llm.py:12；backend/app/agent/llm.py:109 | `structured_generate` 调 `llm.invoke`，解析 JSON 宽容去围栏，校验失败将错误回传再试一次，总尝试 2 次。 |
| 20 | 配置/实现 | 漂移 | Plan §3 列出 services/quota.py 与 services/cleanup.py，但仓库不存在且无调用 | docs/spec/audit/Plan.pre-migration.md:86 | backend/app/services/（实际无 quota.py / cleanup.py） | `services/quota.py`、`services/cleanup.py` 仅存在于 Plan §3 与概要设计模块表；实现无对应文件。 |
| 21 | 配置/实现 | 文档超前/告知不一致 | Plan §6.7 写启动时删除超过 30 天简历原件并清空 resume_path；实现只复位僵尸任务，无清理 | docs/spec/audit/Plan.pre-migration.md:287 | backend/app/main.py:27；frontend/src/app/new/page.tsx:157 | main.py lifespan 只调用 create_all + reset_zombie_tasks；部署文档 §7 与详细设计表14-7 也明确‘当前版本尚未实现 30 天简历清理’；但 /new 页隐私告知仍写‘保留 30 天后自动删除’。 |
| 22 | 配置/实现 | 细节遗漏 | Plan §6.6 温度只写 parse/verify=0、question=0.7、report=0.2；实现另有 init=0.5 与 analyze（按0.0）及未知用途告警 | docs/spec/audit/Plan.pre-migration.md:280 | backend/app/agent/llm.py:40；backend/app/agent/llm.py:48 | 权威映射见 behavior.md INV-016 与 generated/errors-config.md（PURPOSE_TEMPERATURES 属代码内部字典，未列入 config.py 表）。 |
| 23 | 课程文档：测试计划 | 文档滞后 | 测试计划与当前代码不一致：P4（评估报告）与 P5（收尾）在执行期间补齐 | docs/测试计划.docx 段[94] | docs/spec/generated/tests.md；frontend/src/app/ | 测试计划仍写 P4/P5 待执行；实际 P4 报告代码与 test_report.py 已存在且默认测试通过 |
| 24 | 课程文档：测试计划 | 文档滞后 | 测试计划与当前代码不一致：test_quota.py（待补） | docs/测试计划.docx 表[2] 行[6] | docs/spec/generated/tests.md；frontend/src/app/ | 列出不存在的 test_quota.py（待补）；实际 17 个自动收集测试文件 191 项 |
| 25 | 课程文档：测试计划 | 文档滞后 | 测试计划与当前代码不一致：9 个页面 | docs/测试计划.docx 段[179] | docs/spec/generated/tests.md；frontend/src/app/ | 写 9 个页面（含设置）；实际 frontend/src/app 仅 8 个页面，无 /settings |
| 26 | 课程文档：概要设计 | 文档滞后 | 概要设计与实现不一致：with_structured_output | docs/概要设计说明书.docx 段[214] | backend/app/agent/llm.py:109 | 概要设计写 with_structured_output；实现为 structured_generate 带错重试，原因见 llm.py 文档串与 DEC-005（原文：大模型适配模块（M13，agent/llm.py）统一封装 OpenAI 兼容协议调用：get_llm(user, purpose, streaming) 优先使用用户自定义配置（key 现场解密），否则用项目密钥；统一设置超时与重试（LL） |
| 27 | 课程文档：概要设计 | 文档滞后 | 概要设计与实现不一致：删除超过 30 天 | docs/概要设计说明书.docx 段[277] | backend/app/main.py:27 | 概要设计写 lifespan 删除 30 天原件；实现无清理，部署文档与详细设计已注明未实现（原文：main.py 的 lifespan 在启动时执行三件事：① create_all 建表；② 僵尸任务重置——处于 running 且 updated_at 超过 5 分钟（ZOMBIE_TASK_MINUTES）的后台任务置 failed） |
| 28 | 课程文档：详细设计 | 已记录 | 详细设计已自行记录多项实现差异/待确认项（正向：不需重复改写，规范链接引用） | docs/详细设计说明书.docx 表[102] 行[5]（到期删除未实现）；docs/详细设计说明书.docx 表[9] 行[4]（跳过整阶段而非单方向）；docs/详细设计说明书.docx 表[9] 行[4]（当前不保证至少 15 轮） | docs/spec/decisions.md OPEN-* / behavior.md §6 | 详细设计 §2.7 表2-9/表2-15/表14-7 已明确清理未实现、跳过粒度、15 轮下限、OCR 扩展等差异；本规范将其升级为可追溯 OPEN 项。 |
| 29 | 文档一致性 | 合规文案冲突 | 部署文档写明未实现 30 天清理，但前端隐私告知仍承诺自动删除 | docs/spec/audit/pre-migration/部署文档.md:172 | frontend/src/app/new/page.tsx:157 | 需按 decisions.md OPEN-005 选择补实现或修改告知。 |
| 30 | 里程碑状态 | 内部不一致 | Plan §11 把 P5 列为待完成清单，但 §3/§6/§9/§10 已按 P5 完成口吻描述 quota/cleanup/自定义配置；README 与详细设计表明当前进度在 P4 | docs/spec/audit/Plan.pre-migration.md:396 | README.md:7；backend/app/main.py:3 | Plan 把里程碑与实施状态混写；本规范以 requirements.yaml 的 status 字段为唯一状态源（当前 4 个 not_implemented、12 个 partial）。 |

## 已有文档内容归属（避免重复）

| 文档 | 已有归属（链接而不是复制） | 本规范中的处理 |
| --- | --- | --- |
| `docs/需求规格说明书.docx` | 外部要求、功能/性能/接口/数据原始条款 | `requirements.yaml` 逐条编号并回链章节；验收条件改写为可测试表述 |
| `docs/需求分析.md` | 需求探索、用户角色、可选功能优先级 | 仅作来源；不重复业务流程与风险叙述 |
| `docs/模块划分报告.md` | M1～M14 模块编号/职责/矩阵 | 索引引用；不重复模块划分 |
| `docs/概要设计说明书.docx` | 架构、模块调用、接口设计、数据逻辑/物理结构 | 链接引用；机器契约以代码生成物为准；过期处列入差异清单 |
| `docs/详细设计说明书.docx` | 算法、流程、字段级设计、异常表、测试要点 | 行为不变量引用其已记录的待确认项；不复制各章叙述 |
| `docs/测试计划.docx` | 测试策略 T1～T5、进度、通过准则、评价尺度 | 追溯矩阵链接测试文件；测试清单从 pytest 生成 |
| `docs/部署文档.md` | 服务器部署、systemd/Caddy HTTPS、闭测账号、备份回滚 | 引用链接；不重复命令；清理/告知冲突登记 OPEN |
| `Plan.md` | 旧实施方案与历史锚点 | 改为索引入口与迁移说明；旧章节标题占位保留锚点 |

## 需优先确认的事实性结论

1. `Plan.md` 中 P5 功能（免费额度、排队、30 天清理、自定义模型 API/设置页）当前代码均未实现/仅部分具备，不能写成已完成。
2. P4 报告实际契约比 Plan 多：`citations[]`、`notice`、`answer_count`、可空 `total_score`、`insufficient_reason`、`report_status=partial`、引文必须含候选人作答、断连继续定稿/恰好一次派发/重试状态机。
3. 测试清单以 `pytest --collect-only` 为准（191 项/17 个自动文件 + `live_report.py` 手工在线），`Plan.md` 与 `docs/测试计划.docx` 中的 `test_quota.py` 不存在。
4. 课程文档中概要设计/测试计划仍含过期表述；详细设计与部署文档已部分记录差异，本规范用 OPEN 项交由负责人决定处理方式。
