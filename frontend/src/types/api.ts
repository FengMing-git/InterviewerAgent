/**
 * 与后端 backend/app/models/schemas.py 保持一致的数据契约（手工同步）。
 * 后端错误统一格式：{ code: number, message: string, detail?: unknown }
 */

// --------------------------------------------------------------------------- //
// 面试准备流程（P1：D1/D2；P2：D3 核验条目 / D4 人设 / D5 提问方向）
// --------------------------------------------------------------------------- //

export type TaskStatus = "pending" | "running" | "done" | "partial" | "failed" | "needs_repos";

export type InterviewStatus =
  | "preparing"
  | "awaiting_confirm"
  | "initializing"
  | "ready"
  | "queued"
  | "running"
  | "finished"
  | "aborted";

export interface BasicInfo {
  name?: string | null;
  school?: string | null;
  major?: string | null;
  degree?: string | null;
  /** 毕业年月，保留原文精度（YYYY-MM 或年份） */
  grad_date?: string | null;
}

export interface ResumeProject {
  id: string;
  name: string;
  role?: string | null;
  period?: string | null;
  tech_stack: string[];
  description?: string | null;
  repo_url?: string | null;
}

export interface Award {
  name: string;
  level?: string | null;
  date?: string | null;
}

export interface Internship {
  company?: string | null;
  position?: string | null;
  period?: string | null;
  description?: string | null;
}

/** D1 简历结构化画像 */
export interface ResumeProfile {
  basic: BasicInfo;
  skills: string[];
  projects: ResumeProject[];
  awards: Award[];
  internships: Internship[];
}

export interface RepoMeta {
  url: string;
  stars?: number | null;
  forks?: number | null;
  /** 各语言占比（百分比，和≈100） */
  language_ratio?: Record<string, number> | null;
  last_commit_at?: string | null;
}

export interface KeyModule {
  name: string;
  path?: string | null;
  summary?: string | null;
}

export interface Finding {
  /** 证据编号 F-001..（后端统一重排） */
  id: string;
  text: string;
  source_url: string;
}

/** D2 项目分析报告（每仓库 1 份） */
export interface ProjectReport {
  repo: RepoMeta;
  readme_summary?: string | null;
  tech_stack: string[];
  key_modules: KeyModule[];
  findings: Finding[];
  related_project_id?: string | null;
}

export type RepoSource = "resume_regex" | "llm_profile" | "homepage_match" | "manual";

/** 仓库候选（简历地址抽取 / GitHub 主页匹配 / 手工补填） */
export interface RepoCandidate {
  url: string;
  source: RepoSource;
  project_id?: string | null;
  project_name?: string | null;
  score?: number | null;
  description?: string | null;
  language?: string | null;
  stars?: number | null;
}

export interface InterviewConfig {
  style: "严谨" | "温和" | "犀利";
  difficulty: 1 | 2 | 3;
  position: string;
}

// --------------------------------------------------------------------------- //
// D3 核验条目 / D4 人设 / D5 提问方向（P2）
// --------------------------------------------------------------------------- //

export type VerificationStatus = "verified" | "contradicted" | "suspicious" | "unverifiable";
export type RiskLevel = "low" | "medium" | "high";

export interface Evidence {
  url: string;
  title?: string | null;
  snippet?: string | null;
}

/** D3 单条核验结论（id 为 C-001..） */
export interface VerificationItem {
  id: string;
  claim: string;
  status: VerificationStatus;
  evidence: Evidence[];
  note?: string | null;
  risk_level: RiskLevel;
}

/** D4 面试官人设 */
export interface Persona {
  name: string;
  style: string;
  difficulty: 1 | 2 | 3;
  position: string;
  opening: string;
}

export type DirectionState = "pending" | "active" | "done";

/** D5 提问方向（id 为 Q-001..，含运行时字段） */
export interface QuestionDirection {
  id: string;
  stage: 1 | 2 | 3 | 4 | 5;
  topic: string;
  evidence_ids: string[];
  priority: 1 | 2 | 3;
  state: DirectionState;
  followups_used: number;
}

export interface WarningItem {
  task: string;
  message: string;
  code?: number;
  repo?: string;
}

export interface TaskFailure {
  /** 失败任务：parse / analysis / research / init / report */
  task: string;
  code: number | null;
  message: string;
  /** 失败记录时间；旧数据可能为空 */
  occurred_at: string | null;
}

export interface StageProgress {
  stage: number;
  pending: number;
  active: number;
  done: number;
}

export interface InterviewProgress {
  active_direction_id: string | null;
  stages: StageProgress[];
}

/** GET /interviews/overview：本人训练档案聚合统计（实时计算，不落库） */
export interface InterviewOverview {
  total_count: number;
  completed_count: number;
  scored_count: number;
  average_score: number | null;
  recent_count: number;
  recent_scored_count: number;
  recent_average_score: number | null;
  previous_scored_count: number;
  previous_average_score: number | null;
  recent_score_change: number | null;
  total_answers: number;
  total_duration_s: number;
  window_days: number;
}

export interface InterviewSummary {
  id: number;
  status: InterviewStatus;
  stage: number;
  position?: string | null;
  total_score?: number | null;
  report_status?: string | null;
  answer_count: number;
  duration_s: number | null;
  created_at: string;
}

export interface InterviewDetail {
  id: number;
  status: InterviewStatus;
  stage: number;
  parse_status: TaskStatus;
  analysis_status: TaskStatus;
  research_status: TaskStatus;
  init_status: TaskStatus;
  report_status: TaskStatus;
  generating: boolean;
  repo_urls: string[] | null;
  repo_candidates: RepoCandidate[] | null;
  homepage_urls: string[] | null;
  profile: ResumeProfile | null;
  project_reports: ProjectReport[] | null;
  verification_items: VerificationItem[] | null;
  persona: Persona | null;
  directions: QuestionDirection[] | null;
  config: InterviewConfig | null;
  queue_position: number | null;
  warnings: WarningItem[] | null;
  latest_failure: TaskFailure | null;
  progress: InterviewProgress | null;
  total_score?: number | null;
  created_at: string;
  started_at: string | null;
  ended_at: string | null;
}

export interface InterviewCreated {
  id: number;
  status: InterviewStatus;
}

export interface ProfileConfirmRequest {
  profile: ResumeProfile;
  config: InterviewConfig;
}

export interface RetryAccepted {
  id: number;
  task: string;
  status: InterviewStatus;
}

export interface RepoProjectMatch {
  url: string;
  project_id?: string | null;
}

export interface RepoSelectionRequest {
  repo_urls: string[];
  project_matches?: RepoProjectMatch[];
}

export interface AnswerRequest {
  content: string;
  client_msg_id: string;
  answer_duration_s?: number;
}

export interface AnswerVerification {
  id: string;
  status: VerificationStatus;
  note: string;
  evidence: Evidence[];
}

export interface InterviewMessage {
  id: number;
  seq: number;
  client_msg_id: string | null;
  role: "interviewer" | "candidate";
  stage: number | null;
  direction_id: string | null;
  content: string;
  original_content: string | null;
  corrected: "none" | "fixed" | "fallback";
  is_followup: boolean;
  evidence_ids: string[] | null;
  verify_result: AnswerVerification | null;
  answer_duration_s: number | null;
  response_ms: number | null;
  created_at: string;
}

export interface ReportReferences {
  message_ids: number[];
  evidence_ids: string[];
}

export interface ReportDimension extends ReportReferences {
  key: string;
  label: string;
  weight: number;
  score: number;
  comment: string;
}

export interface MessageCitation {
  kind: "message";
  id: number;
  seq: number;
  role: InterviewMessage["role"];
  text: string;
  answer_duration_s: number | null;
}

export interface EvidenceCitation {
  kind: "finding" | "verification" | "answer";
  id: string;
  text: string;
  status?: VerificationStatus | null;
  note?: string | null;
  sources: Evidence[];
}

export interface InterviewReport {
  interview_id: number;
  config: InterviewConfig | null;
  started_at: string | null;
  ended_at: string | null;
  duration_s: number | null;
  answer_count: number;
  total_score: number | null;
  dimensions: ReportDimension[];
  stage_performance: { stage: number; comment: string }[];
  issues: (ReportReferences & { problem: string })[];
  improvement_plan: { problem: string; action: string; priority: 1 | 2 | 3 }[];
  citations: (MessageCitation | EvidenceCitation)[];
  summary: string;
  notice: string;
}

export interface TokenResponse {
  token: string;
  /** 有效期（秒） */
  expires_in: number;
}

export interface RegisterRequest {
  username: string;
  password: string;
  display_name?: string | null;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface UserProfileUpdate {
  display_name?: string;
  target_position?: string;
}

export interface UserOut {
  id: number;
  username: string;
  display_name: string | null;
  target_position: string | null;
  has_custom_llm: boolean;
  llm_base_url: string | null;
  llm_model: string | null;
  quota_date: string | null;
  quota_used: number;
  quota_remaining: number;
}

export interface LLMConfigUpdate {
  base_url: string;
  model: string;
  api_key: string;
}

export interface StopGenerationResponse {
  id: number;
  status: InterviewStatus;
  generating: boolean;
  stopped: boolean;
}
