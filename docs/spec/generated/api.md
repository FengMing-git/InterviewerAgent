# API 契约（由 OpenAPI 与路由事实生成）

> 本文件由 `backend/scripts/spec_gen.py` 从代码事实自动生成，请勿手工修改；修改事实源后运行 `uv run python backend/scripts/spec_gen.py` 重新生成。

- 来源：`backend/app/main.py` 的 `app.openapi()` + FastAPI 路由表（`InterviewerAgent API v0.1.0`，OpenAPI 3.1.0）
- 认证：`auth=是` 表示路由依赖链包含 `app.core.deps.get_current_user`
- 路由数：26

| 方法 | 路径 | 认证 | 成功码 | 请求/参数 | 响应模型 | 源码 |
| --- | --- | :-: | --- | --- | --- | --- |
| POST | `/api/v1/auth/login` | 否 | 200 | LoginRequest | TokenResponse | `backend/app/api/auth.py:68` |
| POST | `/api/v1/auth/register` | 否 | 201 | RegisterRequest | TokenResponse | `backend/app/api/auth.py:40` |
| GET | `/api/v1/auth/registration-status` | 否 | 200 | — | dict[str, boolean] | `backend/app/api/auth.py:28` |
| GET | `/api/v1/health` | 否 | 200 | — | dict[str, any] | `backend/app/api/health.py:18` |
| GET | `/api/v1/interviews` | 是 | 200 | — | list[InterviewSummary] | `backend/app/api/interviews.py:214` |
| POST | `/api/v1/interviews` | 是 | 202 | multipart/form-data: resume, repo_urls | InterviewCreated | `backend/app/api/interviews.py:74` |
| GET | `/api/v1/interviews/overview` | 是 | 200 | — | InterviewOverview | `backend/app/api/interviews.py:229` |
| DELETE | `/api/v1/interviews/{interview_id}` | 是 | 204 | path:interview_id | — | `backend/app/api/interviews.py:324` |
| GET | `/api/v1/interviews/{interview_id}` | 是 | 200 | path:interview_id | InterviewDetail | `backend/app/api/interviews.py:240` |
| POST | `/api/v1/interviews/{interview_id}/answers` | 是 | 200 | AnswerRequest；path:interview_id | SSE `text/event-stream`（事件见 `behavior.md`） | `backend/app/api/stream.py:143` |
| POST | `/api/v1/interviews/{interview_id}/cancel` | 是 | 200 | path:interview_id | StopGenerationResponse | `backend/app/api/stream.py:164` |
| POST | `/api/v1/interviews/{interview_id}/finish` | 是 | 200 | path:interview_id | InterviewCreated | `backend/app/api/stream.py:199` |
| GET | `/api/v1/interviews/{interview_id}/messages` | 是 | 200 | path:interview_id, query:after_seq?, query:stage?, query:evidence_id? | list[MessageOut] | `backend/app/api/stream.py:232` |
| PUT | `/api/v1/interviews/{interview_id}/profile` | 是 | 200 | ProfileConfirmRequest；path:interview_id | InterviewDetail | `backend/app/api/interviews.py:249` |
| GET | `/api/v1/interviews/{interview_id}/report` | 是 | 200 | path:interview_id | InterviewReport | `backend/app/api/reports.py:23` |
| GET | `/api/v1/interviews/{interview_id}/report.md` | 是 | 200 | path:interview_id | string | `backend/app/api/reports.py:29` |
| PUT | `/api/v1/interviews/{interview_id}/repos` | 是 | 202 | RepoSelectionRequest；path:interview_id | RetryAccepted | `backend/app/api/interviews.py:134` |
| POST | `/api/v1/interviews/{interview_id}/retry/{task}` | 是 | 202 | path:task, path:interview_id | RetryAccepted | `backend/app/api/interviews.py:283` |
| POST | `/api/v1/interviews/{interview_id}/skip` | 是 | 200 | path:interview_id | SSE `text/event-stream`（事件见 `behavior.md`） | `backend/app/api/stream.py:154` |
| POST | `/api/v1/interviews/{interview_id}/start` | 是 | 200 | path:interview_id | SSE `text/event-stream`（事件见 `behavior.md`） | `backend/app/api/stream.py:133` |
| POST | `/api/v1/interviews/{interview_id}/stop` | 是 | 200 | path:interview_id | StopGenerationResponse | `backend/app/api/stream.py:164` |
| POST | `/api/v1/interviews/{interview_id}/stop-generation` | 是 | 200 | path:interview_id | StopGenerationResponse | `backend/app/api/stream.py:164` |
| GET | `/api/v1/users/me` | 是 | 200 | — | UserOut | `backend/app/api/users.py:40` |
| PUT | `/api/v1/users/me` | 是 | 200 | UserProfileUpdate | UserOut | `backend/app/api/users.py:45` |
| DELETE | `/api/v1/users/me/llm-config` | 是 | 204 | — | — | `backend/app/api/users.py:81` |
| PUT | `/api/v1/users/me/llm-config` | 是 | 200 | LLMConfigUpdate | UserOut | `backend/app/api/users.py:61` |

## OpenAPI 路由明细

| 方法 | 路径 | 声明的响应码 | 路由函数 |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/login` | 200, 422 | `login` |
| POST | `/api/v1/auth/register` | 201, 422 | `register` |
| GET | `/api/v1/auth/registration-status` | 200 | `registration_status` |
| GET | `/api/v1/health` | 200 | `health` |
| GET | `/api/v1/interviews` | 200 | `list_interviews` |
| POST | `/api/v1/interviews` | 202, 422 | `create_interview` |
| GET | `/api/v1/interviews/overview` | 200 | `get_interview_overview` |
| DELETE | `/api/v1/interviews/{interview_id}` | 204, 422 | `delete_interview` |
| GET | `/api/v1/interviews/{interview_id}` | 200, 422 | `get_interview` |
| POST | `/api/v1/interviews/{interview_id}/answers` | 200, 422 | `answer` |
| POST | `/api/v1/interviews/{interview_id}/cancel` | 200, 422 | `stop_generation` |
| POST | `/api/v1/interviews/{interview_id}/finish` | 200, 422 | `finish` |
| GET | `/api/v1/interviews/{interview_id}/messages` | 200, 422 | `messages` |
| PUT | `/api/v1/interviews/{interview_id}/profile` | 200, 422 | `confirm_profile` |
| GET | `/api/v1/interviews/{interview_id}/report` | 200, 422 | `get_report` |
| GET | `/api/v1/interviews/{interview_id}/report.md` | 200, 422 | `download_report` |
| PUT | `/api/v1/interviews/{interview_id}/repos` | 202, 422 | `update_interview_repos` |
| POST | `/api/v1/interviews/{interview_id}/retry/{task}` | 202, 422 | `retry_interview_task` |
| POST | `/api/v1/interviews/{interview_id}/skip` | 200, 422 | `skip` |
| POST | `/api/v1/interviews/{interview_id}/start` | 200, 422 | `start` |
| POST | `/api/v1/interviews/{interview_id}/stop` | 200, 422 | `stop_generation` |
| POST | `/api/v1/interviews/{interview_id}/stop-generation` | 200, 422 | `stop_generation` |
| GET | `/api/v1/users/me` | 200 | `get_me` |
| PUT | `/api/v1/users/me` | 200, 422 | `update_me` |
| DELETE | `/api/v1/users/me/llm-config` | 204 | `delete_llm_config` |
| PUT | `/api/v1/users/me/llm-config` | 200, 422 | `update_llm_config` |

## OpenAPI components 模型

OpenAPI 自动导出的组件模型名（内部 Pydantic 模型见 `data.md`）：

`AnswerRequest`, `AnswerVerification`, `Award`, `BasicInfo`, `Body_create_interview_api_v1_interviews_post`, `Evidence`, `EvidenceCitation`, `Finding`, `HTTPValidationError`, `Improvement`, `Internship`, `InterviewConfig`, `InterviewCreated`, `InterviewDetail`, `InterviewOverview`, `InterviewProgress`, `InterviewReport`, `InterviewSummary`, `KeyModule`, `LLMConfigUpdate`, `LoginRequest`, `MessageCitation`, `MessageOut`, `Persona`, `ProfileConfirmRequest`, `ProjectReport`, `QuestionDirection`, `RegisterRequest`, `RepoCandidate`, `RepoMeta`, `RepoProjectMatch`, `RepoSelectionRequest`, `ReportDimension`, `ReportIssue`, `ResumeProfile`, `ResumeProject`, `RetryAccepted`, `StagePerformance`, `StageProgress`, `StopGenerationResponse`, `TaskFailure`, `TokenResponse`, `UserOut`, `UserProfileUpdate`, `ValidationError`, `VerificationItem`
