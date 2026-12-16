# 需求与可测验收条件

> 本文件由 `backend/scripts/spec_gen.py` 从手写源 `docs/spec/requirements.yaml` 渲染；请修改 YAML 后重新运行生成。

- 版本：1.0（更新 2026-12-16）
- 基线：P4 实现范围与 DEC-011~014 裁决后；当前工作区代码与 backend/tests（pytest 默认收集 17 个文件 191 项；-k 'not ping' 190 passed, 1 deselected）
- 来源归属：SRS 原文 `docs/需求规格说明书.docx`；需求探索 `docs/需求分析.md`；模块编号 `docs/模块划分报告.md`；架构/算法/测试/部署分别见 `docs/概要设计说明书.docx`、`docs/详细设计说明书.docx`、`docs/测试计划.docx`、`docs/部署文档.md`。
- 状态图例：`已实现` / `部分实现/未验证` / `未实现` / `暂不实现` / `人工/部署验证`。
- 需求—测试—缺口对照：[traceability.md](traceability.md)；决策与豁免：[decisions.md](decisions.md)。

## 需求清单总览

| ID | 需求 | 来源 | 优先级 | 状态 |
| --- | --- | --- | :-: | --- |
| [REQ-001](#req-001-用户注册登录与个人资料) | 用户注册、登录与个人资料 | SRS 3.1 表3-1-1；3.3 I1；3.6.1 | 必须 | 已实现 |
| [REQ-002](#req-002-公开注册开关与注册状态查询) | 公开注册开关与注册状态查询 | 部署文档 §5～§6；实现补充 | 必须 | 已实现 |
| [REQ-003](#req-003-自定义模型配置与密钥加密存储) | 自定义模型配置与密钥加密存储 | SRS 3.1 表3-1-1；3.2.3；3.3 I7；3.6.1 | 必须 | 部分实现/未验证 |
| [REQ-004](#req-004-每日免费面试额度4-场日) | 每日免费面试额度（4 场/日） | SRS 2.3；3.1 表3-1-1；3.2.3 | 必须 | 暂不实现 |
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
| [REQ-029](#req-029-简历原件保留-30-天后自动清理) | 简历原件保留 30 天后自动清理 | SRS 3.4；3.6.2；详细设计 §14.7 | 必须 | 暂不实现 |
| [REQ-030](#req-030-活动会话上限-10-与排队) | 活动会话上限 10 与排队 | SRS 2.3；3.1；3.5；4.4 | 必须 | 暂不实现 |
| [REQ-031](#req-031-请求限流与-42901-语义) | 请求限流与 42901 语义 | 概要设计 4.2.4（4）；SRS 3.3 O4（42901 检索额度用完） | 补充 | 部分实现/未验证 |
| [REQ-032](#req-032-结构化输出校验重试与-llm-适配) | 结构化输出校验、重试与 LLM 适配 | SRS 3.3 中间数据校验；3.2.3；详细设计 §12 | 必须 | 已实现 |
| [REQ-033](#req-033-统一错误格式与错误码) | 统一错误格式与错误码 | SRS 3.3 O4；3.5；详细设计 §6/§14 | 必须 | 部分实现/未验证 |
| [REQ-034](#req-034-安全保密与访问控制) | 安全保密与访问控制 | SRS 3.6.1；3.2.3 | 必须 | 部分实现/未验证 |
| [REQ-035](#req-035-合规隐私告知ai-标识与公开数据) | 合规：隐私告知、AI 标识与公开数据 | SRS 3.6.2；3.6.3 | 必须 | 部分实现/未验证 |
| [REQ-036](#req-036-三步准备流程与页面状态反馈) | 三步准备流程与页面状态反馈 | SRS 3.6.3；4.4；详细设计 §3 | 必须 | 已实现 |
| [REQ-037](#req-037-可维护性与可测试性) | 可维护性与可测试性 | SRS 3.6.4；测试计划 T1～T5 | 必须 | 已实现 |
| [REQ-038](#req-038-精度与结果质量指标) | 精度与结果质量指标 | SRS 3.2.1 | 必须 | 已实现（指标正式豁免） |
| [REQ-039](#req-039-时间特性与超时重试降级) | 时间特性与超时/重试降级 | SRS 3.2.2；3.5；详细设计 §4.3 | 必须 | 已实现（指标正式豁免） |
| [REQ-040](#req-040-运行环境与闭测部署) | 运行环境与闭测部署 | SRS 4；部署文档 | 必须 | 人工/部署验证 |
| [REQ-041](#req-041-暂不实现与-p5-后续迭代项) | 暂不实现与 P5 后续迭代项 | SRS 2.2/2.3/4.4 可选；详细设计表2-16；Plan §12 | 可选 | 暂不实现 |
| [REQ-042](#req-042-健康检查与配置外置) | 健康检查与配置外置 | 部署文档 §4/§6；概要设计 §3.2.6；Plan §7 | 必须 | 已实现 |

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
- **状态**：`partial`（部分实现/未验证）
- **实现位置**：models/orm.py 用户列；core/security.py AES-GCM；agent/llm.py get_llm 读取；api/users.py 仅返回 has_custom_llm

**验收条件（可测试）**

- [ ] 自定义模型配置包含 base_url/model/api_key；key 用 AES-256-GCM 加密后入库，接口不回传明文。
- [ ] 配置完整时 get_llm 优先使用用户配置；解密失败记录警告并回退项目密钥，不抛 50000。
- [ ] 提供 PUT/DELETE /users/me/llm-config 与设置页入口（延期 P5，当前未实现）。

**验证入口**

- 自动化测试：`backend/tests/test_security.py::test_aes_gcm_roundtrip`, `backend/tests/test_security.py::test_aes_gcm_tamper_detected`, `backend/tests/test_llm_connectivity.py::test_settings_ready`
- 人工/部署验证：无
- 已知缺口：
  - PUT/DELETE /users/me/llm-config 未实现，前端无 /settings 页面，用户无法写入自定义配置。
  - SRS I7 要求 base_url 以 https 开头、model 非空，尚无接口级校验测试。

**备注**：详细设计 §4.2 与表4-2 已把 A4 标为 P5 计划；当前只有读取与加密原语，写入接口延期 P5（DEC-012）。

## REQ-004 每日免费面试额度（4 场/日）

- **来源**：SRS 2.3；3.1 表3-1-1；3.2.3
- **优先级**：必须
- **状态**：`deferred`（暂不实现）
- **实现位置**：config.py FREE_INTERVIEWS_PER_DAY；models/orm.py quota_date/quota_used/uses_free_quota 字段；无 quota 服务与调用点

**验收条件（可测试）**

- [ ] 未配置自定义模型的用户每天最多开始 4 场免费面试；跨日重置。
- [ ] 超过额度时 start 返回 42902，且不写入开始状态。
- [ ] 使用自定义模型的用户不占用免费额度。

**验证入口**

- 自动化测试：无
- 人工/部署验证：无
- 已知缺口：
  - 延期 P5（DEC-012），本期不纳入验收；仅保留字段与常量，无 quota 服务与调用点。

**备注**：P5 后续迭代项；Plan/设计中的 P5 完成口吻已修订，见 DEC-012。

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
- **实现位置**：services/resume_parser.py extract_text/_extract_*

**验收条件（可测试）**

- [ ] TXT 支持 UTF-8 与 GBK 回退；DOCX 同时抽取段落与表格；MD 按纯文本读取。
- [ ] 文字版 PDF 用 PyMuPDF 抽取，文字层去空白后 <20 字符判为扫描件。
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
- **实现位置**：services/paddleocr.py ocr_pdf；config.py OCR_*；.env.example PADDLEOCR_MCP_AISTUDIO_ACCESS_TOKEN

**验收条件（可测试）**

- [ ] PDF 文字层不足 20 字符时调用 PaddleOCR-VL-1.6；只上传前 10 页，临时副本用后清理。
- [ ] 缺 token 或 uvx 返回 HTTP 503 + 50000；超时返回 50401；OCR 后仍为空返回 40003；不泄露正文/凭证。
- [ ] 加密、损坏或空 PDF 不触发云端调用。

**验证入口**

- 自动化测试：`backend/tests/test_resume_parser.py::test_extract_pdf_without_text_layer`, `backend/tests/test_resume_parser.py::test_run_parse_pdf_scan_cloud_success`, `backend/tests/test_resume_parser.py::test_run_parse_pdf_scan_returns_40003_warning`, `backend/tests/test_paddleocr.py::test_scanned_pdf_calls_cloud`, `backend/tests/test_paddleocr.py::test_page_limit_and_temp_cleanup`, `backend/tests/test_paddleocr.py::test_missing_token`, `backend/tests/test_paddleocr.py::test_missing_uvx`, `backend/tests/test_paddleocr.py::test_errors_are_safe`, `backend/tests/test_paddleocr.py::test_startup_is_bounded`
- 人工/部署验证：T4：真实扫描件识别与 AI Studio 授权告知核验
- 已知缺口：
  - 新建页隐私告知尚未明确写出‘扫描件前 10 页发送至 AI Studio’（REQ-035，P5 待办）。

**备注**：DEC-011：按详细设计采用云端 OCR（最多前 10 页、不回退本地 OCR）；隐私告知补齐列入 P5 待办。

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
- [ ] parse_status=done 且 analysis_status∈{done,partial} 时才推进到 awaiting_confirm。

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
- **实现位置**：core/sse.py sse_event；api/stream.py _message_events/_stream；frontend/src/lib/sse.ts

**验收条件（可测试）**

- [ ] SSE 事件类型为 stage/status/token/done/error，帧格式 event: + data: JSON + 空行。
- [ ] stage={stage,name}；status={text}；token={text}；done={message_id,interview_status}；error={code,message}。
- [ ] 定稿后按 12 字符切分 token 推送，客户端拼接与入库 content 一致；无事件 10 s 发 keep-alive 注释。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`, `backend/tests/test_idempotency.py::test_answer_verification_is_saved_with_question`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`
- 人工/部署验证：T4：浏览器逐段显示与刷新恢复走查（详细设计表3-9）
- 已知缺口：
  - token 事件是对已定稿文本切片，不是模型真实流式输出；首字时间指标按 EXEMPT-001 豁免（DEC-013）。
  - 无独立自动化测试验证客户端拼接 text 与库内 content 逐字一致（T4 手动/设计用例）。

## REQ-020 幂等提交、生成互斥与异常复位

- **来源**：SRS 3.5；详细设计 §8；部署文档 SSE 断线说明
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：services/interview_engine.py reserve/release/run_round/_persist；api/stream.py

**验收条件（可测试）**

- [ ] 同一场重复 client_msg_id（大小写不敏感）不重复调用模型：已有面试官定稿则回放该消息；已有候选人消息无后续定稿则复用并继续。
- [ ] generating=true 时 skip/finish/start 返回 40901；不同 client_msg_id 的并发生成请求返回 409，不写第二条作答。
- [ ] 生成异常时通过 error 事件通知并尝试释放 generating；已提交的候选人消息保留，可用原 client_msg_id 重试。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`, `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`
- 人工/部署验证：无

**备注**：幂等匹配先于 generating 检查；重复键在生成中仍按回放/待定逻辑处理。

## REQ-021 断线后后台继续定稿与报告派发

- **来源**：设计派生（详细设计 §3/§8；SRS 3.5 SSH 断开不丢数据）
- **优先级**：必须
- **状态**：`implemented`（已实现）
- **实现位置**：api/stream.py _stream work 线程；services/report.py run_report

**验收条件（可测试）**

- [ ] 单轮生成在独立线程执行，浏览器断开/刷新不取消定稿与数据库写入。
- [ ] SSE 结束（或断线）后若本轮使会话 finished，仍会派发 run_report；刷新后通过 messages/detail 同步可见结果。
- [ ] 前端请求结束无论成功与否都重新同步 detail 与 messages。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay`, `backend/tests/test_report.py::test_finish_once_download_and_access`, `backend/tests/test_report.py::test_concurrent_claim`
- 人工/部署验证：T4：提交后关闭页面/刷新，确认定稿与报告仍生成（详细设计表3-9 用例 06/07）
- 已知缺口：
  - 后台线程定稿有单测覆盖，但浏览器主动断连场景无自动化测试（依赖手动 T4）。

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
- [ ] 停止生成控制延期后续迭代 P5，当前不提供按钮/接口（DEC-012）。

**验证入口**

- 自动化测试：`backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`, `backend/tests/test_report.py::test_finish_once_download_and_access`
- 人工/部署验证：无

**备注**：DEC-011：跳过当前阶段；DEC-012：停止生成延期 P5。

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
- **状态**：`deferred`（暂不实现）
- **实现位置**：config.py RESUME_RETENTION_DAYS=30；无 services/cleanup.py 或 lifespan 清理调用

**验收条件（可测试）**

- [ ] 服务启动或定时任务删除超过 30 天的 uploads 简历原件，并将对应 interviews.resume_path 置空。
- [ ] 清理不删除面试记录/消息/报告；失败不阻断启动。
- [ ] 新建页隐私告知与实际保留行为一致。

**验证入口**

- 自动化测试：无
- 人工/部署验证：无
- 已知缺口：
  - 延期 P5（DEC-012），当前版本未实现自动清理；新建页隐私告知仍写‘保留 30 天后自动删除’，为待修复合规项。

**备注**：DEC-012：延期 P5，本期不纳入验收；新建页告知仍承诺自动删除，记录在 REQ-035。

## REQ-030 活动会话上限 10 与排队

- **来源**：SRS 2.3；3.1；3.5；4.4
- **优先级**：必须
- **状态**：`deferred`（暂不实现）
- **实现位置**：config.py MAX_ACTIVE_SESSIONS=10；schemas/前端/状态允许 queued；无排队/占位逻辑

**验收条件（可测试）**

- [ ] status=running 的会话达到 10 时，新会话 start 前被置为 queued 并返回排队信息。
- [ ] 前端轮询后重新调用 start，有空位时进入 running；优先保障已开始会话。
- [ ] queued 状态不会绕过幂等/归属/状态校验。

**验证入口**

- 自动化测试：无
- 人工/部署验证：无
- 已知缺口：
  - 延期 P5（DEC-012），当前未实现；queued 仅作为状态/前端兼容值。

**备注**：DEC-012：活动会话上限与排队延期 P5，本期不纳入验收。

## REQ-031 请求限流与 42901 语义

- **来源**：概要设计 4.2.4（4）；SRS 3.3 O4（42901 检索额度用完）
- **优先级**：补充
- **状态**：`partial`（部分实现/未验证）
- **实现位置**：core/errors.py RATE_LIMIT=42901；GitHub/Tavily 上游 403/429 映射；无登录/接口级限流

**验收条件（可测试）**

- [ ] 登录等敏感接口按频率限制，超限返回 42901（概要设计要求；延期后续迭代 P5，本期不验收）。
- [ ] 上游 GitHub/Tavily 限流映射 42901（已实现）。

**验证入口**

- 自动化测试：`backend/tests/test_tools.py::test_rate_limited_403_maps_42901`, `backend/tests/test_tools.py::test_search_429_maps_42901`
- 人工/部署验证：无
- 已知缺口：
  - 应用层请求频率限制延期 P5（DEC-012）；上游 GitHub/Tavily 42901 映射已实现并有测试。

**备注**：DEC-012：应用层限流延期 P5。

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
- **状态**：`partial`（部分实现/未验证）
- **实现位置**：core/errors.py AppError/register_exception_handlers；全项目 AppError 抛出点

**验收条件（可测试）**

- [ ] 所有接口错误返回 {code, message, detail?}；code 5 位整数，前 3 位对应 HTTP 状态（内部 50000 等）。
- [ ] 请求 Pydantic 校验失败返回 HTTP 400 + 40000；未命中路由返回 404 + 40401；未捕获异常返回 500 + 50000 且不泄露堆栈。
- [ ] SSE error 事件携带与 REST 一致的业务错误码。
- [ ] 所有登记错误码均有可达场景（当前 42902/40302/42901 部分/未接入）。

**验证入口**

- 自动化测试：`backend/tests/test_health.py::test_unknown_api_route_404_format`, `backend/tests/test_auth.py::test_register_validation_error`, `backend/tests/test_auth.py::test_registration_closed_without_db`, `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`, `backend/tests/test_tools.py::test_get_repo_404_maps_42201`
- 人工/部署验证：无
- 已知缺口：
  - 42902（额度用完）与 42901（应用层限流）因对应功能未实现，当前不可达。

**备注**：错误码权威清单见 generated/errors-config.md。

## REQ-034 安全保密与访问控制

- **来源**：SRS 3.6.1；3.2.3
- **优先级**：必须
- **状态**：`partial`（部分实现/未验证）
- **实现位置**：core/security.py；core/deps.py；core/logger.py；部署文档 HTTPS/Caddy

**验收条件（可测试）**

- [ ] 密码仅存 bcrypt 哈希；JWT 带过期时间；用户自定义 Key 使用 AES-256-GCM（密文+nonce）存储，接口不明文回显。
- [ ] 项目密钥只在环境变量/.env，不入库、不进前端；日志不打印密码/令牌/API Key/简历全文/OCR 正文。
- [ ] 每个业务接口校验登录与资源归属；删除本人面试与简历原件可用。
- [ ] 正式部署通过 HTTPS 对外（部署文档 Caddy）。

**验证入口**

- 自动化测试：`backend/tests/test_security.py::test_password_hash_roundtrip`, `backend/tests/test_security.py::test_jwt_expired`, `backend/tests/test_security.py::test_jwt_garbage`, `backend/tests/test_security.py::test_jwt_wrong_signature`, `backend/tests/test_security.py::test_aes_gcm_roundtrip`, `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden`
- 人工/部署验证：部署文档 §4～§6：systemd + Caddy HTTPS + 健康检查验收
- 已知缺口：
  - HTTPS 由部署反代保证，应用本身不强制；自定义模型配置接口缺失使用户 Key 写入路径未闭环。
  - 尚无 Nginx/Caddy 访问日志脱敏与审计测试。

## REQ-035 合规：隐私告知、AI 标识与公开数据

- **来源**：SRS 3.6.2；3.6.3
- **优先级**：必须
- **状态**：`partial`（部分实现/未验证）
- **实现位置**：frontend/src/app/new/page.tsx 隐私勾选；interview/report/replay 页 AI 标识；services/research.py 隐私过滤

**验收条件（可测试）**

- [ ] 上传前展示隐私告知并要求勾选同意，未勾选不能提交。
- [ ] 面试页、报告页、回放页、Markdown 报告均标注“内容由 AI 生成，仅供训练参考”。
- [ ] 检索只访问公开数据；发给检索服务的词不含姓名/电话/邮箱；网页来源在报告中保留 URL。

**验证入口**

- 自动化测试：`backend/tests/test_research_whitelist.py::test_query_with_candidate_name_blocked`, `backend/tests/test_research_whitelist.py::test_query_with_phone_or_email_blocked`, `backend/tests/test_report.py::test_finish_once_download_and_access`
- 人工/部署验证：T4：/new 未勾选不提交、浏览器三处 AI 标识检查
- 已知缺口：
  - 30 天简历自动清理延期 P5（DEC-012），新建页隐私告知仍写自动删除，需在 P5 前修复告知或实现清理。
  - 扫描件 OCR 将前 10 页发送至 AI Studio，告知文案未明确披露（P5 待办）。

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
- **实现位置**：backend/tests/ 17 个自动收集测试文件（191 项）+ live_report.py 手工在线脚本；frontend eslint.config.mjs；详细设计/测试计划

**验收条件（可测试）**

- [ ] 核心逻辑（状态机、幻觉校验、证据白名单、报告评分/引文、安全原语）有单元测试且默认不联网。
- [ ] pytest 收集 191 项；-k 'not ping' 全通过（允许数据库不可达时 skip）；在线 LLM 测试可单独运行。
- [ ] 前端 ESLint 0 error，next build 成功；支持会话回放复现问题。

**验证入口**

- 自动化测试：`backend/tests/test_state_machine.py::test_followup_limits`, `backend/tests/test_hallucination.py::test_grounded_question_and_fallback`, `backend/tests/test_research_whitelist.py::test_save_rejects_url_outside_whitelist`, `backend/tests/test_report.py::test_half_up_and_weight_validation`, `backend/tests/test_security.py::test_password_hash_roundtrip`
- 人工/部署验证：cd frontend && npm run lint && npm run build；uv run pytest -q -k 'not ping'（当前实测 190 passed, 1 deselected）
- 已知缺口：
  - 前端按测试计划只做 ESLint/next build 静态检查，无组件/E2E 自动化（设计约定）。

**备注**：测试计划已同步实际 17 个测试文件、191 项 + live_report.py 手工在线；DEC-006。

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

## REQ-041 暂不实现与 P5 后续迭代项

- **来源**：SRS 2.2/2.3/4.4 可选；详细设计表2-16；Plan §12
- **优先级**：可选
- **状态**：`deferred`（暂不实现）
- **实现位置**：无对应模块/接口；position 仅保存并进入提示词，不调整评分权重

**验收条件（可测试）**

- [ ] TTS 播报、ASR 语音作答、面试错题集、简历优化建议、多面试官、按岗位调整考察侧重不纳入第一版验收。
- [ ] P5 后续迭代项：每日免费额度、活动会话排队、30 天清理、自定义模型配置入口/设置页、应用层限流、停止生成不纳入本期验收（DEC-012）。
- [ ] 如后续实现，应新增/更新需求 ID、验收条件、数据/接口契约与测试，不修改既有需求语义。

**验证入口**

- 自动化测试：无
- 人工/部署验证：无
- 已知缺口：
  - TTS/ASR 与 M3、M10 模块在总体设计保留为可选，不在当前测试范围。

**备注**：详细设计 2.7/表2-16 已登记暂不实现清单；P5 后续迭代见 DEC-012。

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
