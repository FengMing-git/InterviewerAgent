# 数据契约（Pydantic 模型与 ORM 表）

> 本文件由 `backend/scripts/spec_gen.py` 从代码事实自动生成，请勿手工修改；修改事实源后运行 `uv run python backend/scripts/spec_gen.py` 重新生成。

- 来源：`backend/app/models/schemas.py`（Pydantic）与 `backend/app/models/orm.py`（SQLAlchemy）
- Pydantic 模型数：46；ORM 表数：3

## Pydantic 模型

### `RegisterRequest`

- 来源：`backend/app/models/schemas.py:26`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `username` | `str` | 是 | `必填` | _PydanticGeneralMetadata(pattern='^[A-Za-z0-9_]{4,32}$') | 4~32 位字母、数字或下划线 |
| `password` | `str` | 是 | `必填` | MinLen(min_length=8), MaxLen(max_length=64) | 8~64 位 |
| `display_name` | `str \| None` | 否 | `null` | MaxLen(max_length=64) |  |

### `LoginRequest`

- 来源：`backend/app/models/schemas.py:33`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `username` | `str` | 是 | `必填` | MinLen(min_length=1), MaxLen(max_length=32) |  |
| `password` | `str` | 是 | `必填` | MinLen(min_length=1), MaxLen(max_length=64) |  |

### `TokenResponse`

- 来源：`backend/app/models/schemas.py:38`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `token` | `str` | 是 | `必填` | — |  |
| `expires_in` | `int` | 是 | `必填` | — |  |

### `UserOut`

- 来源：`backend/app/models/schemas.py:46`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `username` | `str` | 是 | `必填` | — |  |
| `display_name` | `str \| None` | 否 | `null` | — |  |
| `target_position` | `str \| None` | 否 | `null` | — |  |
| `has_custom_llm` | `bool` | 否 | `false` | — |  |
| `llm_base_url` | `str \| None` | 否 | `null` | — |  |
| `llm_model` | `str \| None` | 否 | `null` | — |  |
| `quota_date` | `datetime.date \| None` | 否 | `null` | — |  |
| `quota_used` | `int` | 否 | `0` | — |  |
| `quota_remaining` | `int` | 否 | `0` | — |  |

### `LLMConfigUpdate`

- 来源：`backend/app/models/schemas.py:62`
- 说明：PUT /users/me/llm-config：用户自定义 OpenAI 兼容模型配置。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `base_url` | `str` | 是 | `必填` | MinLen(min_length=1), MaxLen(max_length=255) |  |
| `model` | `str` | 是 | `必填` | MinLen(min_length=1), MaxLen(max_length=128) |  |
| `api_key` | `str` | 是 | `必填` | MinLen(min_length=1), MaxLen(max_length=512) |  |

### `StopGenerationResponse`

- 来源：`backend/app/models/schemas.py:106`
- 说明：POST /interviews/{id}/stop：停止生成结果（幂等）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `status` | `str` | 是 | `必填` | — |  |
| `generating` | `bool` | 是 | `必填` | — |  |
| `stopped` | `bool` | 是 | `必填` | — |  |

### `UserProfileUpdate`

- 来源：`backend/app/models/schemas.py:115`
- 说明：PUT /users/me：个人资料更新（自定义模型配置走独立接口，P5）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `display_name` | `str \| None` | 否 | `null` | MaxLen(max_length=64) |  |
| `target_position` | `str \| None` | 否 | `null` | MaxLen(max_length=64) |  |

### `BasicInfo`

- 来源：`backend/app/models/schemas.py:125`
- 说明：basic{name, school, major, degree, grad_date(YYYY-MM)}。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `name` | `str \| None` | 否 | `null` | — |  |
| `school` | `str \| None` | 否 | `null` | — |  |
| `major` | `str \| None` | 否 | `null` | — |  |
| `degree` | `str \| None` | 否 | `null` | — |  |
| `grad_date` | `str \| None` | 否 | `null` | — | 毕业年月，保留原文精度 |

### `ResumeProject`

- 来源：`backend/app/models/schemas.py:140`
- 说明：画像中的项目条目；id 由代码统一重排为 P1..Pn（D2.related_project_id 引用）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `str` | 否 | `""` | — | 项目编号 P1..Pn（入库前由代码赋值） |
| `name` | `str` | 是 | `必填` | — |  |
| `role` | `str \| None` | 否 | `null` | — |  |
| `period` | `str \| None` | 否 | `null` | — |  |
| `tech_stack` | `list[str]` | 否 | `PydanticUndefined` | — |  |
| `description` | `str \| None` | 否 | `null` | — |  |
| `repo_url` | `str \| None` | 否 | `null` | — |  |

### `Award`

- 来源：`backend/app/models/schemas.py:167`
- 说明：awards[{name, level, date}]。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `name` | `str` | 是 | `必填` | — |  |
| `level` | `str \| None` | 否 | `null` | — |  |
| `date` | `str \| None` | 否 | `null` | — |  |

### `Internship`

- 来源：`backend/app/models/schemas.py:177`
- 说明：internships[]（SRS 未细化结构，按常见字段约定，均可空）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `company` | `str \| None` | 否 | `null` | — |  |
| `position` | `str \| None` | 否 | `null` | — |  |
| `period` | `str \| None` | 否 | `null` | — |  |
| `description` | `str \| None` | 否 | `null` | — |  |

### `ResumeProfile`

- 来源：`backend/app/models/schemas.py:188`
- 说明：D1 画像。所有字段可空：简历里没写就不编造。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `basic` | `BasicInfo` | 否 | `PydanticUndefined` | — |  |
| `skills` | `list[str]` | 否 | `PydanticUndefined` | — |  |
| `projects` | `list[app.models.schemas.ResumeProject]` | 否 | `PydanticUndefined` | — |  |
| `awards` | `list[app.models.schemas.Award]` | 否 | `PydanticUndefined` | — |  |
| `internships` | `list[app.models.schemas.Internship]` | 否 | `PydanticUndefined` | — |  |

### `RepoMeta`

- 来源：`backend/app/models/schemas.py:222`
- 说明：repo{url, stars, forks, language_ratio{}, last_commit_at}；数据全部来自 GitHub API。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `url` | `str` | 是 | `必填` | — |  |
| `stars` | `int \| None` | 否 | `null` | — |  |
| `forks` | `int \| None` | 否 | `null` | — |  |
| `language_ratio` | `dict[str, float] \| None` | 否 | `null` | — | 各语言占比（百分比，和≈100） |
| `last_commit_at` | `str \| None` | 否 | `null` | — | 最近一次提交时间 ISO8601 |

### `KeyModule`

- 来源：`backend/app/models/schemas.py:234`
- 说明：key_modules[]：核心模块（名称 / 路径 / 一句话职责）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `name` | `str` | 是 | `必填` | — |  |
| `path` | `str \| None` | 否 | `null` | — |  |
| `summary` | `str \| None` | 否 | `null` | — |  |

### `Finding`

- 来源：`backend/app/models/schemas.py:244`
- 说明：findings[]：可核验事实，面试提问的证据来源（F-001 命名空间，入库前统一编号）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `str` | 否 | `""` | — | 证据编号 F-001..（入库前由代码赋值） |
| `text` | `str` | 是 | `必填` | — |  |
| `source_url` | `str` | 是 | `必填` | — |  |

### `ProjectReport`

- 来源：`backend/app/models/schemas.py:254`
- 说明：D2 完整报告 = GitHub 元数据（代码填） + LLM 分析字段。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `repo` | `RepoMeta` | 是 | `必填` | — |  |
| `readme_summary` | `str \| None` | 否 | `null` | — |  |
| `tech_stack` | `list[str]` | 否 | `PydanticUndefined` | — |  |
| `key_modules` | `list[app.models.schemas.KeyModule]` | 否 | `PydanticUndefined` | — |  |
| `findings` | `list[app.models.schemas.Finding]` | 否 | `PydanticUndefined` | — |  |
| `related_project_id` | `str \| None` | 否 | `null` | — | 关联的 D1 项目 id（P1..） |

### `Evidence`

- 来源：`backend/app/models/schemas.py:272`
- 说明：evidence[{url, title, snippet}]；url 必须属于来源白名单（Plan §6.2）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `url` | `str` | 是 | `必填` | — |  |
| `title` | `str \| None` | 否 | `null` | — |  |
| `snippet` | `str \| None` | 否 | `null` | — |  |

### `VerificationItem`

- 来源：`backend/app/models/schemas.py:282`
- 说明：D3 单条核验结论。访问不到的来源归 unverifiable，原因写 note。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `str` | 否 | `""` | — | 证据编号 C-001..（入库前由代码赋值） |
| `claim` | `str` | 是 | `必填` | — |  |
| `status` | `Literal['verified', 'contradicted', 'suspicious', 'unverifiable']` | 是 | `必填` | — |  |
| `evidence` | `list[app.models.schemas.Evidence]` | 否 | `PydanticUndefined` | — |  |
| `note` | `str \| None` | 否 | `null` | — |  |
| `risk_level` | `Literal['low', 'medium', 'high']` | 否 | `"low"` | — |  |

### `Persona`

- 来源：`backend/app/models/schemas.py:298`
- 说明：D4：name/opening 由 LLM 生成；style/difficulty/position 由代码从 config 填充。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `name` | `str` | 是 | `必填` | — |  |
| `style` | `str` | 是 | `必填` | — |  |
| `difficulty` | `Literal[1, 2, 3]` | 否 | `2` | — |  |
| `position` | `str` | 是 | `必填` | — |  |
| `opening` | `str` | 是 | `必填` | — | 开场白，≤300 字纯文本 |

### `QuestionDirection`

- 来源：`backend/app/models/schemas.py:316`
- 说明：D5 单条提问方向；id 统一编号 Q-001..，运行时字段由状态机维护（P3）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `str` | 否 | `""` | — | 方向编号 Q-001..（入库前由代码赋值） |
| `stage` | `Literal[1, 2, 3, 4, 5]` | 是 | `必填` | — |  |
| `topic` | `str` | 是 | `必填` | — |  |
| `evidence_ids` | `list[str]` | 否 | `PydanticUndefined` | — | C-xxx / F-xxx |
| `priority` | `Literal[1, 2, 3]` | 否 | `2` | — |  |
| `state` | `Literal['pending', 'active', 'done']` | 否 | `"pending"` | — |  |
| `followups_used` | `int` | 否 | `0` | — |  |

### `RepoCandidate`

- 来源：`backend/app/models/schemas.py:336`
- 说明：仓库候选：url 统一为 https://github.com/<owner>/<repo>。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `url` | `str` | 是 | `必填` | — |  |
| `source` | `Literal['resume_regex', 'llm_profile', 'homepage_match', 'manual']` | 否 | `"resume_regex"` | — |  |
| `project_id` | `str \| None` | 否 | `null` | — | 主页匹配到的画像项目 id（P1..） |
| `project_name` | `str \| None` | 否 | `null` | — |  |
| `score` | `float \| None` | 否 | `null` | — | 主页匹配启发式得分（原型参考值） |
| `description` | `str \| None` | 否 | `null` | — |  |
| `language` | `str \| None` | 否 | `null` | — |  |
| `stars` | `int \| None` | 否 | `null` | — |  |

### `InterviewConfig`

- 来源：`backend/app/models/schemas.py:358`
- 说明：面试配置（SRS I4）：{style, difficulty, position}。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `style` | `Literal['严谨', '温和', '犀利']` | 否 | `"严谨"` | — |  |
| `difficulty` | `Literal[1, 2, 3]` | 否 | `2` | — |  |
| `position` | `str` | 否 | `"后端"` | MinLen(min_length=1), MaxLen(max_length=16) |  |

### `TaskFailure`

- 来源：`backend/app/models/schemas.py:366`
- 说明：当前失败任务最近一条失败说明（从 warnings 与任务状态派生）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `task` | `str` | 是 | `必填` | — | 失败任务：parse / analysis / research / init / report |
| `code` | `int \| None` | 否 | `null` | — |  |
| `message` | `str` | 是 | `必填` | — |  |
| `occurred_at` | `datetime.datetime \| None` | 否 | `null` | — | 失败记录时间；旧数据没有该字段时为空 |

### `StageProgress`

- 来源：`backend/app/models/schemas.py:377`
- 说明：单个面试阶段的方向状态计数（由 D5 提问方向派生）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `stage` | `int` | 是 | `必填` | Ge(ge=1), Le(le=5) |  |
| `pending` | `int` | 否 | `0` | Ge(ge=0) |  |
| `active` | `int` | 否 | `0` | Ge(ge=0) |  |
| `done` | `int` | 否 | `0` | Ge(ge=0) |  |

### `InterviewProgress`

- 来源：`backend/app/models/schemas.py:386`
- 说明：准备 / 面试进度视图；尚未生成提问方向时接口返回 null。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `active_direction_id` | `str \| None` | 否 | `null` | — |  |
| `stages` | `list[app.models.schemas.StageProgress]` | 否 | `PydanticUndefined` | — |  |

### `InterviewOverview`

- 来源：`backend/app/models/schemas.py:393`
- 说明：GET /interviews/overview：本人训练档案聚合统计（按需实时计算，不落库）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `total_count` | `int` | 是 | `必填` | Ge(ge=0) | 全部面试场次 |
| `completed_count` | `int` | 是 | `必填` | Ge(ge=0) | 已结束（finished）场次 |
| `scored_count` | `int` | 是 | `必填` | Ge(ge=0) | 已结束且已评分的场次 |
| `average_score` | `float \| None` | 否 | `null` | — | 全部已评分场次均分 |
| `recent_count` | `int` | 是 | `必填` | Ge(ge=0) | 最近 window_days 天内已结束场次 |
| `recent_scored_count` | `int` | 是 | `必填` | Ge(ge=0) | 最近窗口内已评分场次 |
| `recent_average_score` | `float \| None` | 否 | `null` | — | 最近窗口内均分 |
| `previous_scored_count` | `int` | 是 | `必填` | Ge(ge=0) | 上一个等长窗口内已评分场次 |
| `previous_average_score` | `float \| None` | 否 | `null` | — | 上一个等长窗口内均分 |
| `recent_score_change` | `float \| None` | 否 | `null` | — | 最近窗口均分减上一窗口均分；任一侧无评分样本时为空 |
| `total_answers` | `int` | 是 | `必填` | Ge(ge=0) | 本人全部候选人作答消息数 |
| `total_duration_s` | `int` | 是 | `必填` | Ge(ge=0) | 已结束面试的累计时长（秒） |
| `window_days` | `int` | 否 | `30` | Ge(ge=1) | 最近 / 上一统计窗口的天数 |

### `InterviewCreated`

- 来源：`backend/app/models/schemas.py:413`
- 说明：POST /interviews 202 响应。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `status` | `str` | 是 | `必填` | — |  |

### `InterviewSummary`

- 来源：`backend/app/models/schemas.py:420`
- 说明：GET /interviews 列表项（首页历史面试）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `status` | `str` | 是 | `必填` | — |  |
| `stage` | `int` | 是 | `必填` | — |  |
| `position` | `str \| None` | 否 | `null` | — |  |
| `total_score` | `float \| None` | 否 | `null` | — |  |
| `report_status` | `str \| None` | 否 | `null` | — | 评估报告任务状态 |
| `answer_count` | `int` | 否 | `0` | Ge(ge=0) | 候选人的有效作答消息数 |
| `duration_s` | `int \| None` | 否 | `null` | Ge(ge=0) | 面试时长（秒），未结束时为空 |
| `created_at` | `datetime` | 是 | `必填` | — |  |

### `InterviewDetail`

- 来源：`backend/app/models/schemas.py:436`
- 说明：GET /interviews/{id}：向导页轮询用（Plan §7）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `status` | `str` | 是 | `必填` | — |  |
| `stage` | `int` | 是 | `必填` | — |  |
| `parse_status` | `str` | 是 | `必填` | — |  |
| `analysis_status` | `str` | 是 | `必填` | — |  |
| `research_status` | `str` | 是 | `必填` | — |  |
| `init_status` | `str` | 是 | `必填` | — |  |
| `report_status` | `str` | 是 | `必填` | — |  |
| `generating` | `bool` | 是 | `必填` | — |  |
| `repo_urls` | `list[str] \| None` | 否 | `null` | — |  |
| `repo_candidates` | `list[app.models.schemas.RepoCandidate] \| None` | 否 | `null` | — |  |
| `homepage_urls` | `list[str] \| None` | 否 | `null` | — |  |
| `profile` | `app.models.schemas.ResumeProfile \| None` | 否 | `null` | — |  |
| `project_reports` | `list[app.models.schemas.ProjectReport] \| None` | 否 | `null` | — |  |
| `verification_items` | `list[app.models.schemas.VerificationItem] \| None` | 否 | `null` | — |  |
| `persona` | `app.models.schemas.Persona \| None` | 否 | `null` | — |  |
| `directions` | `list[app.models.schemas.QuestionDirection] \| None` | 否 | `null` | — |  |
| `config` | `app.models.schemas.InterviewConfig \| None` | 否 | `null` | — |  |
| `queue_position` | `int \| None` | 否 | `null` | — |  |
| `warnings` | `list[dict] \| None` | 否 | `null` | — |  |
| `latest_failure` | `app.models.schemas.TaskFailure \| None` | 否 | `null` | — | 当前失败任务中最近的一条失败说明；无失败任务时为空 |
| `progress` | `app.models.schemas.InterviewProgress \| None` | 否 | `null` | — | 由 D5 提问方向派生的阶段计数；未生成方向时为空 |
| `total_score` | `float \| None` | 否 | `null` | — |  |
| `created_at` | `datetime` | 是 | `必填` | — |  |
| `started_at` | `datetime.datetime \| None` | 否 | `null` | — |  |
| `ended_at` | `datetime.datetime \| None` | 否 | `null` | — |  |

### `ProfileConfirmRequest`

- 来源：`backend/app/models/schemas.py:473`
- 说明：PUT /interviews/{id}/profile：确认画像 + 面试配置（Plan §6.1 ②）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `profile` | `ResumeProfile` | 是 | `必填` | — |  |
| `config` | `InterviewConfig` | 是 | `必填` | — |  |

### `RepoProjectMatch`

- 来源：`backend/app/models/schemas.py:480`
- 说明：用户手动把候选仓库关联到画像项目（候选 >3 时的“自己匹配项目”）。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `url` | `str` | 是 | `必填` | — | 选中的 GitHub 仓库地址 |
| `project_id` | `str \| None` | 否 | `null` | — | 关联的画像项目 id（P1..Pn） |

### `RepoSelectionRequest`

- 来源：`backend/app/models/schemas.py:489`
- 说明：PUT /interviews/{id}/repos：用户补填/选择仓库并重新触发项目分析。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `repo_urls` | `list[str]` | 否 | `PydanticUndefined` | — | 1~3 个 GitHub 公开仓库地址 |
| `project_matches` | `list[app.models.schemas.RepoProjectMatch]` | 否 | `PydanticUndefined` | — | 可选：用户手动指定的 仓库↔画像项目 对应关系 |

### `RetryAccepted`

- 来源：`backend/app/models/schemas.py:499`
- 说明：POST /interviews/{id}/retry/{task} 202 响应。

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `task` | `str` | 是 | `必填` | — |  |
| `status` | `str` | 是 | `必填` | — |  |

### `AnswerRequest`

- 来源：`backend/app/models/schemas.py:507`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `content` | `str` | 是 | `必填` | MinLen(min_length=1), MaxLen(max_length=2000) |  |
| `client_msg_id` | `str` | 是 | `必填` | _PydanticGeneralMetadata(pattern='^[A-Za-z0-9_-]{1,64}$') |  |
| `answer_duration_s` | `int \| None` | 否 | `null` | Ge(ge=0), Le(le=2147483647) |  |

### `AnswerVerification`

- 来源：`backend/app/models/schemas.py:515`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `str` | 是 | `必填` | — |  |
| `status` | `Literal['verified', 'contradicted', 'suspicious', 'unverifiable']` | 是 | `必填` | — |  |
| `note` | `str` | 是 | `必填` | — |  |
| `evidence` | `list[app.models.schemas.Evidence]` | 否 | `PydanticUndefined` | — |  |

### `MessageOut`

- 来源：`backend/app/models/schemas.py:522`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `id` | `int` | 是 | `必填` | — |  |
| `seq` | `int` | 是 | `必填` | — |  |
| `client_msg_id` | `str \| None` | 是 | `必填` | — |  |
| `role` | `Literal['interviewer', 'candidate']` | 是 | `必填` | — |  |
| `stage` | `int \| None` | 是 | `必填` | — |  |
| `direction_id` | `str \| None` | 是 | `必填` | — |  |
| `content` | `str` | 是 | `必填` | — |  |
| `original_content` | `str \| None` | 是 | `必填` | — |  |
| `corrected` | `Literal['none', 'fixed', 'fallback']` | 是 | `必填` | — |  |
| `is_followup` | `bool` | 是 | `必填` | — |  |
| `evidence_ids` | `list[str] \| None` | 是 | `必填` | — |  |
| `verify_result` | `app.models.schemas.AnswerVerification \| None` | 是 | `必填` | — |  |
| `answer_duration_s` | `int \| None` | 是 | `必填` | — |  |
| `response_ms` | `int \| None` | 是 | `必填` | — |  |
| `created_at` | `datetime` | 是 | `必填` | — |  |

### `ReportReferences`

- 来源：`backend/app/models/schemas.py:545`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `message_ids` | `list[Annotated[int, Strict(strict=True)]]` | 是 | `必填` | — |  |
| `evidence_ids` | `list[str]` | 是 | `必填` | — |  |

### `DimensionDraft`

- 来源：`backend/app/models/schemas.py:552`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `message_ids` | `list[Annotated[int, Strict(strict=True)]]` | 是 | `必填` | — |  |
| `evidence_ids` | `list[str]` | 是 | `必填` | — |  |
| `key` | `str` | 是 | `必填` | — |  |
| `score` | `int` | 是 | `必填` | Ge(ge=0), Le(le=100), Strict(strict=True) |  |
| `comment` | `str` | 是 | `必填` | MinLen(min_length=1) |  |

### `StagePerformance`

- 来源：`backend/app/models/schemas.py:558`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `stage` | `int` | 是 | `必填` | Ge(ge=1), Le(le=5) |  |
| `comment` | `str` | 是 | `必填` | MinLen(min_length=1) |  |

### `ReportIssue`

- 来源：`backend/app/models/schemas.py:563`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `message_ids` | `list[Annotated[int, Strict(strict=True)]]` | 是 | `必填` | — |  |
| `evidence_ids` | `list[str]` | 是 | `必填` | — |  |
| `problem` | `str` | 是 | `必填` | MinLen(min_length=1) |  |

### `Improvement`

- 来源：`backend/app/models/schemas.py:567`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `problem` | `str` | 是 | `必填` | MinLen(min_length=1) |  |
| `action` | `str` | 是 | `必填` | MinLen(min_length=1) |  |
| `priority` | `Literal[1, 2, 3]` | 是 | `必填` | — | 1 最优先 |

### `ReportDraft`

- 来源：`backend/app/models/schemas.py:573`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `dimensions` | `list[app.models.schemas.DimensionDraft]` | 是 | `必填` | MaxLen(max_length=5) |  |
| `stage_performance` | `list[app.models.schemas.StagePerformance]` | 是 | `必填` | — |  |
| `issues` | `list[app.models.schemas.ReportIssue]` | 是 | `必填` | — |  |
| `improvement_plan` | `list[app.models.schemas.Improvement]` | 是 | `必填` | — |  |
| `summary` | `str` | 是 | `必填` | MinLen(min_length=1) |  |
| `insufficient_reason` | `str \| None` | 否 | `null` | MinLen(min_length=1) |  |

### `ReportDimension`

- 来源：`backend/app/models/schemas.py:593`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `message_ids` | `list[Annotated[int, Strict(strict=True)]]` | 是 | `必填` | — |  |
| `evidence_ids` | `list[str]` | 是 | `必填` | — |  |
| `key` | `str` | 是 | `必填` | — |  |
| `score` | `int` | 是 | `必填` | Ge(ge=0), Le(le=100), Strict(strict=True) |  |
| `comment` | `str` | 是 | `必填` | MinLen(min_length=1) |  |
| `label` | `str` | 是 | `必填` | — |  |
| `weight` | `float` | 是 | `必填` | — |  |

### `MessageCitation`

- 来源：`backend/app/models/schemas.py:598`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `kind` | `Literal['message']` | 否 | `"message"` | — |  |
| `id` | `int` | 是 | `必填` | — |  |
| `seq` | `int` | 是 | `必填` | — |  |
| `role` | `Literal['interviewer', 'candidate']` | 是 | `必填` | — |  |
| `text` | `str` | 是 | `必填` | — |  |
| `answer_duration_s` | `int \| None` | 是 | `必填` | — |  |

### `EvidenceCitation`

- 来源：`backend/app/models/schemas.py:607`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `kind` | `Literal['finding', 'verification', 'answer']` | 是 | `必填` | — |  |
| `id` | `str` | 是 | `必填` | — |  |
| `text` | `str` | 是 | `必填` | — |  |
| `status` | `Optional[Literal['verified', 'contradicted', 'suspicious', 'unverifiable']]` | 否 | `null` | — |  |
| `note` | `str \| None` | 否 | `null` | — |  |
| `sources` | `list[app.models.schemas.Evidence]` | 否 | `PydanticUndefined` | — |  |

### `InterviewReport`

- 来源：`backend/app/models/schemas.py:616`

| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |
| --- | --- | :-: | --- | --- | --- |
| `interview_id` | `int` | 是 | `必填` | — |  |
| `config` | `app.models.schemas.InterviewConfig \| None` | 是 | `必填` | — |  |
| `started_at` | `datetime.datetime \| None` | 是 | `必填` | — |  |
| `ended_at` | `datetime.datetime \| None` | 是 | `必填` | — |  |
| `duration_s` | `int \| None` | 是 | `必填` | — |  |
| `answer_count` | `int` | 是 | `必填` | — |  |
| `total_score` | `float \| None` | 否 | `null` | — |  |
| `dimensions` | `list[app.models.schemas.ReportDimension]` | 否 | `PydanticUndefined` | — |  |
| `stage_performance` | `list[app.models.schemas.StagePerformance]` | 否 | `PydanticUndefined` | — |  |
| `issues` | `list[app.models.schemas.ReportIssue]` | 否 | `PydanticUndefined` | — |  |
| `improvement_plan` | `list[app.models.schemas.Improvement]` | 否 | `PydanticUndefined` | — |  |
| `citations` | `list[app.models.schemas.MessageCitation \| app.models.schemas.EvidenceCitation]` | 否 | `PydanticUndefined` | — |  |
| `summary` | `str` | 是 | `必填` | — |  |
| `notice` | `str` | 否 | `"内容由 AI 生成，仅供训练参考"` | — |  |

## ORM 表

### `users`

- 来源：`backend/app/models/orm.py:48`

| 列 | 类型 | 可空 | 主键 | 唯一 | 默认 | 数据库默认 | 外键 |
| --- | --- | :-: | :-: | :-: | --- | --- | --- |
| `id` | `INTEGER` | 否 | 是 | 否 |  |  | — |
| `username` | `VARCHAR(32)` | 否 | 否 | 是 |  |  | — |
| `password_hash` | `VARCHAR(128)` | 否 | 否 | 否 |  |  | — |
| `display_name` | `VARCHAR(64)` | 是 | 否 | 否 |  |  | — |
| `target_position` | `VARCHAR(64)` | 是 | 否 | 否 |  |  | — |
| `llm_base_url` | `VARCHAR(255)` | 是 | 否 | 否 |  |  | — |
| `llm_model` | `VARCHAR(128)` | 是 | 否 | 否 |  |  | — |
| `llm_key_cipher` | `BLOB` | 是 | 否 | 否 |  |  | — |
| `llm_key_nonce` | `BLOB` | 是 | 否 | 否 |  |  | — |
| `quota_date` | `DATE` | 是 | 否 | 否 |  |  | — |
| `quota_used` | `INTEGER` | 否 | 否 | 否 | 0 | 0 | — |
| `created_at` | `DATETIME` | 否 | 否 | 否 | _now() | CURRENT_TIMESTAMP(3) | — |
| `updated_at` | `DATETIME` | 否 | 否 | 否 | _now() | CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) | — |

约束/索引：

- `UniqueConstraint(; username)`

### `interviews`

- 来源：`backend/app/models/orm.py:95`

| 列 | 类型 | 可空 | 主键 | 唯一 | 默认 | 数据库默认 | 外键 |
| --- | --- | :-: | :-: | :-: | --- | --- | --- |
| `id` | `INTEGER` | 否 | 是 | 否 |  |  | — |
| `user_id` | `INTEGER` | 否 | 否 | 否 |  |  | users.id |
| `status` | `VARCHAR(20)` | 否 | 否 | 否 | preparing | 'preparing' | — |
| `stage` | `INTEGER` | 否 | 否 | 否 | 1 | 1 | — |
| `parse_status` | `VARCHAR(10)` | 否 | 否 | 否 | pending | 'pending' | — |
| `analysis_status` | `VARCHAR(16)` | 否 | 否 | 否 | pending | 'pending' | — |
| `research_status` | `VARCHAR(10)` | 否 | 否 | 否 | pending | 'pending' | — |
| `init_status` | `VARCHAR(10)` | 否 | 否 | 否 | pending | 'pending' | — |
| `report_status` | `VARCHAR(10)` | 否 | 否 | 否 | pending | 'pending' | — |
| `resume_path` | `VARCHAR(255)` | 是 | 否 | 否 |  |  | — |
| `repo_urls` | `JSON` | 是 | 否 | 否 |  |  | — |
| `repo_candidates` | `JSON` | 是 | 否 | 否 |  |  | — |
| `homepage_urls` | `JSON` | 是 | 否 | 否 |  |  | — |
| `profile` | `JSON` | 是 | 否 | 否 |  |  | — |
| `project_reports` | `JSON` | 是 | 否 | 否 |  |  | — |
| `verification_items` | `JSON` | 是 | 否 | 否 |  |  | — |
| `persona` | `JSON` | 是 | 否 | 否 |  |  | — |
| `directions` | `JSON` | 是 | 否 | 否 |  |  | — |
| `config` | `JSON` | 是 | 否 | 否 |  |  | — |
| `report` | `JSON` | 是 | 否 | 否 |  |  | — |
| `total_score` | `NUMERIC(4, 1)` | 是 | 否 | 否 |  |  | — |
| `token_usage` | `JSON` | 是 | 否 | 否 |  |  | — |
| `generating` | `BOOLEAN` | 否 | 否 | 否 | False | 0 | — |
| `generation_id` | `INTEGER` | 否 | 否 | 否 | 0 | 0 | — |
| `uses_free_quota` | `BOOLEAN` | 否 | 否 | 否 | False | 0 | — |
| `warnings` | `JSON` | 是 | 否 | 否 |  |  | — |
| `created_at` | `DATETIME` | 否 | 否 | 否 | _now() | CURRENT_TIMESTAMP(3) | — |
| `started_at` | `DATETIME` | 是 | 否 | 否 |  |  | — |
| `ended_at` | `DATETIME` | 是 | 否 | 否 |  |  | — |
| `updated_at` | `DATETIME` | 否 | 否 | 否 | _now() | CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) | — |

### `messages`

- 来源：`backend/app/models/orm.py:183`

| 列 | 类型 | 可空 | 主键 | 唯一 | 默认 | 数据库默认 | 外键 |
| --- | --- | :-: | :-: | :-: | --- | --- | --- |
| `id` | `INTEGER` | 否 | 是 | 否 |  |  | — |
| `interview_id` | `INTEGER` | 否 | 否 | 否 |  |  | interviews.id |
| `seq` | `INTEGER` | 否 | 否 | 否 |  |  | — |
| `client_msg_id` | `VARCHAR(64)` | 是 | 否 | 否 |  |  | — |
| `role` | `VARCHAR(12)` | 否 | 否 | 否 |  |  | — |
| `stage` | `INTEGER` | 是 | 否 | 否 |  |  | — |
| `direction_id` | `VARCHAR(16)` | 是 | 否 | 否 |  |  | — |
| `content` | `TEXT` | 否 | 否 | 否 |  |  | — |
| `original_content` | `TEXT` | 是 | 否 | 否 |  |  | — |
| `corrected` | `VARCHAR(10)` | 否 | 否 | 否 | none | 'none' | — |
| `is_followup` | `BOOLEAN` | 否 | 否 | 否 | False | 0 | — |
| `evidence_ids` | `JSON` | 是 | 否 | 否 |  |  | — |
| `verify_result` | `JSON` | 是 | 否 | 否 |  |  | — |
| `answer_duration_s` | `INTEGER` | 是 | 否 | 否 |  |  | — |
| `response_ms` | `INTEGER` | 是 | 否 | 否 |  |  | — |
| `created_at` | `DATETIME` | 否 | 否 | 否 | _now() | CURRENT_TIMESTAMP(3) | — |

约束/索引：

- `UniqueConstraint(uq_message_client_msg_id; interview_id, client_msg_id)`
- `Index(ix_messages_interview_seq; interview_id, seq; unique=False)`
