"""Pydantic 数据契约（Plan §5）。

P0：认证与个人资料；P1：D1 画像 / D2 项目分析报告与面试接口模型；
P2：D3 核验条目 / D4 人设 / D5 提问方向；P3 面试消息；P4 评估报告，
字段命名与 SRS 表 3-3-2 对齐。
"""

from __future__ import annotations

import ipaddress
from datetime import date, datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

from app.config import ANSWER_MAX_CHARS, SCORE_LABELS

# 用户名规则（SRS）：4~32 位，字母、数字、下划线
USERNAME_PATTERN = r"^[A-Za-z0-9_]{4,32}$"


# --------------------------------------------------------------------------- #
# 认证（api/auth.py）
# --------------------------------------------------------------------------- #
class RegisterRequest(BaseModel):
    username: str = Field(pattern=USERNAME_PATTERN, description="4~32 位字母、数字或下划线")
    # 密码规则 SRS 未细化，先按 8~64 定，注册页同款提示
    password: str = Field(min_length=8, max_length=64, description="8~64 位")
    display_name: str | None = Field(default=None, max_length=64)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=64)


class TokenResponse(BaseModel):
    token: str
    expires_in: int  # 秒


# --------------------------------------------------------------------------- #
# 用户（api/users.py）
# --------------------------------------------------------------------------- #
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str | None = None
    target_position: str | None = None
    has_custom_llm: bool = False
    # 只暴露非敏感配置状态；API Key 永不回传（包括脱敏片段）
    llm_base_url: str | None = None
    llm_model: str | None = None
    quota_date: date | None = None
    quota_used: int = 0
    quota_remaining: int = 0


class LLMConfigUpdate(BaseModel):
    """PUT /users/me/llm-config：用户自定义 OpenAI 兼容模型配置。

    API Key 只在请求内存中出现，加密后入库，响应/日志不返回。
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    base_url: str = Field(min_length=1, max_length=255)
    model: str = Field(min_length=1, max_length=128)
    api_key: str = Field(min_length=1, max_length=512)

    @field_validator("base_url")
    @classmethod
    def _validate_base_url(cls, value: str) -> str:
        try:
            parsed = urlsplit(value)
            host = parsed.hostname
            parsed.port  # 触发非法端口校验
        except ValueError as exc:
            raise ValueError("base_url 不是合法 URL") from exc
        if parsed.scheme.lower() != "https":
            raise ValueError("base_url 必须以 https:// 开头")
        if not host or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("base_url 只允许 https://<host>[:port][/path]，不得包含凭据、查询串或片段")
        host_l = host.lower().rstrip(".")
        if host_l == "localhost" or host_l.endswith(".local"):
            raise ValueError("base_url 不允许指向本机或内网域名")
        try:
            ip = ipaddress.ip_address(host_l)
        except ValueError:
            ip = None
        if ip is not None and not ip.is_global:
            raise ValueError("base_url 不允许指向回环/内网/保留地址")
        return value.rstrip("/")

    @field_validator("model", "api_key")
    @classmethod
    def _non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("不能为空")
        return value.strip()


class StopGenerationResponse(BaseModel):
    """POST /interviews/{id}/stop：停止生成结果（幂等）。"""

    id: int
    status: str
    generating: bool
    stopped: bool


class UserProfileUpdate(BaseModel):
    """PUT /users/me：个人资料更新（自定义模型配置走独立接口，P5）。"""

    display_name: str | None = Field(default=None, max_length=64)
    target_position: str | None = Field(default=None, max_length=64)


# --------------------------------------------------------------------------- #
# D1 简历结构化画像（SRS 表 3-3-2；每场 1 份，存 interviews.profile）
# --------------------------------------------------------------------------- #
class BasicInfo(BaseModel):
    """basic{name, school, major, degree, grad_date(YYYY-MM)}。

    原文只写到年份就保留年份；GPA、排名等原文精度由 LLM 原样保留在对应字段。
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = None
    school: str | None = None
    major: str | None = None
    degree: str | None = None
    grad_date: str | None = Field(default=None, description="毕业年月，保留原文精度")


class ResumeProject(BaseModel):
    """画像中的项目条目；id 由代码统一重排为 P1..Pn（D2.related_project_id 引用）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(default="", description="项目编号 P1..Pn（入库前由代码赋值）")
    name: str
    role: str | None = None
    period: str | None = None
    tech_stack: list[str] = Field(default_factory=list)
    description: str | None = None
    repo_url: str | None = None


    @field_validator("tech_stack", mode="before")
    @classmethod
    def _clean_tech_stack(cls, v: list[str] | None) -> list[str]:
        # LLM 有时会吐空串/重复项，统一清理
        if not v:
            return []
        seen: list[str] = []
        for item in v:
            if isinstance(item, str) and item.strip() and item.strip() not in seen:
                seen.append(item.strip())
        return seen


class Award(BaseModel):
    """awards[{name, level, date}]。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    level: str | None = None
    date: str | None = None


class Internship(BaseModel):
    """internships[]（SRS 未细化结构，按常见字段约定，均可空）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    company: str | None = None
    position: str | None = None
    period: str | None = None
    description: str | None = None


class ResumeProfile(BaseModel):
    """D1 画像。所有字段可空：简历里没写就不编造。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    basic: BasicInfo = Field(default_factory=BasicInfo)
    skills: list[str] = Field(default_factory=list)
    projects: list[ResumeProject] = Field(default_factory=list)
    awards: list[Award] = Field(default_factory=list)
    internships: list[Internship] = Field(default_factory=list)

    @field_validator("skills", mode="before")
    @classmethod
    def _clean_skills(cls, v: list[str] | None) -> list[str]:
        if not v:
            return []
        seen: list[str] = []
        for item in v:
            if isinstance(item, str) and item.strip() and item.strip() not in seen:
                seen.append(item.strip())
        return seen


def normalize_profile(profile: ResumeProfile) -> ResumeProfile:
    """入库前统一化：项目 id 重排为 P1..Pn（顺序保持），供 D2 / D5 引用。"""

    for index, project in enumerate(profile.projects, start=1):
        project.id = f"P{index}"
    return profile


# --------------------------------------------------------------------------- #
# D2 项目分析报告（每仓库 1 份，存 interviews.project_reports 列表）
# --------------------------------------------------------------------------- #
class RepoMeta(BaseModel):
    """repo{url, stars, forks, language_ratio{}, last_commit_at}；数据全部来自 GitHub API。"""

    url: str
    stars: int | None = None
    forks: int | None = None
    language_ratio: dict[str, float] | None = Field(
        default=None, description="各语言占比（百分比，和≈100）"
    )
    last_commit_at: str | None = Field(default=None, description="最近一次提交时间 ISO8601")


class KeyModule(BaseModel):
    """key_modules[]：核心模块（名称 / 路径 / 一句话职责）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    path: str | None = None
    summary: str | None = None


class Finding(BaseModel):
    """findings[]：可核验事实，面试提问的证据来源（F-001 命名空间，入库前统一编号）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(default="", description="证据编号 F-001..（入库前由代码赋值）")
    text: str
    source_url: str


class ProjectReport(BaseModel):
    """D2 完整报告 = GitHub 元数据（代码填） + LLM 分析字段。"""

    repo: RepoMeta
    readme_summary: str | None = None
    tech_stack: list[str] = Field(default_factory=list)
    key_modules: list[KeyModule] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    related_project_id: str | None = Field(default=None, description="关联的 D1 项目 id（P1..）")


# --------------------------------------------------------------------------- #
# D3 核验条目（存 interviews.verification_items 列表；id 入库前统一编号 C-001..）
# --------------------------------------------------------------------------- #
VerificationStatus = Literal["verified", "contradicted", "suspicious", "unverifiable"]
RiskLevel = Literal["low", "medium", "high"]


class Evidence(BaseModel):
    """evidence[{url, title, snippet}]；url 必须属于来源白名单（Plan §6.2）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    url: str
    title: str | None = None
    snippet: str | None = None


class VerificationItem(BaseModel):
    """D3 单条核验结论。访问不到的来源归 unverifiable，原因写 note。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(default="", description="证据编号 C-001..（入库前由代码赋值）")
    claim: str
    status: VerificationStatus
    evidence: list[Evidence] = Field(default_factory=list)
    note: str | None = None
    risk_level: RiskLevel = "low"


# --------------------------------------------------------------------------- #
# D4 面试官人设（存 interviews.persona）
# --------------------------------------------------------------------------- #
class Persona(BaseModel):
    """D4：name/opening 由 LLM 生成；style/difficulty/position 由代码从 config 填充。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    style: str
    difficulty: Literal[1, 2, 3] = 2
    position: str
    opening: str = Field(description="开场白，≤300 字纯文本")


# --------------------------------------------------------------------------- #
# D5 提问方向（存 interviews.directions 列表；含运行时字段，Plan §5）
# --------------------------------------------------------------------------- #
DirectionState = Literal["pending", "active", "done"]


class QuestionDirection(BaseModel):
    """D5 单条提问方向；id 统一编号 Q-001..，运行时字段由状态机维护（P3）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(default="", description="方向编号 Q-001..（入库前由代码赋值）")
    stage: Literal[1, 2, 3, 4, 5]
    topic: str
    evidence_ids: list[str] = Field(default_factory=list, description="C-xxx / F-xxx")
    priority: Literal[1, 2, 3] = 2
    state: DirectionState = "pending"
    followups_used: int = 0


# --------------------------------------------------------------------------- #
# 仓库候选（简历地址抽取 / GitHub 主页匹配）
# --------------------------------------------------------------------------- #
RepoSource = Literal["resume_regex", "llm_profile", "homepage_match", "manual"]


class RepoCandidate(BaseModel):
    """仓库候选：url 统一为 https://github.com/<owner>/<repo>。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    url: str
    source: RepoSource = "resume_regex"
    project_id: str | None = Field(default=None, description="主页匹配到的画像项目 id（P1..）")
    project_name: str | None = None
    score: float | None = Field(default=None, description="主页匹配启发式得分（原型参考值）")
    description: str | None = None
    language: str | None = None
    stars: int | None = None


# --------------------------------------------------------------------------- #
# 面试接口（api/interviews.py）
# --------------------------------------------------------------------------- #
# SRS I4：人设风格为枚举；难度 1~3 整数；岗位如 后端/前端/算法
INTERVIEW_STYLES: tuple[str, ...] = ("严谨", "温和", "犀利")


class InterviewConfig(BaseModel):
    """面试配置（SRS I4）：{style, difficulty, position}。"""

    style: Literal["严谨", "温和", "犀利"] = "严谨"
    difficulty: Literal[1, 2, 3] = 2
    position: str = Field(default="后端", min_length=1, max_length=16)


class TaskFailure(BaseModel):
    """当前失败任务最近一条失败说明（从 warnings 与任务状态派生）。"""

    task: str = Field(description="失败任务：parse / analysis / research / init / report")
    code: int | None = None
    message: str
    occurred_at: datetime | None = Field(
        default=None, description="失败记录时间；旧数据没有该字段时为空"
    )


class StageProgress(BaseModel):
    """单个面试阶段的方向状态计数（由 D5 提问方向派生）。"""

    stage: int = Field(ge=1, le=5)
    pending: int = Field(default=0, ge=0)
    active: int = Field(default=0, ge=0)
    done: int = Field(default=0, ge=0)


class InterviewProgress(BaseModel):
    """准备 / 面试进度视图；尚未生成提问方向时接口返回 null。"""

    active_direction_id: str | None = None
    stages: list[StageProgress] = Field(default_factory=list)


class InterviewOverview(BaseModel):
    """GET /interviews/overview：本人训练档案聚合统计（按需实时计算，不落库）。"""

    total_count: int = Field(ge=0, description="全部面试场次")
    completed_count: int = Field(ge=0, description="已结束（finished）场次")
    scored_count: int = Field(ge=0, description="已结束且已评分的场次")
    average_score: float | None = Field(default=None, description="全部已评分场次均分")
    recent_count: int = Field(ge=0, description="最近 window_days 天内已结束场次")
    recent_scored_count: int = Field(ge=0, description="最近窗口内已评分场次")
    recent_average_score: float | None = Field(default=None, description="最近窗口内均分")
    previous_scored_count: int = Field(ge=0, description="上一个等长窗口内已评分场次")
    previous_average_score: float | None = Field(default=None, description="上一个等长窗口内均分")
    recent_score_change: float | None = Field(
        default=None, description="最近窗口均分减上一窗口均分；任一侧无评分样本时为空"
    )
    total_answers: int = Field(ge=0, description="本人全部候选人作答消息数")
    total_duration_s: int = Field(ge=0, description="已结束面试的累计时长（秒）")
    window_days: int = Field(default=30, ge=1, description="最近 / 上一统计窗口的天数")


class InterviewCreated(BaseModel):
    """POST /interviews 202 响应。"""

    id: int
    status: str


class InterviewSummary(BaseModel):
    """GET /interviews 列表项（首页历史面试）。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    stage: int
    position: str | None = None
    total_score: float | None = None
    report_status: str | None = Field(default=None, description="评估报告任务状态")
    answer_count: int = Field(default=0, ge=0, description="候选人的有效作答消息数")
    duration_s: int | None = Field(default=None, ge=0, description="面试时长（秒），未结束时为空")
    created_at: datetime


class InterviewDetail(BaseModel):
    """GET /interviews/{id}：向导页轮询用（Plan §7）。"""

    id: int
    status: str
    stage: int
    # 五个后台任务状态：pending / running / done / partial / failed
    parse_status: str
    analysis_status: str
    research_status: str
    init_status: str
    report_status: str
    generating: bool

    repo_urls: list[str] | None = None
    repo_candidates: list[RepoCandidate] | None = None
    homepage_urls: list[str] | None = None
    profile: ResumeProfile | None = None
    project_reports: list[ProjectReport] | None = None
    verification_items: list[VerificationItem] | None = None  # D3
    persona: Persona | None = None  # D4
    directions: list[QuestionDirection] | None = None  # D5（含运行时字段）
    config: InterviewConfig | None = None
    queue_position: int | None = None
    warnings: list[dict] | None = None
    latest_failure: TaskFailure | None = Field(
        default=None, description="当前失败任务中最近的一条失败说明；无失败任务时为空"
    )
    progress: InterviewProgress | None = Field(
        default=None, description="由 D5 提问方向派生的阶段计数；未生成方向时为空"
    )
    total_score: float | None = None
    created_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None


class ProfileConfirmRequest(BaseModel):
    """PUT /interviews/{id}/profile：确认画像 + 面试配置（Plan §6.1 ②）。"""

    profile: ResumeProfile
    config: InterviewConfig


class RepoProjectMatch(BaseModel):
    """用户手动把候选仓库关联到画像项目（候选 >3 时的“自己匹配项目”）。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    url: str = Field(description="选中的 GitHub 仓库地址")
    project_id: str | None = Field(default=None, description="关联的画像项目 id（P1..Pn）")


class RepoSelectionRequest(BaseModel):
    """PUT /interviews/{id}/repos：用户补填/选择仓库并重新触发项目分析。"""

    repo_urls: list[str] = Field(default_factory=list, description="1~3 个 GitHub 公开仓库地址")
    project_matches: list[RepoProjectMatch] = Field(
        default_factory=list,
        description="可选：用户手动指定的 仓库↔画像项目 对应关系",
    )


class RetryAccepted(BaseModel):
    """POST /interviews/{id}/retry/{task} 202 响应。"""

    id: int
    task: str
    status: str


class AnswerRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=ANSWER_MAX_CHARS)
    client_msg_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    answer_duration_s: int | None = Field(default=None, ge=0, le=2_147_483_647)


class AnswerVerification(BaseModel):
    id: str
    status: VerificationStatus
    note: str
    evidence: list[Evidence] = Field(default_factory=list)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    seq: int
    client_msg_id: str | None
    role: Literal["interviewer", "candidate"]
    stage: int | None
    direction_id: str | None
    content: str
    original_content: str | None
    corrected: Literal["none", "fixed", "fallback"]
    is_followup: bool
    evidence_ids: list[str] | None
    verify_result: AnswerVerification | None
    answer_duration_s: int | None
    response_ms: int | None
    created_at: datetime


# --------------------------------------------------------------------------- #
# P4 评估报告。模型只能提交评分、评语和 ID，不能决定总分、原文或来源。
# --------------------------------------------------------------------------- #
class ReportReferences(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message_ids: list[StrictInt]
    evidence_ids: list[str]


class DimensionDraft(ReportReferences):
    key: str
    score: StrictInt = Field(ge=0, le=100)
    comment: str = Field(min_length=1)


class StagePerformance(BaseModel):
    stage: int = Field(ge=1, le=5)
    comment: str = Field(min_length=1)


class ReportIssue(ReportReferences):
    problem: str = Field(min_length=1)


class Improvement(BaseModel):
    problem: str = Field(min_length=1)
    action: str = Field(min_length=1)
    priority: Literal[1, 2, 3] = Field(description="1 最优先")


class ReportDraft(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    dimensions: list[DimensionDraft] = Field(max_length=5)
    stage_performance: list[StagePerformance]
    issues: list[ReportIssue]
    improvement_plan: list[Improvement]
    summary: str = Field(min_length=1)
    insufficient_reason: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def check_dimensions(self) -> ReportDraft:
        if self.insufficient_reason:
            if self.dimensions:
                raise ValueError("材料不足时不能给分")
        elif {d.key for d in self.dimensions} != set(SCORE_LABELS):
            raise ValueError(f"五个评分维度必须各出现一次：{', '.join(SCORE_LABELS)}")
        return self


class ReportDimension(DimensionDraft):
    label: str
    weight: float


class MessageCitation(BaseModel):
    kind: Literal["message"] = "message"
    id: int
    seq: int
    role: Literal["interviewer", "candidate"]
    text: str
    answer_duration_s: int | None


class EvidenceCitation(BaseModel):
    kind: Literal["finding", "verification", "answer"]
    id: str
    text: str
    status: VerificationStatus | None = None
    note: str | None = None
    sources: list[Evidence] = Field(default_factory=list)


class InterviewReport(BaseModel):
    interview_id: int
    config: InterviewConfig | None
    started_at: datetime | None
    ended_at: datetime | None
    duration_s: int | None
    answer_count: int
    total_score: float | None = None  # 未形成有效评价，不是零分
    dimensions: list[ReportDimension] = Field(default_factory=list)
    stage_performance: list[StagePerformance] = Field(default_factory=list)
    issues: list[ReportIssue] = Field(default_factory=list)
    improvement_plan: list[Improvement] = Field(default_factory=list)
    citations: list[MessageCitation | EvidenceCitation] = Field(default_factory=list)
    summary: str
    notice: str = "内容由 AI 生成，仅供训练参考"
