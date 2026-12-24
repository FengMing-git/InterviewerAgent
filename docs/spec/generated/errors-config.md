# 错误码与配置契约

> 本文件由 `backend/scripts/spec_gen.py` 从代码事实自动生成，请勿手工修改；修改事实源后运行 `uv run python backend/scripts/spec_gen.py` 重新生成。

- 来源：`backend/app/core/errors.py`、`backend/app/config.py`、`backend/.env.example`

## 错误码

| 名称 | 值 | 含义/注释 | 来源 |
| --- | --- | --- | --- |
| `PARAM_INVALID` | `40000` | 请求参数校验失败 | `backend/app/core/errors.py:28` |
| `RESUME_FORMAT_UNSUPPORTED` | `40001` | 简历文件格式不支持 | `backend/app/core/errors.py:29` |
| `RESUME_TOO_LARGE` | `40002` | 简历文件超过大小上限 | `backend/app/core/errors.py:30` |
| `RESUME_NO_TEXT` | `40003` | PDF 无文字层，抽不出文本 | `backend/app/core/errors.py:31` |
| `UNAUTHORIZED` | `40101` | 未登录 / token 过期或无效 / 用户名密码错误 | `backend/app/core/errors.py:32` |
| `FORBIDDEN` | `40301` | 访问他人资源 | `backend/app/core/errors.py:33` |
| `REGISTRATION_CLOSED` | `40302` | 暂停公开注册 | `backend/app/core/errors.py:34` |
| `NOT_FOUND` | `40401` | 资源不存在 | `backend/app/core/errors.py:35` |
| `GENERATING` | `40901` | 上一轮回答仍在生成中 | `backend/app/core/errors.py:36` |
| `USERNAME_TAKEN` | `40902` | 用户名已被占用 | `backend/app/core/errors.py:37` |
| `RATE_LIMIT` | `42901` | 请求过于频繁（每分钟次数限制） | `backend/app/core/errors.py:38` |
| `QUOTA_EXCEEDED` | `42902` | 每日免费面试额度已用完 | `backend/app/core/errors.py:39` |
| `REPO_INACCESSIBLE` | `42201` | 仓库不存在或私有 | `backend/app/core/errors.py:40` |
| `STATE_INVALID` | `42202` | 当前面试状态不允许该操作 | `backend/app/core/errors.py:41` |
| `UPSTREAM_TIMEOUT` | `50401` | 外部服务（LLM / GitHub / Tavily）超时 | `backend/app/core/errors.py:42` |
| `INTERNAL` | `50000` | 服务器内部错误（兜底） | `backend/app/core/errors.py:43` |

## 调参常量（`config.py`，不进 .env）

| 常量 | 值 | 说明 | 来源 |
| --- | --- | --- | --- |
| `UPLOAD_MAX_BYTES` | `10485760` |  | `backend/app/config.py:34` |
| `LLM_TIMEOUT` | `120.0` | 单次生成硬超时（秒） | `backend/app/config.py:36` |
| `LLM_MAX_RETRIES` | `2` | 调用失败重试次数 | `backend/app/config.py:37` |
| `HTTP_TIMEOUT` | `10.0` | 外部 HTTP 单请求超时（秒），GitHub / 网页抓取 | `backend/app/config.py:38` |
| `RESEARCH_TIMEOUT` | `120.0` | 联网核实整体硬超时（秒）→ 以已得证据落库，置 partial | `backend/app/config.py:39` |
| `RESEARCH_MAX_TOOL_CALLS` | `12` |  | `backend/app/config.py:42` |
| `SQL_ECHO` | `false` | 打印 SQLAlchemy 生成的 SQL（排查建表/慢查询时改 True） | `backend/app/config.py:43` |
| `JWT_EXPIRE_HOURS` | `24` | 登录 JWT 有效期（小时） | `backend/app/config.py:46` |
| `FREE_INTERVIEWS_PER_DAY` | `4` | 无自定义模型的用户每日免费面试场数 | `backend/app/config.py:47` |
| `MAX_ACTIVE_SESSIONS` | `10` | 同时进行的面试会话上限（超出则排队） | `backend/app/config.py:48` |
| `RESUME_RETENTION_DAYS` | `30` | 简历原件保留天数，到期删除并清空 resume_path | `backend/app/config.py:49` |
| `CLEANUP_INTERVAL_SECONDS` | `21600` | 简历清理定时任务间隔（秒）；启动时也会执行一次 | `backend/app/config.py:50` |
| `MAX_REPOS` | `3` | 单场面试最多绑定的公开仓库数 | `backend/app/config.py:51` |
| `REPO_ANALYSIS_MAX_WORKERS` | `3` | 项目分析并发线程数上限（与 MAX_REPOS 对齐） | `backend/app/config.py:52` |
| `HOMEPAGE_CANDIDATES_MAX` | `20` | 主页列出仓库后保留的候选上限（供用户确认/选择） | `backend/app/config.py:53` |
| `HOMEPAGE_MATCH_MIN_SCORE` | `0.1` | 原型主页匹配置信阈值（是否自动绑定待产品确认） | `backend/app/config.py:54` |
| `MAX_TURNS` | `30` | 面试总轮数上限，达到后强制进入第 5 阶段收尾 | `backend/app/config.py:55` |
| `MAX_FOLLOWUPS` | `{"1": 0, "2": 1, "3": 2}` | 按难度档位（1-3）的每个方向追问次数上限 | `backend/app/config.py:56` |
| `ANSWER_MAX_CHARS` | `2000` | 候选人单条回答长度上限（字） | `backend/app/config.py:57` |
| `QUESTION_MAX_CHARS` | `300` | 面试官单条提问长度上限（字） | `backend/app/config.py:58` |
| `ANSWER_VERIFY_MAX_TOOL_CALLS` | `3` | 面试中核实（单轮）工具调用上限 | `backend/app/config.py:59` |
| `ANSWER_VERIFY_TIMEOUT` | `10.0` | 面试中核实整体时限（秒） | `backend/app/config.py:60` |
| `ZOMBIE_TASK_MINUTES` | `5` | 后台任务僵死判定阈值（分钟），启动时复位 | `backend/app/config.py:61` |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | 默认统计窗口（秒） | `backend/app/config.py:64` |
| `RATE_LIMIT_LOGIN_PER_IP` | `10` | 登录：每 IP 每窗口最多尝试次数 | `backend/app/config.py:65` |
| `RATE_LIMIT_REGISTER_PER_IP` | `5` | 注册：每 IP 每窗口最多尝试次数 | `backend/app/config.py:66` |
| `RATE_LIMIT_CREATE_INTERVIEW_PER_USER` | `10` | 新建面试（上传+后台解析） | `backend/app/config.py:67` |
| `RATE_LIMIT_LLM_ROUND_PER_USER` | `30` | 开始/回答/跳过等触发单轮 LLM 的请求 | `backend/app/config.py:68` |
| `RATE_LIMIT_REPORT_RETRY_PER_USER` | `10` | 报告重试/补派发请求 | `backend/app/config.py:69` |
| `RATE_LIMIT_LLM_CONFIG_PER_USER` | `20` | 自定义模型配置写入/删除 | `backend/app/config.py:70` |
| `VERIFICATION_ITEMS_MAX` | `20` | D3 核验条目最多保留条数 | `backend/app/config.py:73` |
| `VERIFICATION_ITEMS_TARGET` | `10` | 提示词中的条目数量目标下限（目标 10~20 条） | `backend/app/config.py:74` |
| `SEARCH_MAX_RESULTS` | `5` | Tavily 单次搜索返回结果数 | `backend/app/config.py:75` |
| `WEB_FETCH_MAX_BYTES` | `524288` | 网页抓取下载字节上限 | `backend/app/config.py:76` |
| `WEB_FETCH_MAX_CHARS` | `6000` | 网页正文送入 LLM 的字符上限 | `backend/app/config.py:77` |
| `WEB_FETCH_MAX_REDIRECTS` | `5` | 网页抓取重定向跳数上限（每跳都重新做内网校验） | `backend/app/config.py:78` |
| `DIRECTIONS_STAGE2_MAX` | `4` | 第 2 阶段（项目深挖）提问方向数上限 | `backend/app/config.py:79` |
| `DIRECTIONS_STAGE3_MAX` | `3` | 第 3 阶段（原理追问）提问方向数上限 | `backend/app/config.py:80` |
| `DIRECTIONS_STAGE4_MAX` | `4` | 第 4 阶段（挑战提问）提问方向数上限 | `backend/app/config.py:81` |
| `RESUME_TEXT_MAX_CHARS` | `12000` | 简历原文送入 LLM 的字符上限（超出截断） | `backend/app/config.py:84` |
| `OCR_MAX_PAGES` | `10` | 云端 OCR 最多上传前 10 页，限制成本与处理时间 | `backend/app/config.py:85` |
| `OCR_TIMEOUT` | `180.0` | MCP 启动、识别及关闭的整体超时（秒） | `backend/app/config.py:86` |
| `PADDLEOCR_MODEL` | `"PaddleOCR-VL-1.6"` |  | `backend/app/config.py:87` |
| `README_MAX_CHARS` | `8000` | README 送入 LLM 的字符上限 | `backend/app/config.py:88` |
| `FILE_CONTENT_MAX_CHARS` | `6000` | 单个关键文件送入 LLM 的字符上限 | `backend/app/config.py:89` |
| `TREE_MAX_ENTRIES` | `500` | 目录树送入 LLM 的条目上限（超出按路径排序截断） | `backend/app/config.py:90` |
| `KEY_FILES_MAX` | `5` | 每个仓库挑选的关键文件数上限（Plan §6.1） | `backend/app/config.py:91` |
| `FINDINGS_PER_REPO_MAX` | `10` | 每个仓库 D2 findings 条数上限 | `backend/app/config.py:92` |
| `GITHUB_README_MAX_BYTES` | `262144` | README 超过此大小时只摘要文件头 | `backend/app/config.py:93` |
| `GITHUB_FILE_MAX_BYTES` | `524288` | 关键文件超过此大小时跳过不读 | `backend/app/config.py:94` |
| `SCORE_LABELS` | `{"technical_accuracy": "技术准确性", "project_understanding": "项目理解", "problem_solving": "问题解决", "expression_logic": "表达逻辑", "evidence_consistency": "证据一致性"}` |  | `backend/app/config.py:96` |
| `SCORE_WEIGHTS` | `{"technical_accuracy": 0.3, "project_understanding": 0.25, "problem_solving": 0.2, "expression_logic": 0.15, "evidence_consistency": 0.1}` |  | `backend/app/config.py:103` |

## Settings 环境变量（`backend/.env`）

| 字段 | 环境变量 | 类型 | 必填 | 默认值 | 来源 |
| --- | --- | --- | :-: | --- | --- |
| `llm_api_key` | `LLM_API_KEY` | `str` | 是 | `必填（无默认值）` | `backend/app/config.py:123` |
| `llm_model` | `LLM_MODEL` | `str` | 是 | `必填（无默认值）` | `backend/app/config.py:124` |
| `llm_base_url` | `LLM_BASE_URL` | `str` | 是 | `必填（无默认值）` | `backend/app/config.py:125` |
| `tavily_api_key` | `TAVILY_API_KEY` | `str` | 是 | `必填（无默认值）` | `backend/app/config.py:126` |
| `jwt_secret` | `JWT_SECRET` | `str` | 是 | `必填（无默认值）` | `backend/app/config.py:129` |
| `app_encryption_key` | `APP_ENCRYPTION_KEY` | `str` | 是 | `必填（无默认值）` | `backend/app/config.py:132` |
| `registration_enabled` | `REGISTRATION_ENABLED` | `bool` | 否 | `false` | `backend/app/config.py:135` |
| `github_token` | `GITHUB_TOKEN` | `str` | 否 | `""` | `backend/app/config.py:138` |
| `http_proxy` | `HTTP_PROXY` | `str` | 否 | `""` | `backend/app/config.py:139` |
| `paddleocr_mcp_aistudio_access_token` | `PADDLEOCR_MCP_AISTUDIO_ACCESS_TOKEN` | `str` | 否 | `""` | `backend/app/config.py:141` |
| `database_url` | `DATABASE_URL` | `str` | 否 | `"mysql+pymysql://root:ia123456@127.0.0.1:3306/intervieweragent?charset=utf8mb4"` | `backend/app/config.py:143` |

.env.example 中声明的键：`APP_ENCRYPTION_KEY`, `DATABASE_URL`, `GITHUB_TOKEN`, `HTTP_PROXY`, `JWT_SECRET`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `PADDLEOCR_MCP_AISTUDIO_ACCESS_TOKEN`, `REGISTRATION_ENABLED`, `TAVILY_API_KEY`
