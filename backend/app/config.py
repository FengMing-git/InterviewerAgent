"""全局配置出口（设计方案 §2「配置外置」）。

两类东西分开放，别混：

  * 因机器/环境而异、缺了就跑不起来的 → Settings 字段，从 backend/.env 读。
    **必填项不给默认值**：缺了在启动那一刻就抛 ValidationError 并点名缺哪个，
    而不是"跑起来看着正常、几分钟后第一次调 LLM 才失败"。
  * 调参用的数值（超时、轮数上限等）→ 本模块的普通常量，不暴露成环境变量。
    课设阶段要改直接改代码，省掉 .env 模板里一堆说明和"留空还是默认值"的歧义。

字段名小写 → 环境变量大写（例：llm_api_key ← LLM_API_KEY），对应 backend/.env.example。
.env 路径固定在 backend/.env（按 __file__ 推算，与运行目录无关），
因此无论从仓库根还是 backend/ 启动，读到的都是同一份配置。
取值优先级：真实环境变量 > .env 文件 > 字段默认值（pydantic-settings 内置）。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 目录（config.py → app/ → backend/）
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

# --------------------------------------------------------------------------- #
# 调参常量（不进 .env，改这里即可）
# --------------------------------------------------------------------------- #

# 上传白名单与大小上限（§3.1）
ALLOWED_EXTENSIONS: tuple[str, ...] = (".pdf", ".docx", ".txt", ".md")
UPLOAD_MAX_BYTES = 10 * 1024 * 1024

LLM_TIMEOUT = 120.0  # 单次生成硬超时（秒）
LLM_MAX_RETRIES = 2  # 调用失败重试次数
HTTP_TIMEOUT = 10.0  # 外部 HTTP 单请求超时（秒），GitHub / 网页抓取
RESEARCH_TIMEOUT = 120.0  # 联网核实整体硬超时（秒）→ 以已得证据落库，置 partial
# ReAct 外部检索调用次数上限（防失控）。只计 github_* / web_search / web_fetch；
# save_verification_item 是本地写入不消耗外部配额，不计入（否则 10~20 条目标不可达）
RESEARCH_MAX_TOOL_CALLS = 12
SQL_ECHO = False  # 打印 SQLAlchemy 生成的 SQL（排查建表/慢查询时改 True）

# ── 安全与业务规则（Plan §9）──────────────────────────────────────────────
JWT_EXPIRE_HOURS = 24  # 登录 JWT 有效期（小时）
FREE_INTERVIEWS_PER_DAY = 4  # 无自定义模型的用户每日免费面试场数
MAX_ACTIVE_SESSIONS = 10  # 同时进行的面试会话上限（超出则排队）
RESUME_RETENTION_DAYS = 30  # 简历原件保留天数，到期删除并清空 resume_path
CLEANUP_INTERVAL_SECONDS = 6 * 3600  # 简历清理定时任务间隔（秒）；启动时也会执行一次
MAX_REPOS = 3  # 单场面试最多绑定的公开仓库数
REPO_ANALYSIS_MAX_WORKERS = 3  # 项目分析并发线程数上限（与 MAX_REPOS 对齐）
HOMEPAGE_CANDIDATES_MAX = 20  # 主页列出仓库后保留的候选上限（供用户确认/选择）
HOMEPAGE_MATCH_MIN_SCORE = 0.10  # 原型主页匹配置信阈值（是否自动绑定待产品确认）
MAX_TURNS = 30  # 面试总轮数上限，达到后强制进入第 5 阶段收尾
MAX_FOLLOWUPS = {1: 0, 2: 1, 3: 2}  # 按难度档位（1-3）的每个方向追问次数上限
ANSWER_MAX_CHARS = 2000  # 候选人单条回答长度上限（字）
QUESTION_MAX_CHARS = 300  # 面试官单条提问长度上限（字）
ANSWER_VERIFY_MAX_TOOL_CALLS = 3  # 面试中核实（单轮）工具调用上限
ANSWER_VERIFY_TIMEOUT = 10.0  # 面试中核实整体时限（秒）
ZOMBIE_TASK_MINUTES = 5  # 后台任务僵死判定阈值（分钟），启动时复位

# ── P5 应用层限流（单进程内存滑动窗口；阈值按客户端 IP / 用户隔离）──────────
RATE_LIMIT_WINDOW_SECONDS = 60  # 默认统计窗口（秒）
RATE_LIMIT_LOGIN_PER_IP = 10  # 登录：每 IP 每窗口最多尝试次数
RATE_LIMIT_REGISTER_PER_IP = 5  # 注册：每 IP 每窗口最多尝试次数
RATE_LIMIT_CREATE_INTERVIEW_PER_USER = 10  # 新建面试（上传+后台解析）
RATE_LIMIT_LLM_ROUND_PER_USER = 30  # 开始/回答/跳过等触发单轮 LLM 的请求
RATE_LIMIT_REPORT_RETRY_PER_USER = 10  # 报告重试/补派发请求
RATE_LIMIT_LLM_CONFIG_PER_USER = 20  # 自定义模型配置写入/删除

# ── P2 核验与初始化（Plan §6.1 ② / §6.2）────────────────────────────────
VERIFICATION_ITEMS_MAX = 20  # D3 核验条目最多保留条数
VERIFICATION_ITEMS_TARGET = 10  # 提示词中的条目数量目标下限（目标 10~20 条）
SEARCH_MAX_RESULTS = 5  # Tavily 单次搜索返回结果数
WEB_FETCH_MAX_BYTES = 512 * 1024  # 网页抓取下载字节上限
WEB_FETCH_MAX_CHARS = 6000  # 网页正文送入 LLM 的字符上限
WEB_FETCH_MAX_REDIRECTS = 5  # 网页抓取重定向跳数上限（每跳都重新做内网校验）
DIRECTIONS_STAGE2_MAX = 4  # 第 2 阶段（项目深挖）提问方向数上限
DIRECTIONS_STAGE3_MAX = 3  # 第 3 阶段（原理追问）提问方向数上限
DIRECTIONS_STAGE4_MAX = 4  # 第 4 阶段（挑战提问）提问方向数上限

# ── P1 解析流水线裁剪参数（防止提示词/上下文爆掉）──────────────────────
RESUME_TEXT_MAX_CHARS = 12000  # 简历原文送入 LLM 的字符上限（超出截断）
OCR_MAX_PAGES = 10  # 云端 OCR 最多上传前 10 页，限制成本与处理时间
OCR_TIMEOUT = 180.0  # MCP 启动、识别及关闭的整体超时（秒）
PADDLEOCR_MODEL = "PaddleOCR-VL-1.6"
README_MAX_CHARS = 8000  # README 送入 LLM 的字符上限
FILE_CONTENT_MAX_CHARS = 6000  # 单个关键文件送入 LLM 的字符上限
TREE_MAX_ENTRIES = 500  # 目录树送入 LLM 的条目上限（超出按路径排序截断）
KEY_FILES_MAX = 5  # 每个仓库挑选的关键文件数上限（Plan §6.1）
FINDINGS_PER_REPO_MAX = 10  # 每个仓库 D2 findings 条数上限
GITHUB_README_MAX_BYTES = 256 * 1024  # README 超过此大小时只摘要文件头
GITHUB_FILE_MAX_BYTES = 512 * 1024  # 关键文件超过此大小时跳过不读
# SRS 表 3-2-1：显示顺序和权重；生成时校验并随报告保存快照。
SCORE_LABELS = {
    "technical_accuracy": "技术准确性",
    "project_understanding": "项目理解",
    "problem_solving": "问题解决",
    "expression_logic": "表达逻辑",
    "evidence_consistency": "证据一致性",
}
SCORE_WEIGHTS = {
    "technical_accuracy": 0.30,
    "project_understanding": 0.25,
    "problem_solving": 0.20,
    "expression_logic": 0.15,
    "evidence_consistency": 0.10,
}


class Settings(BaseSettings):
    """必填项无默认值：缺任意一项，import 时就报错点名，启动即失败。"""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,  # 从 .env 文件读（路径按 __file__ 算，与运行目录无关）
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # 系统里其它环境变量不干扰
    )

    # ── 必填（缺一不可，字段名大写即环境变量名）────────────────────────────
    llm_api_key: str
    llm_model: str
    llm_base_url: str
    tavily_api_key: str

    # ── 安全（P0 骨架起必填，缺了启动即报错）────────────────────────────────
    jwt_secret: str  # JWT 签名密钥：openssl rand -hex 32 或 secrets.token_hex(32)
    # 32 字节密钥的 base64（AES-256-GCM 用，加密用户自定义 API Key）
    # 生成：uv run python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"
    app_encryption_key: str

    # 闭测默认关闭公开注册，不影响已有账号登录。
    registration_enabled: bool = False

    # ── 可选（缺失属于"优雅降级"，不是配置错误）────────────────────────────
    github_token: str = ""  # 不填则 GitHub 限流 60 次/h（§8 风险 1）
    http_proxy: str = ""
    # 仅扫描件 OCR 需要；沿用 MCP 比较脚本的环境变量名
    paddleocr_mcp_aistudio_access_token: str = ""
    # 默认值 = README 里那条 docker 起库命令，改过端口/密码才需要覆盖
    database_url: str = (
        "mysql+pymysql://root:ia123456@127.0.0.1:3306/intervieweragent?charset=utf8mb4"
    )

    # ── 派生路径 ───────────────────────────────────────────────────────────
    @property
    def upload_dir(self) -> Path:
        """uploads/：简历原件落盘处（uuid 命名，§4 隐私处理）"""
        return BACKEND_DIR / "uploads"

    @property
    def static_dir(self) -> Path:
        """static/：Next.js 静态导出产物，发布期由 FastAPI 托管（§1.2）"""
        return BACKEND_DIR / "static"

    @property
    def proxy_url(self) -> str | None:
        """httpx 要的是 None（直连）而不是空串，统一从这里取"""
        return self.http_proxy or None


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()