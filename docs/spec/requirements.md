# 需求与可测验收条件

> 本文件由 `backend/scripts/spec_gen.py` 从手写源 `docs/spec/requirements.yaml` 渲染；请修改 YAML 后重新运行生成。

- 版本：1.0（更新 2026-12-26）
- 基线：P5 六项功能 + 简历仓库来源（REQ-044）实现与离线回归完成；pytest 默认收集 245 项（-k 'not ping' 244 passed, 1 deselected），另有 live_p5.py 真实 LLM、e2e_p5_browser.py 与 repo_source_experiments.py 实验脚本
- 来源归属：SRS 原文 `docs/需求规格说明书.docx`；需求探索 `docs/需求分析.md`；模块编号 `docs/模块划分报告.md`；架构/算法/测试/部署分别见 `docs/概要设计说明书.docx`、`docs/详细设计说明书.docx`、`docs/测试计划.docx`、`docs/部署文档.md`。
- 状态图例：`已实现` / `部分实现/未验证` / `未实现` / `暂不实现` / `人工/部署验证`。
- 需求—测试—缺口对照：[traceability.md](traceability.md)；决策与豁免：[decisions.md](decisions.md)。

## 需求清单总览

| ID | 需求 | 来源 | 优先级 | 状态 |
| --- | --- | --- | :-: | --- |
| [REQ-001](#req-001-用户注册登录与个人资料) | 用户注册、登录与个人资料 | SRS 3.1 表3-1-1；3.3 I1；3.6.1 | 必须 | 已实现 |
| [REQ-002](#req-002-公开注册开关与注册状态查询) | 公开注册开关与注册状态查询 | 部署文档 §5～§6；实现补充 | 必须 | 已实现 |
| [REQ-003](#req-003-自定义模型配置与密钥加密存储) | 自定义模型配置与密钥加密存储 | SRS 3.1 表3-1-1；3.2.3；3.3 I7；3.6.1 | 必须 | 已实现 |
| [REQ-004](#req-004-每日免费面试额度4-场日) | 每日免费面试额度（4 场/日） | SRS 2.3；3.1 表3-1-1；3.2.3 | 必须 | 已实现 |
| [REQ-005](#req-005-简历上传校验与仓库地址约束) | 简历上传校验与仓库地址约束 | SRS 3.1 表3-1-2、表3-1-3；3.3 I2/I3；O4 | 必须 | 已实现 |
| [REQ-006](#req-006-简历文本抽取pdfdocxtxtmd) | 简历文本抽取（PDF/DOCX/TXT/MD） | SRS 3.1 表3-1-2；3.3 I2；3.5 | 必须 | 已实现 |
| [REQ-007](#req-007-简历结构化画像-d1) | 简历结构化画像 D1 | SRS 3.1 表3-1-2；3.3 D1；3.2.1 | 必须 | 已实现 |
| [REQ-008](#req-008-扫描件-pdf-云端-ocr-与隐私保护) | 扫描件 PDF 云端 OCR 与隐私保护 | 详细设计 §5/§13.2；SRS 3.3 I2 已按详细设计修订 | 补充 | 已实现 |
| [REQ-009](#req-009-项目分析-d2公开仓库) | 项目分析 D2（公开仓库） | SRS 3.1 表3-1-3；3.3 D2；3.2.2 | 必须 | 已实现 |
| [REQ-010](#req-010-项目分析降级部分完成与重试) | 项目分析降级、部分完成与重试 | SRS 3.5；3.2.2；详细设计 §6 | 必须 | 已实现 |
| [REQ-011](#req-011-面试前联网背景核验-d3) | 面试前联网背景核验 D3 | SRS 3.1 表3-1-4；3.3 D3；3.2.1；3.2.2 | 必须 | 已实现 |
| [REQ-012](#req-012-核验来源白名单隐私拦截与预算超时) | 核验来源白名单、隐私拦截与预算/超时 | SRS 3.5；3.6.1；详细设计 §6.6 | 必须 | 已实现 |
| [REQ-013](#req-013-联网核验终态语义与重试) | 联网核验终态语义与重试 | SRS 3.5；详细设计 §6.7 | 必须 | 已实现 |
| [REQ-014](#req-014-面试官初始化-d4-与第一批-d5) | 面试官初始化 D4 与第一批 D5 | SRS 3.1 表3-1-5；3.3 D4/D5；3.2.2 | 必须 | 已实现 |
| [REQ-015](#req-015-第-4-阶段挑战方向第二批-d5) | 第 4 阶段挑战方向（第二批 D5） | 设计派生（详细设计 §7；SRS 3.1 联网核验与流程控制协作） | 必须 | 已实现 |
| [REQ-016](#req-016-面试中回答核实v-xxx) | 面试中回答核实（V-xxx） | SRS 3.1 表3-1-4、表3-1-6；3.2.2 | 必须 | 已实现 |
| [REQ-017](#req-017-五阶段状态机追问上限与强制收尾) | 五阶段状态机、追问上限与强制收尾 | SRS 3.1 表3-1-6；4.4；设计派生（MAX_FOLLOWUPS/MAX_TURNS 见 config.py） | 必须 | 已实现 |
| [REQ-018](#req-018-面试轮次上限与提前结束) | 面试轮次上限与提前结束 | SRS 3.2.1 表3-2-1；3.3 I5 | 必须 | 已实现 |
| [REQ-019](#req-019-sse-流式事件协议) | SSE 流式事件协议 | SRS 3.3 O1/O2；3.2.2；详细设计 §8 | 必须 | 已实现 |
| [REQ-020](#req-020-幂等提交生成互斥与异常复位) | 幂等提交、生成互斥与异常复位 | SRS 3.5；详细设计 §8；部署文档 SSE 断线说明 | 必须 | 已实现 |
| [REQ-021](#req-021-断线后后台继续定稿与报告派发) | 断线后后台继续定稿与报告派发 | 设计派生（详细设计 §3/§8；SRS 3.5 SSH 断开不丢数据） | 必须 | 已实现 |
| [REQ-022](#req-022-面试官提问幻觉校验修正与备选问题) | 面试官提问幻觉校验、修正与备选问题 | SRS 3.1 表3-1-7；3.2.1；3.5；3.6.2 | 必须 | 已实现 |
| [REQ-023](#req-023-跳过当前阶段与结束面试) | 跳过当前阶段与结束面试 | SRS 4.4 用户控制信号；详细设计 §4/§8 | 必须 | 已实现 |
| [REQ-024](#req-024-面试评估报告生成校验与总分) | 面试评估报告生成、校验与总分 | SRS 3.1 表3-1-8；3.2.1；3.3 O3 | 必须 | 已实现 |
| [REQ-025](#req-025-材料不足partial-与未评分语义) | 材料不足、partial 与未评分语义 | SRS 3.5（不得伪造评估结果）；3.3 O3；详细设计 §10 | 必须 | 已实现 |
| [REQ-026](#req-026-报告自动触发恰好一次与重试状态转换) | 报告自动触发、恰好一次与重试状态转换 | SRS 3.1 表3-1-8（结束触发）；设计派生（详细设计 §10、§11） | 必须 | 已实现 |
| [REQ-027](#req-027-报告查看导出ai-标识与回放页面) | 报告查看、导出、AI 标识与回放页面 | SRS 3.3 O3；3.6.2；4.4 | 必须 | 已实现 |
| [REQ-028](#req-028-数据持久化归属校验与级联删除) | 数据持久化、归属校验与级联删除 | SRS 3.4；3.6.1；3.3 D1～D5；O3 | 必须 | 已实现 |
| [REQ-029](#req-029-简历原件保留-30-天后自动清理) | 简历原件保留 30 天后自动清理 | SRS 3.4；3.6.2；详细设计 §14.7 | 必须 | 已实现 |
| [REQ-030](#req-030-活动会话上限-10-与排队) | 活动会话上限 10 与排队 | SRS 2.3；3.1；3.5；4.4 | 必须 | 已实现 |
| [REQ-031](#req-031-请求限流与-42901-语义) | 请求限流与 42901 语义 | 概要设计 4.2.4（4）；SRS 3.3 O4（42901 检索额度用完） | 补充 | 已实现 |
| [REQ-032](#req-032-结构化输出校验重试与-llm-适配) | 结构化输出校验、重试与 LLM 适配 | SRS 3.3 中间数据校验；3.2.3；详细设计 §12 | 必须 | 已实现 |
| [REQ-033](#req-033-统一错误格式与错误码) | 统一错误格式与错误码 | SRS 3.3 O4；3.5；详细设计 §6/§14 | 必须 | 已实现 |
| [REQ-034](#req-034-安全保密与访问控制) | 安全保密与访问控制 | SRS 3.6.1；3.2.3 | 必须 | 已实现 |
| [REQ-035](#req-035-合规隐私告知ai-标识与公开数据) | 合规：隐私告知、AI 标识与公开数据 | SRS 3.6.2；3.6.3 | 必须 | 已实现 |
| [REQ-036](#req-036-三步准备流程与页面状态反馈) | 三步准备流程与页面状态反馈 | SRS 3.6.3；4.4；详细设计 §3 | 必须 | 已实现 |
| [REQ-037](#req-037-可维护性与可测试性) | 可维护性与可测试性 | SRS 3.6.4；测试计划 T1～T5 | 必须 | 已实现 |
| [REQ-038](#req-038-精度与结果质量指标) | 精度与结果质量指标 | SRS 3.2.1 | 必须 | 已实现（指标正式豁免） |
| [REQ-039](#req-039-时间特性与超时重试降级) | 时间特性与超时/重试降级 | SRS 3.2.2；3.5；详细设计 §4.3 | 必须 | 已实现（指标正式豁免） |
| [REQ-040](#req-040-运行环境与闭测部署) | 运行环境与闭测部署 | SRS 4；部署文档 | 必须 | 人工/部署验证 |
| [REQ-041](#req-041-暂不实现与后续迭代项) | 暂不实现与后续迭代项 | SRS 2.2/2.3/4.4 可选；详细设计表2-16；Plan §12 | 可选 | 暂不实现 |
| [REQ-042](#req-042-健康检查与配置外置) | 健康检查与配置外置 | 部署文档 §4/§6；概要设计 §3.2.6；Plan §7 | 必须 | 已实现 |
| [REQ-043](#req-043-停止生成控制) | 停止生成控制 | DEC-012（P5 范围）；DEC-015；REQ-023/REQ-020/REQ-021 | 必须 | 已实现 |
| [REQ-044](#req-044-简历仓库来源与准备阶段并发地址抽取并发分析needs_repos主页候选) | 简历仓库来源与准备阶段并发（地址抽取/并发分析/needs_repos/主页候选） | 负责人需求变更（仓库来源改为简历）；DEC-018 | 必须 | 已实现 |
| [REQ-045](#req-045-前端改版配套读侧增量失败原因进度概览消息筛选) | 前端改版配套读侧增量（失败原因/进度/概览/消息筛选） | 前端设计方案确认（2026-12-26）；P1/P2 可选增强 | 可选 | 已实现 |

## REQ-001 用户注册、登录与个人资料

- **来源**：SRS 3.1 表3-1-1；3.3 I1；3.6.1
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/auth.py、api/users.py、core/security.py、core/deps.py

**验收条件（可测试）**

- [ ] 用户名为 4～32 位字母/数字/下划线，密码 8～64 位；合法注册返回 201 与 JWT。
- [ ] 重名注册返回 40902；错误凭据登录返回 40101，且不区分用户不存在与密码错误。
- [ ] 除认证与健康检查外的接口携带无效/过期 JWT 返回 40101；资料更新只改提供的字段。

**验证入口**

- 自动化测试：`backend/tests/test_auth.py::test_register_returns_token`, `backend/tests/test_auth.py::test_register_duplicate_username`, `backend/tests/test_auth.py::test_login_success_and_wrong_password`, `backend/tests/test_auth.py::test_me_requires_valid_token`, `backend/tests/test_auth.py::test_update_profile`, `backend/tests/test_security.py::test_jwt_expired`
- 人工/部署验证：无

**备注**：JWT HS256，有效期 JWT_EXPIRE_HOURS=24。

## REQ-002 公开注册开关与注册状态查询

- **来源**：部署文档 §5～§6；实现补充
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：config.py Settings.registration_enabled；api/auth.py

**验收条件（可测试）**

- [ ] 默认关闭公开注册；关闭时 POST /auth/register 返回 HTTP 403 + code 40302。
- [ ] GET /auth/registration-status 免鉴权返回 {enabled: bool}，不缓存。
- [ ] 开启后注册恢复，且无需重新构建前端。

**验证入口**

- 自动化测试：`backend/tests/test_auth.py::test_registration_closed_without_db`, `backend/tests/test_auth.py::test_register_returns_token`
- 人工/部署验证：部署文档 §6 第 2～3 步：/login 隐藏注册入口、直接访问 /register 显示关闭提示

## REQ-003 自定义模型配置与密钥加密存储

- **来源**：SRS 3.1 表3-1-1；3.2.3；3.3 I7；3.6.1
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/users.py PUT/DELETE /users/me/llm-config；models/orm.py 用户列；core/security.py AES-GCM；agent/llm.py resolve_llm_target/get_llm；frontend/src/app/settings/page.tsx 与首页入口

**验收条件（可测试）**

- [ ] 自定义模型配置包含 base_url/model/api_key；base_url 仅允许 https（拒绝凭据、查询串、localhost/回环/内网地址），model/api_key 非空；key 用 AES-256-GCM 加密后入库，响应/日志/异常不回传明文或密文。
- [ ] 提供 PUT/DELETE /users/me/llm-config（204 幂等删除）与 /settings 页面；GET /users/me 返回 has_custom_llm、llm_base_url、llm_model 与额度状态；不同用户配置隔离。
- [ ] 有效自定义配置完整时 get_llm 优先使用用户配置，全部业务 LLM 调用路径传入所属 user；解密失败记录警告并回退项目密钥，不抛 50000；删除后恢复默认模型；自定义目标真实调用失败不自动回退。

**验证入口**

- 自动化测试：`backend/tests/test_p5_llm_config.py::test_llm_config_put_encrypts_and_never_returns_key`, `backend/tests/test_p5_llm_config.py::test_llm_config_validation_and_auth`, `backend/tests/test_p5_llm_config.py::test_llm_config_delete_and_isolation`, `backend/tests/test_p5_llm_config.py::test_get_llm_uses_custom_and_falls_back_on_decrypt_failure`, `backend/tests/test_security.py::test_aes_gcm_roundtrip`, `backend/tests/test_security.py::test_aes_gcm_tamper_detected`, `backend/tests/test_llm_connectivity.py::test_settings_ready`
- 人工/部署验证：backend/tests/live_p5.py::test_live_custom_llm_config_applies_and_delete_restores（真实模型验证配置生效与删除恢复）；backend/tests/e2e_p5_browser.py（Chrome 设置页保存/删除配置）

**备注**：P5 实现；配置变更/解密失败/调用失败口径见 DEC-016。

## REQ-004 每日免费面试额度（4 场/日）

- **来源**：SRS 2.3；3.1 表3-1-1；3.2.3
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/quota.py；services/interview_engine.py reserve/release；api/users.py quota 字段；frontend 首页/设置/面试页额度反馈

**验收条件（可测试）**

- [ ] 未有效配置自定义模型的用户按服务器本地日期每天最多开始 4 场免费面试；跨日自动重置；使用有效自定义模型的用户不占用免费额度。
- [ ] 额度不足 start 返回 HTTP 429 + 42902，不写入 running、不写开场消息；排队不提前消耗额度；重复 start 回放开场不重复扣费。
- [ ] 同一全局锁+行锁事务完成额度查询/扣减/状态更新，并发请求不超过每日上限与活动会话上限；开场失败或开场未落库停止时恢复 ready 并返还额度；解密失败回落默认模型时按免费额度计。

**验证入口**

- 自动化测试：`backend/tests/test_p5_quota_queue.py::test_free_quota_limit_idempotent_and_not_running`, `backend/tests/test_p5_quota_queue.py::test_quota_resets_across_day_and_custom_skips_quota`, `backend/tests/test_p5_quota_queue.py::test_failed_opening_refunds_quota_and_restores_ready`, `backend/tests/test_p5_quota_queue.py::test_concurrent_starts_only_one_uses_last_quota`, `backend/tests/test_p5_stop.py::test_stop_failed_free_start_refunds_and_restores_ready`
- 人工/部署验证：backend/tests/e2e_p5_browser.py（开始面试后首页展示剩余 3/4 场）

**备注**：P5 实现；跨日时区与开场失败返还口径按 DEC-016 默认值，可配置确认后调整。

## REQ-005 简历上传校验与仓库地址约束

- **来源**：SRS 3.1 表3-1-2、表3-1-3；3.3 I2/I3；O4
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/interviews.py create_interview；agent/tools/github.py parse_repo_url

**验收条件（可测试）**

- [ ] 只接受 .pdf/.docx/.txt/.md，非空且 ≤10 MiB；格式/空文件返回 40001，过大返回 40002。
- [ ] 仓库地址必须为 1～3 个 https://github.com/<owner>/<repo> 形式；不合法返回 40000。
- [ ] 实例状态从 preparing 创建并返回 202；原件以 uuid 文件名落盘。

**验证入口**

- 自动化测试：`backend/tests/test_interviews_api.py::test_create_validation_errors`, `backend/tests/test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm`, `backend/tests/test_tools.py::test_parse_repo_url_ok`, `backend/tests/test_tools.py::test_parse_repo_url_rejected`
- 人工/部署验证：无

**备注**：SRS I2 表单项名为简历文件；当前 multipart 字段名为 resume（详细设计已记录该差异）。

## REQ-006 简历文本抽取（PDF/DOCX/TXT/MD）

- **来源**：SRS 3.1 表3-1-2；3.3 I2；3.5
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/resume_parser.py extract_text/_extract_*（含 PDF 链接注解与 DOCX hyperlink 关系目标）；extract_github_refs 正则抽取仓库/主页

**验收条件（可测试）**

- [ ] TXT 支持 UTF-8 与 GBK 回退；DOCX 同时抽取段落与表格；MD 按纯文本读取。
- [ ] 文字版 PDF 用 PyMuPDF 抽取，文字层去空白后 <20 字符判为扫描件；PDF 链接注解 URI 与 DOCX external hyperlink 目标补回纯文本。
- [ ] 不支持格式返回 40001；空/损坏或无法抽取文本返回 40003。

**验证入口**

- 自动化测试：`backend/tests/test_resume_parser.py::test_extract_txt_utf8`, `backend/tests/test_resume_parser.py::test_extract_txt_gbk_fallback`, `backend/tests/test_resume_parser.py::test_extract_docx_including_tables`, `backend/tests/test_resume_parser.py::test_extract_pdf_with_text`, `backend/tests/test_resume_parser.py::test_extract_unsupported_extension`, `backend/tests/test_resume_parser.py::test_extract_empty_plain_file`
- 人工/部署验证：无

## REQ-007 简历结构化画像 D1

- **来源**：SRS 3.1 表3-1-2；3.3 D1；3.2.1
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/resume_parser.py parse_resume/run_parse；models/schemas.py ResumeProfile/normalize_profile

**验收条件（可测试）**

- [ ] LLM 输出经 ResumeProfile Pydantic 校验；失败带错误重试一次，仍失败置 parse_status=failed 并写 warning。
- [ ] 项目编号入库前重排为 P1..Pn；skills 去空白去重；原文没有的字段保持空，不编造。
- [ ] 成功写入 interviews.profile、parse_status=done 并累计 token 用量。

**验证入口**

- 自动化测试：`backend/tests/test_resume_parser.py::test_parse_resume_normalizes_ids_and_dedupes`, `backend/tests/test_resume_parser.py::test_parse_resume_llm_failure_raises`, `backend/tests/test_resume_parser.py::test_run_parse_happy_path`, `backend/tests/test_resume_parser.py::test_run_parse_failure_sets_failed_and_warning`, `backend/tests/test_llm_structured.py::test_retry_with_validation_error_then_success`, `backend/tests/test_llm_structured.py::test_double_failure_raises_apperror`
- 人工/部署验证：T4：≥10 份人工标注简历统计字段准确率（目标 ≥90%，当前无正式样本与记录）
- 已知缺口：
  - 字段抽取准确率 ≥90% 属人工评估指标，尚无标注集与实测报告。

## REQ-008 扫描件 PDF 云端 OCR 与隐私保护

- **来源**：详细设计 §5/§13.2；SRS 3.3 I2 已按详细设计修订
- **优先级**：补充
- **状态**：`implemented`（已实现）
- **实现位置**：services/paddleocr.py ocr_pdf；config.py OCR_*；.env.example PADDLEOCR_MCP_AISTUDIO_ACCESS_TOKEN；新建页隐私告知

**验收条件（可测试）**

- [ ] PDF 文字层不足 20 字符时调用 PaddleOCR-VL-1.6；只上传前 10 页，临时副本用后清理。
- [ ] 缺 token 或 uvx 返回 HTTP 503 + 50000；超时返回 50401；OCR 后仍为空返回 40003；不泄露正文/凭证。
- [ ] 加密、损坏或空 PDF 不触发云端调用；新建面试页明确告知无有效文字层扫描件 PDF 最多前 10 页将发送至 AI Studio。

**验证入口**

- 自动化测试：`backend/tests/test_resume_parser.py::test_extract_pdf_without_text_layer`, `backend/tests/test_resume_parser.py::test_run_parse_pdf_scan_cloud_success`, `backend/tests/test_resume_parser.py::test_run_parse_pdf_scan_returns_40003_warning`, `backend/tests/test_paddleocr.py::test_scanned_pdf_calls_cloud`, `backend/tests/test_paddleocr.py::test_page_limit_and_temp_cleanup`, `backend/tests/test_paddleocr.py::test_missing_token`, `backend/tests/test_paddleocr.py::test_missing_uvx`, `backend/tests/test_paddleocr.py::test_errors_are_safe`, `backend/tests/test_paddleocr.py::test_startup_is_bounded`
- 人工/部署验证：backend/tests/e2e_p5_browser.py 检查 /new 页面云端 OCR 明确告知

**备注**：DEC-011：按详细设计采用云端 OCR（最多前 10 页、不回退本地 OCR）；P5 已补齐隐私告知。

## REQ-009 项目分析 D2（公开仓库）

- **来源**：SRS 3.1 表3-1-3；3.3 D2；3.2.2
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/project_analysis.py analyze_repo/run_analysis；agent/tools/github.py；models/schemas.py ProjectReport

**验收条件（可测试）**

- [ ] 逐仓库读取元数据、语言占比、README、递归目录树，LLM 挑选 ≤5 个关键文件后生成 D2。
- [ ] repo 指标由 GitHub API 结果填充；findings 的 source_url 只能来自仓库主页或已读取的 blob 地址，统一编号 F-001..。
- [ ] related_project_id 仅在匹配 D1 项目编号时保留，否则置空。

**验证入口**

- 自动化测试：`backend/tests/test_project_analysis.py::test_analyze_repo_assembles_report`, `backend/tests/test_project_analysis.py::test_analyze_repo_related_project_id_validated`, `backend/tests/test_project_analysis.py::test_analyze_repo_key_file_fallback_heuristic`, `backend/tests/test_project_analysis.py::test_run_analysis_all_ok`, `backend/tests/test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm`
- 人工/部署验证：无

## REQ-010 项目分析降级、部分完成与重试

- **来源**：SRS 3.5；3.2.2；详细设计 §6
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/project_analysis.py run_analysis/_fail_analysis；api/interviews.py retry；services/tasks.py advance_after_preparation

**验收条件（可测试）**

- [ ] 单仓库不存在/私有返回 42201；其他仓库继续；至少一份报告且有失败/降级记录时 analysis_status=partial。
- [ ] 全部仓库失败时 analysis_status=failed，interview 留在 preparing，可调用 retry/analysis。
- [ ] parse_status=done 且 analysis_status∈{done,partial,needs_repos} 时才推进到 awaiting_confirm；needs_repos 允许用户不填仓库直接确认画像进入面试（REQ-044）。

**验证入口**

- 自动化测试：`backend/tests/test_project_analysis.py::test_analyze_repo_repo_not_found_42201`, `backend/tests/test_project_analysis.py::test_run_analysis_one_repo_404_marks_partial`, `backend/tests/test_project_analysis.py::test_run_analysis_all_fail`, `backend/tests/test_interviews_api.py::test_retry_parse_recovers_from_failure`, `backend/tests/test_interviews_api.py::test_retry_research_and_init_state_rules`
- 人工/部署验证：无

**备注**：详细设计表2-9 已记录：SRS 文案曾写‘两项都结束→awaiting_confirm’，实际解析失败或分析失败不推进，需确认口径。

## REQ-011 面试前联网背景核验 D3

- **来源**：SRS 3.1 表3-1-4；3.3 D3；3.2.1；3.2.2
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/research.py run_research/ResearchContext；agent/prompts.py RESEARCH_SYSTEM

**验收条件（可测试）**

- [ ] 使用 ReAct Agent 与 GitHub/检索/抓取/save_verification_item 工具生成 D3，编号 C-001..，最多 20 条。
- [ ] status 只能为 verified/contradicted/suspicious/unverifiable；前三种必须附证据，unverifiable 可不附证据但 note 说明原因。
- [ ] 条目数量目标 10～20 条，代码只强制上限 20，不强制下限（DEC-011）。

**验证入口**

- 自动化测试：`backend/tests/test_research_whitelist.py::test_items_capped_at_max`, `backend/tests/test_research_whitelist.py::test_invalid_status_rejected`, `backend/tests/test_research_whitelist.py::test_verified_requires_evidence_unverifiable_does_not`, `backend/tests/test_research_whitelist.py::test_run_research_done_and_triggers_append`
- 人工/部署验证：T4：核验状态与人工判断一致率 ≥80%（需标注样本与判断依据）
- 已知缺口：
  - 核验一致率 ≥80% 按 EXEMPT-002 正式豁免硬验收，列为后续 T4 人工评估目标。

**备注**：DEC-011：SRS 已修订为‘最多 20 条（目标 10～20 条）’。

## REQ-012 核验来源白名单、隐私拦截与预算/超时

- **来源**：SRS 3.5；3.6.1；详细设计 §6.6
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/research.py ResearchContext/configured tools/_invoke_agent

**验收条件（可测试）**

- [ ] evidence.url 必须属于本次工具返回 URL 集合或仓库/findings 种子集合，否则拒绝写入并向 LLM 返回错误。
- [ ] web_search 查询词包含候选人姓名（≥2 字）/邮箱/手机号时拦截，不发起外部请求。
- [ ] 外部检索调用最多 RESEARCH_MAX_TOOL_CALLS=12 次；整体超时 RESEARCH_TIMEOUT=120 s，保留已保存条目。

**验证入口**

- 自动化测试：`backend/tests/test_research_whitelist.py::test_save_rejects_url_outside_whitelist`, `backend/tests/test_research_whitelist.py::test_save_accepts_tool_returned_url`, `backend/tests/test_research_whitelist.py::test_seed_urls_from_repos_and_findings`, `backend/tests/test_research_whitelist.py::test_query_with_candidate_name_blocked`, `backend/tests/test_research_whitelist.py::test_query_with_phone_or_email_blocked`, `backend/tests/test_research_whitelist.py::test_retrieval_budget_exhausted`
- 人工/部署验证：无

## REQ-013 联网核验终态语义与重试

- **来源**：SRS 3.5；详细设计 §6.7
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/research.py run_research/_persist_items/_finalize

**验收条件（可测试）**

- [ ] 正常结束且有条目 → research_status=done；有条目但超时/预算/异常 → partial 并写 warning；没有任何条目 → failed。
- [ ] 重试 research 先清理旧 verification_items 与第 4 阶段方向，再重新执行。
- [ ] 条目入库 → 追加第 4 阶段方向 → 最后写终态，避免轮询看到 done 时方向未就绪。

**验证入口**

- 自动化测试：`backend/tests/test_research_whitelist.py::test_run_research_done_and_triggers_append`, `backend/tests/test_research_whitelist.py::test_run_research_timeout_keeps_items_partial`, `backend/tests/test_research_whitelist.py::test_run_research_error_with_items_partial`, `backend/tests/test_research_whitelist.py::test_run_research_no_items_failed`, `backend/tests/test_research_whitelist.py::test_run_research_retry_clears_old_stage4`
- 人工/部署验证：无

## REQ-014 面试官初始化 D4 与第一批 D5

- **来源**：SRS 3.1 表3-1-5；3.3 D4/D5；3.2.2
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/interviewer_init.py run_init/_assemble；api/interviews.py confirm_profile

**验收条件（可测试）**

- [ ] 确认画像后并行触发初始化与核验；初始化生成 D4（name/style/difficulty/position/opening）与第 1、2、3、5 阶段方向。
- [ ] 第 1 阶段固定 1 个方向，第 5 阶段固定收尾；第 2/3 阶段方向只能引用 F-xxx 证据，缺失时按证据模板兜底。
- [ ] 初始化成功 init_status=done 且 initializing→ready，不等待核验；失败 init_status=failed 并记录 warning，可重试，不自动兜底默认人设/方向。
- [ ] D5 数量按证据与风险动态生成（6～13 条，目标 8～13 条），不伪造证据补足。

**验证入口**

- 自动化测试：`backend/tests/test_interviewer_init.py::test_run_init_generates_persona_and_directions`, `backend/tests/test_interviewer_init.py::test_run_init_llm_failure_marks_failed`, `backend/tests/test_interviewer_init.py::test_run_init_fallback_directions_when_llm_gives_none`, `backend/tests/test_interviewer_init.py::test_run_init_retry_preserves_stage4`, `backend/tests/test_interviews_api.py::test_confirm_profile_saves_and_moves_to_initializing`
- 人工/部署验证：无

**备注**：DEC-011：初始化失败不兜底；方向数量按证据动态。

## REQ-015 第 4 阶段挑战方向（第二批 D5）

- **来源**：设计派生（详细设计 §7；SRS 3.1 联网核验与流程控制协作）
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/interviewer_init.py maybe_append_stage4；services/state_machine.py advance

**验收条件（可测试）**

- [ ] 仅当 init_status=done 且已落库条目中存在 contradicted/suspicious 时追加第 4 阶段方向，证据引用 C-xxx。
- [ ] 最多 4 条；LLM 失败时按条目模板兜底；已有第 4 阶段方向或无风险条目时幂等跳过。
- [ ] 状态机进入第 4 阶段时若仍无方向，按风险条目即时补建；无风险条目则跳过第 4 阶段。

**验证入口**

- 自动化测试：`backend/tests/test_interviewer_init.py::test_append_stage4_only_risk_items`, `backend/tests/test_interviewer_init.py::test_append_stage4_idempotent`, `backend/tests/test_interviewer_init.py::test_append_stage4_skips_without_risk_items`, `backend/tests/test_interviewer_init.py::test_append_stage4_waits_for_init_and_items`, `backend/tests/test_interviewer_init.py::test_append_stage4_llm_failure_falls_back_to_template`, `backend/tests/test_state_machine.py::test_skip_entire_stage_and_build_challenge`
- 人工/部署验证：无

## REQ-016 面试中回答核实（V-xxx）

- **来源**：SRS 3.1 表3-1-4、表3-1-6；3.2.2
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/answer_verify.py Verification；services/interview_engine.py run_round

**验收条件（可测试）**

- [ ] 仅当 LLM 决策 need_verify=true 时核实；只读工具限 github_get_repo/github_read_file/web_search，最多 3 次调用、整体 10 s。
- [ ] 核实只允许本场仓库；web_search 查询词做隐私过滤；只引用实际检索到的来源。
- [ ] 超时/无可用来源/无引用来源一律记 unverifiable，不阻断面试；V 编号取该作答 seq，存入 messages.verify_result。

**验证入口**

- 自动化测试：`backend/tests/test_answer_verify.py::test_verification_keeps_only_retrieved_evidence`, `backend/tests/test_answer_verify.py::test_verification_timeout_and_no_more_calls`, `backend/tests/test_answer_verify.py::test_lookup_scope_privacy_and_budget`, `backend/tests/test_idempotency.py::test_answer_verification_is_saved_with_question`
- 人工/部署验证：无

## REQ-017 五阶段状态机、追问上限与强制收尾

- **来源**：SRS 3.1 表3-1-6；4.4；设计派生（MAX_FOLLOWUPS/MAX_TURNS 见 config.py）
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/state_machine.py advance；config.py MAX_FOLLOWUPS/MAX_TURNS

**验收条件（可测试）**

- [ ] 阶段只能按 1→2→3→4→5 前进；跳过（skip）使当前阶段所有方向 state=done 并进入下一可用方向。
- [ ] 追问只发生在阶段 2/3/4 的 active 方向，难度 1/2/3 每个方向最多追问 0/1/2 次；输入方向对象不被原地修改。
- [ ] 已发提问数 turns≥MAX_TURNS-1（29）且 stage<5 时强制收尾，下一问为第 5 阶段；随后无待问方向时返回 active=None，会话 finished。

**验证入口**

- 自动化测试：`backend/tests/test_state_machine.py::test_followup_limits`, `backend/tests/test_state_machine.py::test_skip_entire_stage_and_build_challenge`, `backend/tests/test_state_machine.py::test_challenge_without_claim_uses_generic_topic`, `backend/tests/test_state_machine.py::test_round_limit_reserves_last_question_for_closing`, `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`
- 人工/部署验证：无

**备注**：跳过粒度为整阶段（DEC-011 已确认）；详细设计同步。

## REQ-018 面试轮次上限与提前结束

- **来源**：SRS 3.2.1 表3-2-1；3.3 I5
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：config.py MAX_TURNS=30；services/state_machine.py advance

**验收条件（可测试）**

- [ ] 每场上限 30 轮：已发 29 条提问时下一问强制进入第 5 阶段，总提问不超过 30。
- [ ] 用户可跳过当前阶段或提前结束，实际轮数允许少于 15 轮（DEC-011）。

**验证入口**

- 自动化测试：`backend/tests/test_state_machine.py::test_round_limit_reserves_last_question_for_closing`
- 人工/部署验证：无

**备注**：DEC-011：SRS 3.2.1/3.3 I5 已修订为最多 30 轮，允许提前结束。

## REQ-019 SSE 流式事件协议

- **来源**：SRS 3.3 O1/O2；3.2.2；详细设计 §8
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：core/sse.py sse_event；api/stream.py _message_events/_queue_events/_stream；frontend/src/lib/sse.ts

**验收条件（可测试）**

- [ ] SSE 事件类型为 stage/status/token/done/error，帧格式 event: + data: JSON + 空行。
- [ ] stage={stage,name}；status={text}；token={text}；done={message_id,interview_status}；error={code,message}；排队 done.message_id=0/status=queued，停止生成旧任务输出 status+done.message_id=0/当前状态。
- [ ] 定稿后按 12 字符切分 token 推送，客户端拼接与入库 content 一致；无事件 10 s 发 keep-alive 注释。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`, `backend/tests/test_idempotency.py::test_answer_verification_is_saved_with_question`, `backend/tests/test_p5_quota_queue.py::test_queue_when_ten_running_and_resume_after_finish`, `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`
- 人工/部署验证：backend/tests/e2e_p5_browser.py 浏览器逐段展示、刷新恢复、排队与停止控制走查
- 已知缺口：
  - token 事件是对已定稿文本切片，不是模型真实流式输出；首字时间指标按 EXEMPT-001 豁免（DEC-013）。

**备注**：P5 增加排队与控制结果 done.message_id=0 约定。

## REQ-020 幂等提交、生成互斥与异常复位

- **来源**：SRS 3.5；详细设计 §8；部署文档 SSE 断线说明
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/interview_engine.py reserve/release/run_round/_persist；api/stream.py；generation_id 令牌

**验收条件（可测试）**

- [ ] 同一场重复 client_msg_id（大小写不敏感）不重复调用模型：已有面试官定稿则回放该消息；已有候选人消息无后续定稿则复用并继续。
- [ ] generating=true 时 skip/finish/start 返回 40901；不同 client_msg_id 的并发生成请求返回 409，不写第二条作答。
- [ ] 生成异常通过 error 事件通知并按 generation_id 条件释放 generating；已提交候选人消息保留，可用原 client_msg_id 重试；旧任务取消/新任务开始后旧任务不得覆盖新状态。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`, `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`, `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry`, `backend/tests/test_p5_stop.py::test_stop_auth_ownership_and_stale_release`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`
- 人工/部署验证：无

**备注**：幂等匹配先于 generating 检查；P5 增加 generation_id 防止旧任务误复位/误写回。

## REQ-021 断线后后台继续定稿与报告派发

- **来源**：设计派生（详细设计 §3/§8；SRS 3.5 SSH 断开不丢数据）
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/stream.py _stream work 线程；services/report.py run_report

**验收条件（可测试）**

- [ ] 单轮生成在独立线程执行，浏览器断开/刷新不取消定稿与数据库写入（与用户主动停止生成明确区分）。
- [ ] SSE 结束（或断线）后若本轮使会话 finished，仍会派发 run_report；刷新后通过 messages/detail 同步可见结果。
- [ ] 前端请求结束无论成功与否都重新同步 detail 与 messages。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`, `backend/tests/test_report.py::test_finish_once_download_and_access`, `backend/tests/test_report.py::test_concurrent_claim`, `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry`
- 人工/部署验证：backend/tests/e2e_p5_browser.py（真实浏览器继续/停止/恢复/报告流程）

**备注**：P5 停止生成仅取消当前单轮业务写回；断线续跑行为保持不变。

## REQ-022 面试官提问幻觉校验、修正与备选问题

- **来源**：SRS 3.1 表3-1-7；3.2.1；3.5；3.6.2
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/hallucination.py check/fallback；services/interview_engine.py _question/run_round

**验收条件（可测试）**

- [ ] 问题必须 1～300 字、纯文本无 Markdown、不涉及性别/地域/婚育，并至少引用一条本轮可用证据（有证据时）。
- [ ] 问题中的仓库细节标识（路径/类名/函数名/带点包名/snake_case 等，通用技术词除外）必须出现在所引证据文本中，否则判违规。
- [ ] 首检失败推送“正在调整问题……”，反馈违规项让 LLM 修正一次（有回答时可用 github_read_file 补证）；复检仍失败或异常用有证据支撑的备选问题，corrected=fallback；原文保存在 original_content。

**验证入口**

- 自动化测试：`backend/tests/test_hallucination.py::test_invalid_questions`, `backend/tests/test_hallucination.py::test_generic_terms_and_punctuation_boundaries`, `backend/tests/test_hallucination.py::test_grounded_question_and_fallback`, `backend/tests/test_hallucination.py::test_stage4_fallback_quotes_the_claim`, `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`
- 人工/部署验证：无

**备注**：证据引用率口径按 DEC-011：有可用证据的问题 100% 引用；无证据/开场收尾模板允许空引用。

## REQ-023 跳过当前阶段与结束面试

- **来源**：SRS 4.4 用户控制信号；详细设计 §4/§8
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/stream.py skip/finish；services/interview_engine.py；frontend/src/app/interview/page.tsx

**验收条件（可测试）**

- [ ] skip 返回 SSE 并跳过当前阶段全部方向；finish 结束 running 面试并置 finished/ended_at/方向 done，重复 finish 幂等。
- [ ] generating=true 时 skip/finish 返回 40901。
- [ ] 停止生成控制已单独在 REQ-043 实现并测试，不再延期。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`, `backend/tests/test_report.py::test_finish_once_download_and_access`
- 人工/部署验证：backend/tests/e2e_p5_browser.py（结束面试与报告）

**备注**：DEC-011：跳过当前阶段；停止生成见 REQ-043（DEC-015）。

## REQ-024 面试评估报告生成、校验与总分

- **来源**：SRS 3.1 表3-1-8；3.2.1；3.3 O3
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/report.py generate_report/_assemble/calculate_total_score；models/schemas.py ReportDraft/InterviewReport

**验收条件（可测试）**

- [ ] 五个维度各给 0～100 整数分、评语与引文；ReportDraft 校验维度齐全/key 唯一，分数拒绝小数、布尔、字符串与越界。
- [ ] 代码按权重 30/25/20/15/10 用 Decimal 计算总分并 ROUND_HALF_UP 保留 1 位小数；不采用模型给的总分。
- [ ] 引文 ID 只在本场消息与 F/C/V 命名空间回查，越界丢弃并记 warning；不以模型改写原文，citations 使用库内原文。
- [ ] 阶段评语只保留有作答阶段；issues 必须关联可回查作答；improvement_plan 按 priority 排序；summary 写入报告。

**验证入口**

- 自动化测试：`backend/tests/test_report.py::test_half_up_and_weight_validation`, `backend/tests/test_report.py::test_strict_scores`, `backend/tests/test_report.py::test_duplicate_or_missing_dimension`, `backend/tests/test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind`, `backend/tests/test_report.py::test_missing_answer_reference_does_not_count_as_score`
- 人工/部署验证：无

## REQ-025 材料不足、partial 与未评分语义

- **来源**：SRS 3.5（不得伪造评估结果）；3.3 O3；详细设计 §10
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/report.py generate_report/_assemble；api/reports.py _report

**验收条件（可测试）**

- [ ] 没有任何候选人作答：不调用 LLM，生成 summary 说明材料不足、total_score=null，report_status=partial。
- [ ] 模型返回 insufficient_reason（非空）时 dimensions 必须为空，报告 total_score=null、partial；不得编造分数。
- [ ] 部分维度因无可回查作答被移除时，不计算总分，summary 标注材料不足；report 仍可查看与导出。
- [ ] report_status∈{done,partial} 且 status=finished 且有报告时才提供 GET /report 与 /report.md；否则 42202。

**验证入口**

- 自动化测试：`backend/tests/test_report.py::test_missing_answer_reference_does_not_count_as_score`, `backend/tests/test_report.py::test_no_answer_partial_report_does_not_call_model`, `backend/tests/test_report.py::test_finish_once_download_and_access`
- 人工/部署验证：在线质量脚本 backend/tests/live_report.py 的 greeting 分支（不进入默认 pytest 收集）
- 已知缺口：
  - insufficient_reason 的 ReportDraft 校验与报告输出缺少独立离线单测（仅 live_report 覆盖问候场景）。

**备注**：DEC-011：材料不足口径已确认（不评分、total_score=null、report_status=partial）。

## REQ-026 报告自动触发、恰好一次与重试状态转换

- **来源**：SRS 3.1 表3-1-8（结束触发）；设计派生（详细设计 §10、§11）
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/stream.py finish 与 _stream；services/report.py run_report；api/interviews.py retry_interview_task

**验收条件（可测试）**

- [ ] finish 将 running→finished；仅当 report_status=pending 时派发 run_report，重复 finish 不重复派发。
- [ ] run_report 用 SELECT ... FOR UPDATE 领取：仅 status=finished 且 report_status=pending 时置 running；并发第二次调用直接返回，不重复调用 LLM/计费。
- [ ] 生成结束写 report/total_score/report_status(done/partial/failed) 并累计 token/warning；已非 running 的行不覆盖。
- [ ] retry/report 仅允许 status=finished 且 report_status=failed；非 failed/非 finished 返回 42202；受理时置 pending 返回 202 再后台生成。

**验证入口**

- 自动化测试：`backend/tests/test_report.py::test_finish_once_download_and_access`, `backend/tests/test_report.py::test_concurrent_claim`, `backend/tests/test_report.py::test_invalid_model_output_and_retry`, `backend/tests/test_report.py::test_no_answer_partial_report_does_not_call_model`
- 人工/部署验证：无

**备注**：DEC-008：finish 仅 pending 派发、run_report 行锁领取、retry 仅 finished+failed。

## REQ-027 报告查看、导出、AI 标识与回放页面

- **来源**：SRS 3.3 O3；3.6.2；4.4
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/reports.py；services/report_markdown.py render_markdown；frontend/src/app/report/page.tsx、replay/page.tsx

**验收条件（可测试）**

- [ ] 报告页展示总分/五维雷达图、维度评语与引文、阶段表现、问题点、改进计划与 AI 生成标识。
- [ ] GET /report 返回同一份已保存快照且 Cache-Control: no-store；仅本人可访问（他人 40301，未登录 40101）。
- [ ] GET /report.md 返回 text/markdown 附件，内容与 render_markdown(保存的报告) 一致，转义用户/模型文本，避免注入 HTML/链接/标题。
- [ ] PDF 由前端 window.print() 打印；/replay?id= 展示消息与证据并支持按消息定位。

**验证入口**

- 自动化测试：`backend/tests/test_report.py::test_finish_once_download_and_access`, `backend/tests/test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind`, `backend/tests/test_report.py::test_no_answer_partial_report_does_not_call_model`
- 人工/部署验证：T4：报告页雷达图、打印 PDF、回放页跳转与证据展开走查
- 已知缺口：
  - 前端无自动化测试（按测试计划 T5 仅 ESLint + next build）。

## REQ-028 数据持久化、归属校验与级联删除

- **来源**：SRS 3.4；3.6.1；3.3 D1～D5；O3
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：models/orm.py 三张表；core/deps.py get_current_user/get_owned_interview；api/interviews.py delete_interview

**验收条件（可测试）**

- [ ] MySQL 8 三张表 users/interviews/messages；utf8mb4，时间 DATETIME(3)，结构化对象存 JSON 列。
- [ ] users.username 唯一；messages 联合唯一 (interview_id, client_msg_id)；外键 ON DELETE CASCADE。
- [ ] 所有面试子资源访问校验归属：不存在 40401，非本人 40301；删除面试级联删除消息并尝试删除简历原件。

**验证入口**

- 自动化测试：`backend/tests/test_interviews_api.py::test_delete_cascades_and_removes_file`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`, `backend/tests/test_report.py::test_finish_once_download_and_access`, `backend/tests/test_security.py::test_jwt_roundtrip`
- 人工/部署验证：无

**备注**：删除顺序为先删文件再删记录（详细设计 §11.13 已记录补偿/顺序改进项）；当前行为以此为准。

## REQ-029 简历原件保留 30 天后自动清理

- **来源**：SRS 3.4；3.6.2；详细设计 §14.7
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/cleanup.py cleanup_expired_resumes/run_cleanup_once；main.py lifespan 启动执行+周期守护线程；config.py RESUME_RETENTION_DAYS/CLEANUP_INTERVAL_SECONDS

**验收条件（可测试）**

- [ ] 启动时与运行期周期清理超过 30 天的 uploads 简历原件（created_at < now-30天，恰好 30 天保留），并清空 interviews.resume_path；面试记录/消息/画像/报告保留。
- [ ] 文件已不存在时补清路径；删除失败保留路径可重试；DB 更新失败后文件缺失可由下次清理恢复；重复执行幂等；与用户主动删除通过行锁串行化。
- [ ] 只处理 uploads/<文件名> 且解析位于上传目录内的路径，不误删上传目录外文件；失败不阻断启动；日志不泄露正文/敏感信息；新建页告知与实际一致。

**验证入口**

- 自动化测试：`backend/tests/test_p5_cleanup.py::test_cleanup_boundary_retains_recent_and_preserves_records`, `backend/tests/test_p5_cleanup.py::test_cleanup_missing_file_clears_path`, `backend/tests/test_p5_cleanup.py::test_cleanup_delete_failure_keeps_path_for_retry`, `backend/tests/test_p5_cleanup.py::test_cleanup_db_failure_recovers_next_run`, `backend/tests/test_p5_cleanup.py::test_cleanup_never_deletes_outside_upload_dir`, `backend/tests/test_p5_cleanup.py::test_run_cleanup_once_never_raises`, `backend/tests/test_p5_cleanup.py::test_cleanup_and_user_delete_serialize`
- 人工/部署验证：backend/tests/e2e_p5_browser.py 检查 /new 隐私告知与 30 天清理说明一致

**备注**：DEC-015；实验对比见 experiments/p5-experiments.md §4。

## REQ-030 活动会话上限 10 与排队

- **来源**：SRS 2.3；3.1；3.5；4.4
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/quota.py prepare_start_slot/queued_position/start_serialization_lock；services/interview_engine.py reserve；schemas/InterviewDetail.queue_position；frontend interview 页排队轮询

**验收条件（可测试）**

- [ ] 全局 status=running 会话达到 MAX_ACTIVE_SESSIONS=10 时，新 start 置 queued 并返回包含排队位置的 SSE 信息；GET 详情返回 queue_position；不扣额度、不写消息。
- [ ] 全局命名锁与行锁串行化计数/状态提交，多用户并发不突破 10；finish/自然结束/删除立即释放空位，排队请求重试时仅空位数个成功，其余继续 queued。
- [ ] 已开始会话不受影响；前端展示排队状态并每 3s 自动重试，有空位时进入 running；重启后 running/queued 状态与计数从数据库恢复；归属/幂等/互斥规则不绕过。

**验证入口**

- 自动化测试：`backend/tests/test_p5_quota_queue.py::test_queue_when_ten_running_and_resume_after_finish`, `backend/tests/test_p5_quota_queue.py::test_concurrent_starts_respect_active_limit`, `backend/tests/test_p5_quota_queue.py::test_queued_retry_race_for_one_released_slot`, `backend/tests/test_p5_quota_queue.py::test_restart_preserves_states_and_clears_generating`
- 人工/部署验证：backend/tests/e2e_p5_browser.py（触发排队、释放空位后自动恢复面试）

**备注**：P5 实现；不承诺严格 FIFO/空闲会话超时回收（DEC-016 待确认默认口径）。

## REQ-031 请求限流与 42901 语义

- **来源**：概要设计 4.2.4（4）；SRS 3.3 O4（42901 检索额度用完）
- **优先级**：补充
- **状态**：`implemented`（已实现）
- **实现位置**：core/rate_limit.py SlidingWindowLimiter；config.py RATE_LIMIT_*；api/auth.py、interviews.py、stream.py、users.py 校验点；GitHub/Tavily 上游映射

**验收条件（可测试）**

- [ ] 登录、注册、新建面试、单轮 LLM（start/answers/skip）、报告结束/重试、模型配置写入按来源/用户滑动窗口限流；超限返回 HTTP 429 + code 42901 + retry_after_s，与额度不足 42902 区分。
- [ ] 上游 GitHub/Tavily 限流仍映射 42901；SSE 长连接持续时间不计入限流，队列轮询 GET 不受影响；仅信任本机回环反代转发的 X-Forwarded-For。
- [ ] 阈值集中在 config.py 可维护可测试；单进程内存实现重启清零/多进程不共享的限制写入部署文档。

**验证入口**

- 自动化测试：`backend/tests/test_p5_rate_limit.py::test_login_rate_limit_and_42901_format`, `backend/tests/test_p5_rate_limit.py::test_register_rate_limit`, `backend/tests/test_p5_rate_limit.py::test_high_cost_create_interview_rate_limit`, `backend/tests/test_p5_rate_limit.py::test_queue_polling_not_rate_limited`, `backend/tests/test_tools.py::test_rate_limited_403_maps_42901`, `backend/tests/test_tools.py::test_search_429_maps_42901`
- 人工/部署验证：无
- 已知缺口：
  - 单进程内存限流在多 worker 部署下不共享计数（部署文档固定 --workers 1）。

**备注**：P5 实现；阈值默认值按 DEC-016 待负责人确认可调整。

## REQ-032 结构化输出校验、重试与 LLM 适配

- **来源**：SRS 3.3 中间数据校验；3.2.3；详细设计 §12
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：agent/llm.py get_llm/structured_generate/TokenCounter；config.py PURPOSE_TEMPERATURES

**验收条件（可测试）**

- [ ] 结构化输出统一走 structured_generate：JSON 约束 + 宽容解析 + Pydantic 校验，失败带错误重试一次，总尝试 2 次，仍失败抛 AppError(50000)。
- [ ] 按用途设置 temperature（parse/verify=0、init=0.5、question=0.7、report=0.2）；未知用途告警并按 0.0。
- [ ] get_llm 优先用户配置、解密失败回退项目密钥并记录警告；token 用量按输入/输出累计，跨重试合计。

**验证入口**

- 自动化测试：`backend/tests/test_llm_structured.py::test_plain_json`, `backend/tests/test_llm_structured.py::test_fenced_and_surrounding_prose`, `backend/tests/test_llm_structured.py::test_retry_with_validation_error_then_success`, `backend/tests/test_llm_structured.py::test_double_failure_raises_apperror`, `backend/tests/test_llm_structured.py::test_usage_accumulates_across_retry`
- 人工/部署验证：backend/tests/test_llm_connectivity.py 真实连通性用例（默认全量包含；-k 'not ping' 时排除）

**备注**：实现未使用 with_structured_output，而是手写等价协议，以满足带错重试与通用兼容网关。

## REQ-033 统一错误格式与错误码

- **来源**：SRS 3.3 O4；3.5；详细设计 §6/§14
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：core/errors.py AppError/register_exception_handlers；全项目 AppError 抛出点；42901/42902 实际触发路径

**验收条件（可测试）**

- [ ] 所有接口错误返回 {code, message, detail?}；code 5 位整数，前 3 位对应 HTTP 状态（内部 50000 等）；Pydantic 校验异常 detail 可安全 JSON 序列化。
- [ ] 请求 Pydantic 校验失败返回 HTTP 400 + 40000；未命中路由返回 404 + 40401；未捕获异常返回 500 + 50000 且不泄露堆栈。
- [ ] SSE error 事件携带与 REST 一致的业务错误码；登记错误码 42901（应用层限流）与 42902（免费额度不足）均有实际触发路径与测试。

**验证入口**

- 自动化测试：`backend/tests/test_health.py::test_unknown_api_route_404_format`, `backend/tests/test_auth.py::test_register_validation_error`, `backend/tests/test_auth.py::test_registration_closed_without_db`, `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`, `backend/tests/test_tools.py::test_get_repo_404_maps_42201`, `backend/tests/test_p5_llm_config.py::test_llm_config_validation_and_auth`, `backend/tests/test_p5_quota_queue.py::test_free_quota_limit_idempotent_and_not_running`, `backend/tests/test_p5_rate_limit.py::test_login_rate_limit_and_42901_format`
- 人工/部署验证：无

**备注**：错误码权威清单见 generated/errors-config.md。

## REQ-034 安全保密与访问控制

- **来源**：SRS 3.6.1；3.2.3
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：core/security.py；core/deps.py；core/logger.py；api/users.py llm-config；services/storage.py；部署文档 HTTPS/Caddy

**验收条件（可测试）**

- [ ] 密码仅存 bcrypt 哈希；JWT 带过期时间；用户自定义 Key 使用 AES-256-GCM（密文+nonce）存储，接口不明文回显，日志不输出密钥/密文。
- [ ] 项目密钥只在环境变量/.env，不入库、不进前端；日志不打印密码/令牌/API Key/简历全文/OCR 正文。
- [ ] 每个业务接口校验登录与资源归属；删除本人面试与简历原件可用；自定义模型 base_url 服务端强制 HTTPS 并拒绝本机/内网地址。
- [ ] 正式部署通过 HTTPS 对外（部署文档 Caddy），应用限流信任来源限定本机反代。

**验证入口**

- 自动化测试：`backend/tests/test_security.py::test_password_hash_roundtrip`, `backend/tests/test_security.py::test_jwt_expired`, `backend/tests/test_security.py::test_jwt_garbage`, `backend/tests/test_security.py::test_jwt_wrong_signature`, `backend/tests/test_security.py::test_aes_gcm_roundtrip`, `backend/tests/test_p5_llm_config.py::test_llm_config_put_encrypts_and_never_returns_key`, `backend/tests/test_p5_stop.py::test_stop_auth_ownership_and_stale_release`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`
- 人工/部署验证：部署文档 §4～§6：systemd + Caddy HTTPS + 健康检查验收
- 已知缺口：
  - 反代访问日志脱敏与审计仍由部署侧配置负责（未纳入自动化）。

**备注**：P5 关闭自定义模型 Key 写入路径；base_url HTTPS 与内网地址限制见 INV-017。

## REQ-035 合规：隐私告知、AI 标识与公开数据

- **来源**：SRS 3.6.2；3.6.3
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：frontend/src/app/new/page.tsx 隐私告知与勾选；interview/report/replay 页 AI 标识；report_markdown notice；services/cleanup.py 30 天清理；services/research.py 隐私过滤

**验收条件（可测试）**

- [ ] 上传前展示隐私告知并要求勾选同意，未勾选不能提交；告知与 30 天自动清理一致，并明确无有效文字层扫描件 PDF 最多前 10 页可能发送至 AI Studio 云端 OCR。
- [ ] 面试页、报告页、回放页、Markdown 报告均标注“内容由 AI 生成，仅供训练参考”。
- [ ] 检索只访问公开数据；发给检索服务的词不含姓名/电话/邮箱；网页来源在报告中保留 URL。

**验证入口**

- 自动化测试：`backend/tests/test_research_whitelist.py::test_query_with_candidate_name_blocked`, `backend/tests/test_research_whitelist.py::test_query_with_phone_or_email_blocked`, `backend/tests/test_report.py::test_finish_once_download_and_access`, `backend/tests/test_p5_cleanup.py::test_cleanup_boundary_retains_recent_and_preserves_records`
- 人工/部署验证：backend/tests/e2e_p5_browser.py（未勾选禁用提交、隐私告知文案、面试/报告/回放/Markdown AI 标识）

**备注**：P5 已实现 30 天清理并补齐扫描件云端 OCR 告知。

## REQ-036 三步准备流程与页面状态反馈

- **来源**：SRS 3.6.3；4.4；详细设计 §3
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：frontend/src/app/new、prepare、interview、report、replay 页面；lib/api.ts、lib/sse.ts

**验收条件（可测试）**

- [ ] 用户经‘上传简历并提交仓库地址→确认画像与配置→开始面试’三步进入面试；页面参数一律查询参数。
- [ ] 解析/初始化/核验期间显示任务状态并轮询；失败任务展示重试按钮。
- [ ] SSE 断开或缺少 done 时自动同步已保存对话，保留输入框/重试本轮；401 自动清 token 跳转登录页。

**验证入口**

- 自动化测试：`backend/tests/test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm`, `backend/tests/test_interviews_api.py::test_end_to_end_flow_pages_data`
- 人工/部署验证：T4：按测试计划验收单走查 8 个页面（登录、注册、首页、新建、准备、面试、报告、回放；设置页延期 P5）

**备注**：DEC-012：设置页随 P5 延期；当前实际 8 个页面。

## REQ-037 可维护性与可测试性

- **来源**：SRS 3.6.4；测试计划 T1～T5
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：backend/tests/ 自动收集测试文件（含 P5 5 个离线测试文件 + live_p5.py/e2e_p5_browser.py 手工验收）；backend/scripts/p5_experiments.py；frontend eslint.config.mjs

**验收条件（可测试）**

- [ ] 核心逻辑（状态机、幻觉校验、证据白名单、报告评分/引文、安全原语、P5 额度/排队/清理/限流/停止生成）有单元测试且默认不联网。
- [ ] pytest 默认收集通过（-k 'not ping' 全通过，数据库不可达时相关用例按既有约定 skip）；真实 LLM 与 Chrome 浏览器验收脚本可单独执行。
- [ ] 前端 ESLint 0 error，next build 成功；支持会话回放复现问题；关键并发性质有真实 MySQL 实验记录。

**验证入口**

- 自动化测试：`backend/tests/test_state_machine.py::test_followup_limits`, `backend/tests/test_hallucination.py::test_grounded_question_and_fallback`, `backend/tests/test_research_whitelist.py::test_save_rejects_url_outside_whitelist`, `backend/tests/test_report.py::test_half_up_and_weight_validation`, `backend/tests/test_security.py::test_password_hash_roundtrip`, `backend/tests/test_p5_quota_queue.py::test_concurrent_starts_respect_active_limit`, `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry`
- 人工/部署验证：cd frontend && npm run lint && npm run build；uv run pytest -q -k 'not ping'；uv run pytest backend/tests/live_p5.py -s；uv run --with playwright python backend/tests/e2e_p5_browser.py；uv run python backend/scripts/p5_experiments.py
- 已知缺口：
  - 前端交互自动化以独立 Playwright 验收脚本执行，不纳入默认 npm 脚本/CI 依赖。

**备注**：测试计划同步实际测试文件与手工入口；DEC-006。

## REQ-038 精度与结果质量指标

- **来源**：SRS 3.2.1
- **优先级**：必须
- **状态**：`exempt`（已实现（指标正式豁免））
- **实现位置**：规则校验/报告校验实现；人工准确率与一致率未形成评测流程

**验收条件（可测试）**

- [ ] 简历字段抽取准确率 ≥90%：≥10 份样例简历与人工标注逐项对比（按 EXEMPT-002 作为后续人工评估目标，不纳入本期硬验收，不宣称已达成）。
- [ ] 核验状态与人工判断一致率 ≥80%：覆盖四种状态并保存依据（按 EXEMPT-002 作为后续人工评估目标，不纳入本期硬验收）。
- [ ] 有可用证据的业务问题均能对应核验条目/检索证据/项目分析发现，引用率 100%，不得编造仓库细节；无可用证据或开场/收尾模板允许空引用并标记 fallback（DEC-011）。
- [ ] 文本全程 UTF-8，SSE 分片按序拼接与入库文本逐字一致。

**验证入口**

- 自动化测试：`backend/tests/test_hallucination.py::test_invalid_questions`, `backend/tests/test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind`
- 人工/部署验证：T4：人工标注集与报告统计（尚未执行）
- 正式豁免：`EXEMPT-002`（见 decisions.md）
- 已知缺口：
  - EXEMPT-002 正式豁免 90%/80% 硬验收（DEC-014）；证据引用口径按 DEC-011 限定；不宣称已达成准确率/一致率。

**备注**：DEC-011/014。

## REQ-039 时间特性与超时/重试降级

- **来源**：SRS 3.2.2；3.5；详细设计 §4.3
- **优先级**：必须
- **状态**：`exempt`（已实现（指标正式豁免））
- **实现位置**：config.py LLM_TIMEOUT/LLM_MAX_RETRIES/RESEARCH_TIMEOUT/ANSWER_VERIFY_TIMEOUT/OCR_TIMEOUT/HTTP_TIMEOUT；各服务降级路径

**验收条件（可测试）**

- [ ] 硬超时与重试按 config.py：LLM 单次 120 s、最多重试 2 次；核验整体 120 s；回答核实 10 s；OCR 180 s；HTTP 10 s。
- [ ] 超时/降级保留已取得数据并标记 partial/unverifiable/failed，不伪造结果。
- [ ] P90 目标（解析 30 s、项目分析 60 s、核验 90 s、初始化 20 s、首字 3/15 s、报告 120 s 等）正式作为优化目标/实测记录项（EXEMPT-001），不纳入本期自动化硬验收；硬超时与重试仍是硬性约束（DEC-013）。

**验证入口**

- 自动化测试：`backend/tests/test_answer_verify.py::test_verification_timeout_and_no_more_calls`, `backend/tests/test_research_whitelist.py::test_run_research_timeout_keeps_items_partial`, `backend/tests/test_paddleocr.py::test_startup_is_bounded`, `backend/tests/test_tools.py::test_timeout_maps_50401`, `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`
- 人工/部署验证：scripts/parse_resume_timing.py、tests/test_llm_connectivity.py、T4 验收计时（尚未形成 20 次 P90 报告）
- 正式豁免：`EXEMPT-001`（见 decisions.md）
- 已知缺口：
  - EXEMPT-001 正式豁免全部 P90 时间硬验收（DEC-013）；未形成 ECS 10 并发 20 次 P90 报告；首字 3 s 与 token 切片口径差异一并记录。

**备注**：DEC-013：硬超时/重试不豁免；P90 指标豁免。

## REQ-040 运行环境与闭测部署

- **来源**：SRS 4；部署文档
- **优先级**：必须
- **状态**：`manual`（人工/部署验证）
- **实现位置**：docs/部署文档.md；start.sh/start.bat；backend/scripts/create_user.py；frontend 静态导出脚本

**验收条件（可测试）**

- [ ] 本地 Windows 10/11 + Python 3.13 + uv + MySQL 8 可按 README 启动；前端可静态导出并由 FastAPI 托管。
- [ ] Linux 云服务器按部署文档使用 systemd + Caddy HTTPS + 关闭注册 + 预建测试账号运行。
- [ ] 健康检查返回 status/config_ok/db_ok，不调用 LLM；degraded 不暴露缺失项名称。

**验证入口**

- 自动化测试：`backend/tests/test_health.py::test_health_ok`, `backend/tests/test_security.py::test_jwt_roundtrip`
- 人工/部署验证：部署文档 §5 创建测试账号；§6 上线验收 1～5 步；§7 备份/回滚
- 已知缺口：
  - 自动化验证仅覆盖健康检查与配置必需项；服务部署/HTTPS/备份恢复依赖人工验收。

## REQ-041 暂不实现与后续迭代项

- **来源**：SRS 2.2/2.3/4.4 可选；详细设计表2-16；Plan §12
- **优先级**：可选
- **状态**：`deferred`（暂不实现）
- **实现位置**：无对应模块/接口；position 仅保存并进入提示词，不调整评分权重

**验收条件（可测试）**

- [ ] TTS 播报、ASR 语音作答、面试错题集、简历优化建议、多面试官、按岗位调整考察侧重不纳入本期验收。
- [ ] DEC-012 历史延期项（每日免费额度、活动会话排队、30 天清理、自定义模型配置入口/设置页、应用层限流、停止生成）已在 P5 按 DEC-015 实现并分别登记于 REQ-003/004/029/030/031/043。
- [ ] 如后续实现暂不实现项，应新增/更新需求 ID、验收条件、数据/接口契约与测试，不修改既有需求语义。

**验证入口**

- 自动化测试：无
- 人工/部署验证：无
- 已知缺口：
  - TTS/ASR 与 M3/M10 模块仍为可选，不在当前测试范围。

**备注**：详细设计 2.7/表2-16 已登记暂不实现清单；P5 六项已完成，见 DEC-015。

## REQ-042 健康检查与配置外置

- **来源**：部署文档 §4/§6；概要设计 §3.2.6；Plan §7
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/health.py；config.py Settings/常量；.env.example；main.py lifespan

**验收条件（可测试）**

- [ ] GET /health 免鉴权、不调用 LLM，返回 {status, config_ok, db_ok}；任一依赖不满足返回 degraded（HTTP 200）。
- [ ] 必填环境变量缺失时 import/启动即失败；可选缺失可降级；真实环境变量优先于 .env。
- [ ] 启动 lifespan 幂等建表、复位僵尸任务与 generating 标志；数据库不可达只告警不阻断启动。

**验证入口**

- 自动化测试：`backend/tests/test_health.py::test_health_ok`, `backend/tests/test_llm_connectivity.py::test_settings_ready`
- 人工/部署验证：部署文档 §4：curl /api/v1/health 检查 JSON 是否 ok
- 已知缺口：
  - lifespan 的 create_all/reset_zombie_tasks 无直接集成测试（有 test_health 与代码检查）。

**备注**：配置键清单见 generated/errors-config.md；spec_check 校验 .env.example 与 Settings 键一致。

## REQ-043 停止生成控制

- **来源**：DEC-012（P5 范围）；DEC-015；REQ-023/REQ-020/REQ-021
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：models/orm.py Interview.generation_id；core/migrations.py 兼容补列；services/interview_engine.py reserve/_check_current/release/_persist/GenerationCancelled；agent/llm.py structured_generate cancel_check；api/stream.py POST /interviews/{id}/stop（别名 /stop-generation、/cancel）；frontend interview 页停止按钮

**验收条件（可测试）**

- [ ] POST /interviews/{id}/stop（需登录与归属）取消当前生成：递增 generation_id、复位 generating、返回 {id,status,generating,stopped}；重复停止幂等；开场未落库停止恢复 ready 并返还免费额度。
- [ ] 停止后旧任务即使在模型调用中、刚返回、即将提交或新一轮已开始，也不能写回旧消息、覆盖新任务、推进阶段、触发报告或误清新锁；已提交候选人回答保留，可立即用原 client_msg_id 重试。
- [ ] 本地等待可在模型阻塞时快速中止（守护线程+200ms 取消轮询）；明确不保证终止上游推理与计费；浏览器断开/刷新仍按原行为继续定稿；前端提供停止生成按钮并恢复可重试状态。

**验证入口**

- 自动化测试：`backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry`, `backend/tests/test_p5_stop.py::test_stop_failed_free_start_refunds_and_restores_ready`, `backend/tests/test_p5_stop.py::test_stop_auth_ownership_and_stale_release`
- 人工/部署验证：backend/tests/live_p5.py::test_live_default_interview_stop_continue_and_report（真实模型生成中停止、重试、报告）；backend/tests/e2e_p5_browser.py（浏览器停止按钮与重试/继续面试）
- 已知缺口：
  - 同步 SDK 无法验证真正终止上游推理/计费（仅取消业务写回与本地等待）。

**备注**：P5 实现；停止后保留候选人回答、不保留部分面试官内容、不提供编辑重发的默认语义见 DEC-016。

## REQ-044 简历仓库来源与准备阶段并发（地址抽取/并发分析/needs_repos/主页候选）

- **来源**：负责人需求变更（仓库来源改为简历）；DEC-018
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/interviews.py create_interview/update_interview_repos；services/tasks.py run_preparation_tasks/advance_after_preparation；services/resume_parser.py extract_text/extract_github_refs/run_parse；services/project_analysis.py run_analysis/match_profile_to_repos/finalize_repo_candidates；agent/tools/github.py list_user_repos；models/orm.py repo_candidates/homepage_urls；frontend new/prepare

**验收条件（可测试）**

- [ ] POST /interviews 不再必填 repo_urls（仍兼容可选手工 1~3 个）；第 1 阶段 extract_text 后，LLM 画像解析与「正则抽地址+并发仓库分析」并行；run_analysis 并发分析仓库；LLM projects[].repo_url 仅补充合并去重。
- [ ] 正则抽取 GitHub 仓库与个人主页地址并归一化去重（≤3 个自动分析，超 3 个交用户选择）；仅主页时调用 GitHub API 列出公开仓库并与画像项目匹配，匹配 1~3 个自动绑定并触发分析（每项目最高分），0 个或 >3 个留在 needs_repos。
- [ ] 无地址/无可分析仓库/候选待选择时 analysis_status=needs_repos，准备页使用弹窗补充/选择仓库；候选超过 3 个且存在项目时弹窗让用户自己匹配项目（project_matches 写回项目 repo_url），PUT /interviews/{id}/repos 重新触发分析；needs_repos 不阻塞确认画像进入面试；并发写 warnings/token_usage 不丢更新。

**验证入口**

- 自动化测试：`backend/tests/test_resume_parser.py::test_extract_pdf_keeps_link_annotation_target`, `backend/tests/test_resume_parser.py::test_extract_docx_keeps_hyperlink_relationship_target`, `backend/tests/test_resume_parser.py::test_extract_github_refs_rules`, `backend/tests/test_resume_parser.py::test_extract_github_refs_real_resume_samples`, `backend/tests/test_tools.py::test_list_user_repos_normalizes_public_list`, `backend/tests/test_tools.py::test_list_user_repos_404_maps_error`, `backend/tests/test_project_analysis.py::test_run_analysis_analyzes_repos_concurrently`, `backend/tests/test_project_analysis.py::test_match_profile_to_repos_ranks_and_thresholds`, `backend/tests/test_project_analysis.py::test_concurrent_warnings_and_token_usage_no_loss`, `backend/tests/test_interviews_api.py::test_create_extracts_repo_from_resume_text`, `backend/tests/test_interviews_api.py::test_create_too_many_repos_needs_selection_and_can_select`, `backend/tests/test_interviews_api.py::test_create_no_repo_needs_repos_and_confirm_without_repo`, `backend/tests/test_interviews_api.py::test_create_homepage_only_auto_binds_matched_repo`, `backend/tests/test_interviews_api.py::test_create_homepage_only_unmatched_stays_needs_repos`, `backend/tests/test_interviews_api.py::test_create_homepage_more_than_three_matched_requires_user_matching`, `backend/tests/test_interviews_api.py::test_update_repos_validation_and_state_rules`
- 人工/部署验证：backend/scripts/repo_source_experiments.py（离线抽取/正则；--live-match 真实 GitHub 主页匹配）

**备注**：DEC-018：负责人 2026-12-23 确认主页匹配自动绑定、needs_repos 弹窗、候选 >3 由用户自己匹配项目；工程方案已落地。

## REQ-045 前端改版配套读侧增量（失败原因/进度/概览/消息筛选）

- **来源**：前端设计方案确认（2026-12-26）；P1/P2 可选增强
- **优先级**：可选
- **状态**：`implemented`（已实现）
- **实现位置**：services/interview_views.py；services/tasks.py add_warning/clear_failure_warnings；api/interviews.py /overview、列表统计与 latest_failure/progress；api/stream.py messages stage/evidence_id；services/resume_parser、project_analysis、research、interviewer_init、report 失败标记与成功清理

**验收条件（可测试）**

- [ ] GET /interviews/{id} 新增 latest_failure（当前仍为 failed 的任务中最近一条失败说明，含 task/code/message/occurred_at）与 progress（由 D5 提问方向派生五阶段 pending/active/done 与 active_direction_id）；无失败任务或未生成方向时为空。
- [ ] 任务失败写入 warnings 时标记 kind=failure 与 occurred_at（report 失败同样标记）；重试成功后清理该任务的失败提示，partial 等普通提示保留；旧数据无 kind 时按任务状态兼容识别。
- [ ] GET /interviews 列表项新增 report_status、answer_count、duration_s；新增 GET /interviews/overview 实时聚合本人场次、评分均分/最近窗口变化、作答总数与累计时长（无样本时为空，不补零），不新增表或落库字段。
- [ ] GET /interviews/{id}/messages 在保留 after_seq 默认行为的前提下支持可选 stage（1~5）与 evidence_id（F/C/V）筛选，参数同时生效；未传参数时响应与原有契约一致。

**验证入口**

- 自动化测试：`backend/tests/test_interview_insights.py::test_detail_latest_failure_prefers_marked_failure_and_clears`, `backend/tests/test_interview_insights.py::test_failure_warning_metadata_and_cleanup`, `backend/tests/test_interview_insights.py::test_latest_failure_legacy_warning_and_fallback`, `backend/tests/test_interview_insights.py::test_detail_progress_from_directions`, `backend/tests/test_interview_insights.py::test_list_summary_stats_and_overview`, `backend/tests/test_interview_insights.py::test_build_overview_windows_and_rounding`, `backend/tests/test_interview_insights.py::test_messages_optional_filters`
- 人工/部署验证：无
- 已知缺口：
  - 前端目前仅同步类型定义，尚未在界面接入 latest_failure/progress/overview 与消息筛选（保持本期仅后端增量范围）。

**备注**：全部为读侧派生或可选参数，默认响应兼容；不新增数据库表/列，不改状态机/额度/鉴权规则。
