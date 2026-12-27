"use client";

/**
 * 准备页（/prepare?id=，三步向导）：
 *   第 1 步：轮询解析 / 项目分析任务状态（失败可重试），完成后展示项目分析报告；
 *   第 2 步：编辑画像（D1）与面试配置，确认后提交（PUT /profile）；
 *   第 3 步：面试官初始化与联网核验进度、人设与提问方向（D4/D5）、
 *   核验条目（D3，状态徽标 + 来源链接）；就绪后可进入面试。
 *
 * 静态导出无服务端路由：id 从查询参数读取（useSearchParams + Suspense）。
 */

import { Suspense, useCallback, useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  ExternalLink,
  FolderGit2,
  Info,
  Loader2,
  MessageSquare,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  User,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { EvidenceChip } from "@/components/evidence-chip";
import { PageHeader } from "@/components/page-header";
import { Stepper } from "@/components/stepper";
import { InterviewStatusBadge, TaskStatusBadge } from "@/components/status-badge";
import { TagInput } from "@/components/tag-input";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { api, getToken } from "@/lib/api";
import { cn } from "@/lib/utils";
import type {
  InterviewConfig,
  InterviewDetail,
  Persona,
  ProjectReport,
  QuestionDirection,
  RepoProjectMatch,
  ResumeProfile,
  TaskStatus,
  VerificationItem,
  VerificationStatus,
} from "@/types/api";

const POLL_INTERVAL_MS = 2000;
const STEPS = ["上传与解析", "确认画像", "开始面试"];
const SELECT_CLASS =
  "h-9 w-full rounded-lg border border-input bg-card px-3 text-sm text-foreground outline-none transition-[border-color,box-shadow] focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/20 disabled:cursor-not-allowed disabled:border-border disabled:bg-[#f2f5f9] disabled:text-[#697b90] disabled:opacity-100";

function needsPoll(detail: InterviewDetail | null): boolean {
  if (!detail) return false;
  const busy = (s: TaskStatus) => s === "pending" || s === "running";
  if (detail.status === "preparing") {
    return busy(detail.parse_status) || busy(detail.analysis_status);
  }
  if (detail.status === "awaiting_confirm") {
    // 用户可能在待确认阶段补填/选择仓库重新触发分析
    return busy(detail.analysis_status);
  }
  // 初始化与核验并行；ready 后核验可能仍在进行（不阻塞开始）
  if (detail.status === "initializing") {
    return busy(detail.init_status) || busy(detail.research_status);
  }
  if (detail.status === "ready") return busy(detail.research_status);
  return false;
}

function PrepareFallback() {
  return (
    <AppShell active="prepare" breadcrumbs={[{ label: "工作区", href: "/" }, { label: "面试准备" }]}>
      <div className="space-y-5" aria-label="正在加载面试准备信息">
        <div className="space-y-2">
          <div className="skeleton h-8 w-44" />
          <div className="skeleton h-4 w-80 max-w-full" />
        </div>
        <div className="skeleton h-12 w-full" />
        <div className="skeleton h-36 w-full" />
        <div className="skeleton h-72 w-full" />
      </div>
    </AppShell>
  );
}

export default function PreparePage() {
  return (
    <Suspense fallback={<PrepareFallback />}>
      <PrepareWizard />
    </Suspense>
  );
}

function PrepareWizard() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const id = searchParams.get("id");

  const [detail, setDetail] = useState<InterviewDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState<string | null>(null);
  const [submittingRepos, setSubmittingRepos] = useState(false);
  const [repoModalDismissedFor, setRepoModalDismissedFor] = useState<number | null>(null);

  const load = useCallback(async () => {
    if (!id) return;
    try {
      setDetail(await api<InterviewDetail>(`/interviews/${id}`));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    }
  }, [id]);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    if (!id) return; // 缺参提示在渲染层直接给出（避免 effect 内同步 setState）
    // setTimeout 把首拉取踢出 effect 同步段（react-hooks/set-state-in-effect）
    const timer = setTimeout(() => void load(), 0);
    return () => clearTimeout(timer);
  }, [id, load, router]);

  // 任务进行中每 2 s 轮询（向导页轮询 GET /interviews/{id}）
  const polling = needsPoll(detail);
  useEffect(() => {
    if (!polling) return;
    const timer = setInterval(() => void load(), POLL_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [polling, load]);

  async function retry(task: string) {
    if (!id) return;
    setRetrying(task);
    try {
      await api(`/interviews/${id}/retry/${task}`, { method: "POST" });
      // 乐观置为 running 以恢复轮询；下一轮轮询会校正
      setDetail((prev) =>
        prev ? { ...prev, [`${task}_status`]: "running" as TaskStatus } : prev,
      );
      void load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "重试失败");
    } finally {
      setRetrying(null);
    }
  }

  async function submitRepos(urls: string[], matches: RepoProjectMatch[] = []) {
    if (!id) return;
    setSubmittingRepos(true);
    setError(null);
    try {
      await api(`/interviews/${id}/repos`, {
        method: "PUT",
        json: { repo_urls: urls, project_matches: matches },
      });
      setDetail((prev) =>
        prev
          ? { ...prev, repo_urls: urls, analysis_status: "running" as TaskStatus, project_reports: null }
          : prev,
      );
      setRepoModalDismissedFor(detail?.id ?? null);
      void load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "提交仓库失败");
    } finally {
      setSubmittingRepos(false);
    }
  }

  if (!id) {
    return (
      <AppShell active="prepare" breadcrumbs={[{ label: "工作区", href: "/" }, { label: "面试准备" }]}>
        <div className="panel mx-auto max-w-lg p-7 text-center">
          <span className="mx-auto grid size-11 place-items-center rounded-xl bg-[#fff0f1] text-destructive">
            <AlertCircle className="size-5" />
          </span>
          <p className="mt-3 text-sm font-semibold">缺少面试 id 参数</p>
          <p className="mt-1 text-xs text-muted-foreground">请从训练台的历史记录进入对应的面试准备页。</p>
          <Button variant="outline" className="mt-5" asChild>
            <Link href="/">返回训练台</Link>
          </Button>
        </div>
      </AppShell>
    );
  }

  if (error && !detail) {
    return (
      <AppShell active="prepare" breadcrumbs={[{ label: "工作区", href: "/" }, { label: "面试准备" }]}>
        <div role="alert" className="panel mx-auto max-w-lg p-7 text-center">
          <span className="mx-auto grid size-11 place-items-center rounded-xl bg-[#fff0f1] text-destructive">
            <AlertCircle className="size-5" />
          </span>
          <p className="mt-3 text-sm font-semibold text-[#8f2f37]">无法读取面试信息</p>
          <p className="mt-1 text-xs leading-6 text-muted-foreground">{error}</p>
          <div className="mt-5 flex justify-center gap-2">
            <Button variant="outline" onClick={() => void load()}>
              <RefreshCw />
              重试
            </Button>
            <Button onClick={() => router.push("/")}>返回训练台</Button>
          </div>
        </div>
      </AppShell>
    );
  }
  if (!detail) {
    return <PrepareFallback />;
  }

  const step = detail.status === "preparing" ? 1 : detail.status === "awaiting_confirm" ? 2 : 3;
  const needsRepoAction =
    detail.analysis_status === "needs_repos" &&
    (detail.status === "preparing" || detail.status === "awaiting_confirm");
  const repoModalOpen = needsRepoAction && repoModalDismissedFor !== detail.id;
  const configSummary = detail.config
    ? `${detail.config.position} · ${detail.config.style} · 难度 ${DIFFICULTY_LABELS[detail.config.difficulty] ?? detail.config.difficulty}`
    : null;

  return (
    <AppShell
      active="prepare"
      breadcrumbs={[{ label: "工作区", href: "/" }, { label: `面试 #${detail.id}` }]}
      topRight={
        configSummary ? (
          <span className="hidden text-[11px] text-muted-foreground md:inline">{configSummary}</span>
        ) : null
      }
      asideCard={<PrepareAside />}
    >
      <div className="space-y-5">
        <PageHeader
          title="面试准备"
          titleAddon={<InterviewStatusBadge status={detail.status} />}
          description={`面试 #${detail.id} · 先核对简历画像与项目报告，再生成面试官人设和提问方向。`}
          actions={
            <Button variant="outline" asChild>
              <Link href="/">返回训练台</Link>
            </Button>
          }
        />

        <Stepper steps={STEPS} current={step} />

        {error ? (
          <div
            role="alert"
            className="flex flex-wrap items-center gap-2.5 rounded-xl border border-[#f0cdd0] bg-[#fff3f4] px-4 py-3 text-xs leading-5 text-[#a3313a]"
          >
            <AlertCircle className="size-4 shrink-0" />
            <span className="min-w-0 flex-1">{error}</span>
            <Button variant="outline" size="xs" onClick={() => void load()}>
              刷新状态
            </Button>
          </div>
        ) : null}

        <TaskPanel detail={detail} retrying={retrying} onRetry={retry} />

        {needsRepoAction && !repoModalOpen ? (
          <div className="warn-note flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs">
            <span className="flex min-w-0 items-center gap-2">
              <Info className="size-4 shrink-0" />
              项目分析缺少可分析的 GitHub 仓库，可补充后重新分析，也可以直接确认画像。
            </span>
            <Button variant="outline" size="sm" className="shrink-0" onClick={() => setRepoModalDismissedFor(null)}>
              打开仓库弹窗
            </Button>
          </div>
        ) : null}

        <ProjectReportsSection detail={detail} />

        {step >= 2 && detail.profile ? (
          <ProfileEditor
            key={`${detail.status === "awaiting_confirm" ? "editing" : "confirmed"}-${(detail.profile.projects ?? [])
              .map((p) => p.repo_url ?? "")
              .join("|")}`}
            detail={detail}
            onConfirmed={setDetail}
          />
        ) : null}

        {step >= 3 ? <InitSection detail={detail} /> : null}
      </div>

      {repoModalOpen ? (
        <RepoNeedsModal
          detail={detail}
          submitting={submittingRepos}
          onClose={() => setRepoModalDismissedFor(detail.id)}
          onSubmit={submitRepos}
        />
      ) : null}
    </AppShell>
  );
}

function PrepareAside() {
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.055] p-3.5 text-[11px] leading-[1.75] text-[#b8cde5]">
      <p className="flex items-center gap-1.5 text-xs font-semibold text-white/95">
        <ShieldCheck className="size-3.5 text-[#83b9ff]" />
        证据编号说明
      </p>
      <div className="mt-2.5 space-y-2">
        <div className="flex items-center gap-2">
          <EvidenceChip id="F-001" />
          <span>来自公开项目分析</span>
        </div>
        <div className="flex items-center gap-2">
          <EvidenceChip id="C-001" />
          <span>来自联网背景核验</span>
        </div>
        <div className="flex items-center gap-2">
          <EvidenceChip id="V-001" />
          <span>来自面试回答核实</span>
        </div>
      </div>
      <p className="mt-3 border-t border-white/10 pt-2.5 text-[10.5px] text-[#9fbcdc]">
        提问方向会引用这些编号；后续在面试与报告中都可以回查依据。
      </p>
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* 步骤 1：任务状态面板                                                        */
/* -------------------------------------------------------------------------- */
const TASK_LABELS: Record<string, string> = {
  parse: "简历解析",
  analysis: "项目分析",
  research: "联网核验",
  init: "面试官初始化",
  report: "评估报告",
};

const TASK_HINTS: Record<string, string> = {
  parse: "抽取简历文本并生成结构化画像",
  analysis: "识别并分析简历中的 GitHub 公开仓库",
  init: "生成面试官人设与各阶段提问方向",
  research: "检索公开信息，标注核验结论与风险",
};

function TaskPanel({
  detail,
  retrying,
  onRetry,
}: {
  detail: InterviewDetail;
  retrying: string | null;
  onRetry: (task: string) => void;
}) {
  const confirmed = detail.status !== "preparing" && detail.status !== "awaiting_confirm";
  const tasks: Array<{ key: string; status: TaskStatus }> = [
    { key: "parse", status: detail.parse_status },
    { key: "analysis", status: detail.analysis_status },
    ...(confirmed
      ? [
          { key: "init", status: detail.init_status },
          { key: "research", status: detail.research_status },
        ]
      : []),
  ];
  const warnings = detail.warnings ?? [];

  return (
    <section className="panel p-5 sm:p-6" aria-label="任务进度">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">{confirmed ? "任务进度" : "解析进度"}</h2>
          <p className="panel-desc">
            {confirmed
              ? "面试官初始化与联网核验并行执行；初始化完成即可开始面试，核验不阻塞。"
              : "先抽取简历文本，再并行解析画像与识别/分析 GitHub 仓库；完成后进入第 2 步确认画像。"}
          </p>
        </div>
        <span className="inline-flex shrink-0 items-center gap-1.5 rounded-md border border-border bg-[#f8fafc] px-2.5 py-1 text-[10.5px] text-muted-foreground">
          <RefreshCw className="size-3" />
          自动刷新
        </span>
      </div>

      <div className={cn("mt-4 grid gap-3", tasks.length > 2 ? "sm:grid-cols-2 xl:grid-cols-4" : "sm:grid-cols-2")}>
        {tasks.map(({ key, status }) => (
          <div key={key} className="rounded-xl border border-border bg-[#f8fafd] p-3.5">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="text-[12.5px] font-semibold text-foreground">{TASK_LABELS[key]}</p>
                <p className="mt-1 text-[11px] leading-5 text-muted-foreground">{TASK_HINTS[key]}</p>
              </div>
            </div>
            <div className="mt-3 flex min-h-7 flex-wrap items-center justify-between gap-2">
              <TaskStatusBadge status={status} />
              {status === "failed" ? (
                <Button
                  variant="outline"
                  size="xs"
                  disabled={retrying === key}
                  onClick={() => onRetry(key)}
                >
                  {retrying === key ? <Loader2 className="animate-spin" /> : <RefreshCw />}
                  {retrying === key ? "重试中……" : "重试"}
                </Button>
              ) : null}
            </div>
          </div>
        ))}
      </div>

      {warnings.length > 0 ? (
        <div className="warn-note mt-4 p-3.5 text-xs">
          <p className="flex items-center gap-1.5 font-semibold">
            <Info className="size-3.5" />
            提示信息
          </p>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-[11.5px] leading-6 text-[#7d623b]">
            {warnings.map((w, i) => (
              <li key={i}>
                {w.repo ? <span className="font-mono text-[10.5px] font-semibold">{w.repo}：</span> : null}
                {w.message}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {detail.repo_urls && detail.repo_urls.length > 0 ? (
        <div className="mt-4 border-t border-border pt-3.5">
          <p className="text-[11px] font-semibold text-muted-foreground">已关联仓库</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {detail.repo_urls.map((url) => (
              <a
                key={url}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex max-w-full items-center gap-1.5 rounded-md border border-[#d6e3f1] bg-[#f2f7fc] px-2.5 py-1 font-mono text-[10.5px] font-medium text-[#315f8e] transition-colors hover:border-[#9dbde3] hover:text-primary"
              >
                <span className="truncate">{url.replace("https://github.com/", "")}</span>
                <ExternalLink className="size-3 shrink-0" />
              </a>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}

/* -------------------------------------------------------------------------- */
/* needs_repos：补填/选择仓库重新触发分析                                       */
/* -------------------------------------------------------------------------- */
const SOURCE_LABELS: Record<string, string> = {
  resume_regex: "简历文本",
  llm_profile: "画像补充",
  homepage_match: "GitHub 主页候选",
  manual: "手动填写",
};

function RepoNeedsModal({
  detail,
  submitting,
  onClose,
  onSubmit,
}: {
  detail: InterviewDetail;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (urls: string[], matches: RepoProjectMatch[]) => void;
}) {
  const candidates = detail.repo_candidates ?? [];
  const projects = detail.profile?.projects ?? [];
  // 候选超过 3 个且存在画像项目时：由用户自己把仓库匹配到项目
  const projectMode = candidates.length > 3 && projects.length > 0;
  const [selected, setSelected] = useState<string[]>(() => detail.repo_urls ?? []);
  const [assignments, setAssignments] = useState<Record<string, string>>({});
  const [manual, setManual] = useState<string[]>([""]);
  const [localError, setLocalError] = useState<string | null>(null);
  const assignedUrls = Object.values(assignments).filter(Boolean);
  const total = [
    ...(projectMode ? assignedUrls : selected),
    ...manual.map((u) => u.trim()).filter(Boolean),
  ].filter((u, i, arr) => arr.findIndex((x) => x.toLowerCase() === u.toLowerCase()) === i);
  const projectMatches: RepoProjectMatch[] = projectMode
    ? Object.entries(assignments)
        .filter(([, url]) => Boolean(url))
        .map(([project_id, url]) => ({ url, project_id }))
    : [];

  function toggle(url: string) {
    setLocalError(null);
    if (selected.some((u) => u.toLowerCase() === url.toLowerCase())) {
      setSelected(selected.filter((u) => u.toLowerCase() !== url.toLowerCase()));
      return;
    }
    const manualCount = manual.map((u) => u.trim()).filter(Boolean).length;
    if (selected.length + manualCount >= 3) {
      setLocalError("最多选择/填写 3 个仓库");
      return;
    }
    setSelected([...selected, url]);
  }

  function assign(projectId: string, url: string) {
    setLocalError(null);
    setAssignments({ ...assignments, [projectId]: url });
  }

  function submit() {
    setLocalError(null);
    if (total.length === 0) {
      setLocalError("请至少选择/匹配或填写 1 个 GitHub 仓库地址");
      return;
    }
    if (total.length > 3) {
      setLocalError("最多关联/填写 3 个仓库地址");
      return;
    }
    onSubmit(total, projectMatches);
  }

  const description = projectMode
    ? "候选仓库超过 3 个，请为简历项目手动匹配对应仓库（最多关联 3 个）。不填写也可以直接确认画像进入面试。"
    : candidates.length > 0
      ? "未能自动匹配到可分析的仓库，请从候选中选择或手动补填 1~3 个仓库后重新分析；不填写也可以直接确认画像进入面试。"
      : "未从简历中识别到可分析的 GitHub 仓库，请补填 1~3 个仓库后重新分析；不填写也可以直接确认画像进入面试。";

  return (
    <Modal
      open
      onOpenChange={(open) => {
        if (!open && !submitting) onClose();
      }}
      title="补充 GitHub 仓库"
      description={description}
      eyebrow="GITHUB REPOSITORIES"
      icon={<FolderGit2 className="size-[18px]" />}
      className="max-w-2xl"
      footer={
        <div className="flex flex-1 flex-wrap items-center gap-2">
          <span className="mr-auto text-[11px] leading-5 text-muted-foreground">
            已选/关联 {total.length} / 3 个仓库；不填写不阻塞画像确认。
          </span>
          <Button variant="outline" disabled={submitting} onClick={onClose}>
            稍后再说
          </Button>
          <Button disabled={submitting} onClick={submit}>
            {submitting ? <Loader2 className="animate-spin" /> : null}
            {submitting ? "正在提交……" : "重新分析所选仓库"}
          </Button>
        </div>
      }
    >
      <div className="space-y-5">
        {detail.homepage_urls && detail.homepage_urls.length > 0 ? (
          <div className="soft-note flex flex-wrap items-center gap-x-2 gap-y-1 px-3.5 py-2.5 text-[11.5px]">
            <span className="font-semibold">识别到 GitHub 主页：</span>
            {detail.homepage_urls.map((url) => (
              <a
                key={url}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="font-mono text-[11px] font-medium text-primary underline-offset-2 hover:underline"
              >
                {url.replace("https://github.com/", "")}
              </a>
            ))}
          </div>
        ) : null}

        {projectMode ? (
          <div className="space-y-2">
            <p className="text-xs font-semibold text-[#4d627b]">简历项目 → 匹配仓库</p>
            <div className="grid gap-2 sm:grid-cols-2">
              {projects.map((project) => (
                <div key={project.id} className="rounded-xl border border-border bg-[#f8fafd] p-3">
                  <div className="mb-2 flex flex-wrap items-center gap-2 text-[13px]">
                    <Badge variant="secondary" className="font-mono">{project.id}</Badge>
                    <span className="font-semibold text-foreground">{project.name}</span>
                  </div>
                  <select
                    value={assignments[project.id] ?? ""}
                    onChange={(e) => assign(project.id, e.target.value)}
                    className={SELECT_CLASS}
                    aria-label={`为 ${project.name} 匹配仓库`}
                  >
                    <option value="">不关联仓库</option>
                    {candidates.map((c) => (
                      <option key={c.url} value={c.url}>
                        {c.url.replace("https://github.com/", "")}
                        {c.project_id === project.id ? "（系统建议）" : ""}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>
        ) : candidates.length > 0 ? (
          <div className="space-y-2">
            <p className="text-xs font-semibold text-[#4d627b]">候选仓库（最多选 3 个）</p>
            <ul className="space-y-2">
              {candidates.map((c) => {
                const checked = selected.some((u) => u.toLowerCase() === c.url.toLowerCase());
                const repoName = c.url.replace("https://github.com/", "");
                return (
                  <li
                    key={c.url}
                    className={cn(
                      "rounded-xl border p-3 text-sm transition-colors",
                      checked ? "border-[#8db4e7] bg-[#f3f8ff]" : "border-border bg-card hover:bg-[#fafcff]",
                    )}
                  >
                    <label className="flex cursor-pointer items-start gap-2.5">
                      <input
                        type="checkbox"
                        className="mt-1 size-4 shrink-0 accent-[#1c65d8]"
                        checked={checked}
                        onChange={() => toggle(c.url)}
                      />
                      <span className="min-w-0 flex-1">
                        <span className="flex flex-wrap items-center gap-1.5">
                          <a
                            href={c.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="font-mono text-xs font-semibold break-all text-[#20558f] hover:text-primary hover:underline"
                          >
                            {repoName}
                          </a>
                          <Badge variant="outline">{SOURCE_LABELS[c.source] ?? c.source}</Badge>
                          {c.project_id && (
                            <Badge variant="info">
                              可能对应 {c.project_id}
                              {c.project_name ? ` · ${c.project_name}` : ""}
                            </Badge>
                          )}
                          {typeof c.score === "number" && c.score > 0 && (
                            <span className="font-mono text-[10px] text-muted-foreground">
                              score {c.score.toFixed(2)}
                            </span>
                          )}
                        </span>
                        {(c.description || c.language) && (
                          <span className="mt-1.5 block text-[11.5px] leading-5 text-muted-foreground">
                            {[c.language, c.description].filter(Boolean).join(" · ")}
                          </span>
                        )}
                      </span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </div>
        ) : null}

        <div className="space-y-2">
          <p className="text-xs font-semibold text-[#4d627b]">
            {projectMode ? "补充其他仓库地址（不关联项目）" : "或补填仓库地址"}
          </p>
          {manual.map((value, index) => (
            <div key={index} className="flex gap-2">
              <Input
                value={value}
                placeholder="https://github.com/<owner>/<repo>"
                aria-label={`补填仓库地址 ${index + 1}`}
                inputMode="url"
                autoComplete="off"
                className="font-mono text-xs"
                onChange={(e) => {
                  setLocalError(null);
                  setManual(manual.map((u, i) => (i === index ? e.target.value : u)));
                }}
              />
              {manual.length > 1 && (
                <Button
                  type="button"
                  variant="outline"
                  size="icon"
                  aria-label="删除该仓库"
                  className="shrink-0 text-[#8a9cb1] hover:border-[#e8b9bd] hover:bg-[#fff0f1] hover:text-destructive"
                  onClick={() => setManual(manual.filter((_, i) => i !== index))}
                >
                  <Trash2 />
                </Button>
              )}
            </div>
          ))}
          {manual.length < 3 && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setManual([...manual, ""])}
            >
              <Plus />
              添加仓库
            </Button>
          )}
        </div>

        {localError ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3.5 py-2.5 text-xs leading-5 text-[#a3313a]"
          >
            <AlertCircle className="mt-0.5 size-3.5 shrink-0" />
            <span>{localError}</span>
          </div>
        ) : null}
      </div>
    </Modal>
  );
}

/* -------------------------------------------------------------------------- */
/* 项目分析报告（D2）展示                                                      */
/* -------------------------------------------------------------------------- */
function ProjectReportsSection({ detail }: { detail: InterviewDetail }) {
  const reports = detail.project_reports;
  if (!reports?.length) return null;
  const busy =
    detail.analysis_status === "pending" || detail.analysis_status === "running";
  if (busy) return null;

  return (
    <section className="panel p-5 sm:p-6" aria-label="项目分析报告">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">项目分析报告</h2>
          <p className="panel-desc">由 GitHub 公开数据与代码分析生成，作为面试提问的证据来源。</p>
        </div>
        <Badge variant="info" className="shrink-0">{reports.length} 个仓库</Badge>
      </div>
      <div className="mt-4 space-y-4">
        {reports.map((report, index) => (
          <RepoReportCard key={report.repo.url} report={report} index={index} />
        ))}
      </div>
    </section>
  );
}

function RepoReportCard({
  report,
  index,
}: {
  report: ProjectReport;
  index: number;
}) {
  const repoName = report.repo.url.replace("https://github.com/", "");
  const languages = Object.entries(report.repo.language_ratio ?? {})
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5);

  return (
    <article className="rounded-xl border border-border bg-[#fbfcfe] p-4 sm:p-5">
      <div className="flex min-w-0 items-start gap-2.5">
        <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-[#e8f1ff] text-primary">
          <FolderGit2 className="size-[17px]" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1.5">
            <a
              href={report.repo.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-w-0 items-center gap-1 font-mono text-[12.5px] font-semibold break-all text-[#20558f] hover:text-primary hover:underline"
            >
              {repoName}
              <ExternalLink className="size-3 shrink-0" />
            </a>
            <Badge variant="secondary">仓库 {index + 1}</Badge>
            {report.related_project_id && (
              <Badge variant="outline">关联画像项目 {report.related_project_id}</Badge>
            )}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted-foreground">
            <span>★ {report.repo.stars ?? "-"}</span>
            <span>fork {report.repo.forks ?? "-"}</span>
            {report.repo.last_commit_at ? (
              <span>最近推送 {report.repo.last_commit_at.slice(0, 10)}</span>
            ) : null}
          </div>
        </div>
      </div>

      {languages.length > 0 ? (
        <div className="mt-4 space-y-1.5">
          {languages.map(([lang, pct]) => (
            <div key={lang} className="grid grid-cols-[78px_minmax(0,1fr)_42px] items-center gap-2 text-[11px]">
              <span className="truncate text-muted-foreground">{lang}</span>
              <div className="h-1.5 overflow-hidden rounded-full bg-[#e4ecf5]">
                <div
                  className="h-full rounded-full bg-[#4a8ad9]"
                  style={{ width: `${Math.min(100, pct)}%` }}
                />
              </div>
              <span className="text-right text-muted-foreground tabular-nums">{pct}%</span>
            </div>
          ))}
        </div>
      ) : null}

      {report.readme_summary ? (
        <p className="mt-3.5 text-[12.5px] leading-7 text-[#3c5671]">{report.readme_summary}</p>
      ) : null}

      {report.tech_stack.length > 0 ? (
        <div className="mt-3.5 flex flex-wrap gap-1.5">
          {report.tech_stack.map((tech) => (
            <Badge key={tech} variant="secondary">{tech}</Badge>
          ))}
        </div>
      ) : null}

      {(report.key_modules.length > 0 || report.findings.length > 0) ? (
        <div className="mt-4 grid gap-4 border-t border-border pt-4 lg:grid-cols-2">
          {report.key_modules.length > 0 ? (
            <div className="min-w-0">
              <p className="text-[11px] font-semibold tracking-[0.04em] text-muted-foreground">核心模块</p>
              <ul className="mt-2 space-y-2">
                {report.key_modules.map((m) => (
                  <li
                    key={`${m.name}-${m.path ?? ""}`}
                    className="rounded-lg border border-border bg-card px-3 py-2"
                  >
                    <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                      <span className="text-xs font-semibold text-foreground">{m.name}</span>
                      {m.path ? (
                        <span className="font-mono text-[10px] break-all text-muted-foreground">{m.path}</span>
                      ) : null}
                    </div>
                    {m.summary ? (
                      <p className="mt-1 text-[11px] leading-5 text-muted-foreground">{m.summary}</p>
                    ) : null}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {report.findings.length > 0 ? (
            <div className="min-w-0">
              <p className="text-[11px] font-semibold tracking-[0.04em] text-muted-foreground">
                可核验事实 · 面试提问证据
              </p>
              <ul className="mt-2 space-y-2">
                {report.findings.map((f) => (
                  <li
                    key={f.id}
                    className="flex items-start gap-2.5 rounded-lg border border-border bg-card px-3 py-2.5"
                  >
                    <EvidenceChip id={f.id} className="mt-1 shrink-0" />
                    <span className="min-w-0 flex-1 text-xs leading-6 text-[#36516d]">{f.text}</span>
                    <a
                      href={f.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex shrink-0 items-center gap-1 text-[11px] font-medium text-primary underline-offset-2 hover:underline"
                    >
                      来源
                      <ExternalLink className="size-3" />
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}

/* -------------------------------------------------------------------------- */
/* 步骤 2：画像编辑 + 面试配置                                                  */
/* -------------------------------------------------------------------------- */
function ProfileEditor({
  detail,
  onConfirmed,
}: {
  detail: InterviewDetail;
  onConfirmed: (detail: InterviewDetail) => void;
}) {
  const [profile, setProfile] = useState<ResumeProfile>(() =>
    JSON.parse(JSON.stringify(detail.profile)),
  );
  const [config, setConfig] = useState<InterviewConfig>(() => ({
    style: detail.config?.style ?? "严谨",
    difficulty: detail.config?.difficulty ?? 2,
    position: detail.config?.position ?? "后端",
  }));
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const confirmed = detail.status !== "awaiting_confirm";

  function updateBasic(field: keyof ResumeProfile["basic"], value: string) {
    setProfile((prev) => ({ ...prev, basic: { ...prev.basic, [field]: value || null } }));
  }

  function updateProject(index: number, field: string, value: unknown) {
    setProfile((prev) => {
      const projects = prev.projects.map((p, i) =>
        i === index ? { ...p, [field]: value } : p,
      );
      return { ...prev, projects };
    });
  }

  async function handleConfirm() {
    setSubmitting(true);
    setError(null);
    try {
      const updated = await api<InterviewDetail>(`/interviews/${detail.id}/profile`, {
        method: "PUT",
        json: { profile, config },
      });
      onConfirmed(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "确认失败");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="panel p-5 sm:p-6" aria-label="确认画像与面试配置">
      <div className="panel-header border-b border-border pb-4">
        <div>
          <h2 className="panel-title">确认画像与面试配置</h2>
          <p className="panel-desc">
            解析结果可能有偏差，请核对并修正；确认后将进入面试官初始化
            {confirmed ? "（已确认，以下为只读展示）。" : "。"}
          </p>
        </div>
        <Badge variant={confirmed ? "success" : "warning"} className="shrink-0">
          {confirmed ? "已确认 · 只读" : "待确认"}
        </Badge>
      </div>

      <div className="mt-5 space-y-6">
        <section className="space-y-3">
          <h3 className="text-[13px] font-semibold text-foreground">基本信息</h3>
          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
            <LabeledInput label="姓名" value={profile.basic.name ?? ""} disabled={confirmed}
              onChange={(v) => updateBasic("name", v)} />
            <LabeledInput label="学校" value={profile.basic.school ?? ""} disabled={confirmed}
              onChange={(v) => updateBasic("school", v)} />
            <LabeledInput label="专业" value={profile.basic.major ?? ""} disabled={confirmed}
              onChange={(v) => updateBasic("major", v)} />
            <LabeledInput label="学历" value={profile.basic.degree ?? ""} disabled={confirmed}
              onChange={(v) => updateBasic("degree", v)} />
            <LabeledInput label="毕业时间" value={profile.basic.grad_date ?? ""} disabled={confirmed}
              placeholder="如 2027-06" onChange={(v) => updateBasic("grad_date", v)} />
          </div>
        </section>

        <section className="space-y-2">
          <h3 className="text-[13px] font-semibold text-foreground">技能</h3>
          <TagInput
            value={profile.skills}
            disabled={confirmed}
            placeholder="如 Python、MySQL，输入后按回车或逗号添加"
            onChange={(skills) => setProfile((prev) => ({ ...prev, skills }))}
          />
        </section>

        <section className="space-y-3">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-[13px] font-semibold text-foreground">
              项目经历 <span className="ml-1 font-normal text-muted-foreground">{profile.projects.length} 项</span>
            </h3>
            {!confirmed ? (
              <Button
                type="button"
                variant="outline"
                size="xs"
                onClick={() =>
                  setProfile((prev) => ({
                    ...prev,
                    projects: [
                      ...prev.projects,
                      { id: "", name: "新项目", tech_stack: [] },
                    ],
                  }))
                }
              >
                <Plus />
                添加项目
              </Button>
            ) : null}
          </div>

          {profile.projects.length === 0 ? (
            <p className="rounded-xl border border-dashed border-[#c4d4e5] bg-[#f8fafd] px-4 py-4 text-xs text-muted-foreground">
              简历画像中暂无项目经历。你可以点击“添加项目”补充，也可以直接确认画像。
            </p>
          ) : (
            <div className="space-y-3">
              {profile.projects.map((project, index) => (
                <div key={index} className="rounded-xl border border-border bg-[#fbfcfe] p-4">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <Badge variant="secondary" className="font-mono">{project.id || `P${index + 1}`}</Badge>
                    {!confirmed && profile.projects.length > 1 ? (
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        className="text-destructive hover:bg-[#fff0f1] hover:text-destructive"
                        onClick={() =>
                          setProfile((prev) => ({
                            ...prev,
                            projects: prev.projects.filter((_, i) => i !== index),
                          }))
                        }
                      >
                        <Trash2 />
                        删除项目
                      </Button>
                    ) : null}
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <LabeledInput label="项目名称" value={project.name} disabled={confirmed}
                      onChange={(v) => updateProject(index, "name", v)} />
                    <LabeledInput label="担任角色" value={project.role ?? ""} disabled={confirmed}
                      onChange={(v) => updateProject(index, "role", v)} />
                    <LabeledInput label="起止时间" value={project.period ?? ""} disabled={confirmed}
                      placeholder="如 2026.03-2026.09"
                      onChange={(v) => updateProject(index, "period", v)} />
                    <LabeledInput label="仓库地址" value={project.repo_url ?? ""} disabled={confirmed}
                      placeholder="https://github.com/…" inputMode="url"
                      onChange={(v) => updateProject(index, "repo_url", v)} />
                  </div>
                  <div className="mt-3 space-y-1.5">
                    <span className="block text-xs font-semibold text-[#52677f]">技术栈</span>
                    <TagInput
                      value={project.tech_stack}
                      disabled={confirmed}
                      placeholder="如 FastAPI、Next.js"
                      onChange={(tech) => updateProject(index, "tech_stack", tech)}
                    />
                  </div>
                  <label className="mt-3 block space-y-1.5">
                    <span className="block text-xs font-semibold text-[#52677f]">项目描述</span>
                    <Textarea
                      rows={2}
                      disabled={confirmed}
                      value={project.description ?? ""}
                      placeholder="一句话说明项目解决的问题与你的贡献"
                      onChange={(e) => updateProject(index, "description", e.target.value)}
                    />
                  </label>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SimpleListSection
            title="获奖情况"
            disabled={confirmed}
            items={profile.awards.map((a) => [a.name, a.level ?? "", a.date ?? ""])}
            headers={["奖项", "级别", "时间"]}
            onChange={(rows) =>
              setProfile((prev) => ({
                ...prev,
                awards: rows.map(([name, level, date]) => ({ name, level, date })),
              }))
            }
          />
          <SimpleListSection
            title="实习经历"
            disabled={confirmed}
            items={profile.internships.map((i) => [i.company ?? "", i.position ?? "", i.period ?? "", i.description ?? ""])}
            headers={["公司", "岗位", "时间", "内容"]}
            onChange={(rows) =>
              setProfile((prev) => ({
                ...prev,
                internships: rows.map(([company, position, period, description]) => ({
                  company,
                  position,
                  period,
                  description,
                })),
              }))
            }
          />
        </section>

        <section className="space-y-3 border-t border-border pt-5">
          <h3 className="text-[13px] font-semibold text-foreground">面试配置</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <label className="block space-y-1.5">
              <span className="block text-xs font-semibold text-[#52677f]">面试官风格</span>
              <select
                disabled={confirmed}
                value={config.style}
                onChange={(e) => setConfig({ ...config, style: e.target.value as InterviewConfig["style"] })}
                className={SELECT_CLASS}
                aria-label="面试官风格"
              >
                <option value="严谨">严谨</option>
                <option value="温和">温和</option>
                <option value="犀利">犀利</option>
              </select>
            </label>

            <div className="space-y-1.5">
              <span className="block text-xs font-semibold text-[#52677f]">难度</span>
              <div
                role="group"
                aria-label="面试难度"
                className="flex h-9 overflow-hidden rounded-lg border border-input bg-card p-0.5"
              >
                {([1, 2, 3] as const).map((level) => (
                  <button
                    key={level}
                    type="button"
                    disabled={confirmed}
                    aria-pressed={config.difficulty === level}
                    className={cn(
                      "flex-1 rounded-md text-xs font-semibold transition-colors disabled:cursor-not-allowed",
                      config.difficulty === level
                        ? "bg-primary text-primary-foreground shadow-[0_2px_6px_rgba(28,101,216,0.22)]"
                        : "text-[#5a6f86] hover:bg-muted disabled:hover:bg-transparent",
                    )}
                    onClick={() => setConfig({ ...config, difficulty: level })}
                  >
                    {level === 1 ? "基础" : level === 2 ? "进阶" : "挑战"}
                  </button>
                ))}
              </div>
              <p className="text-[10.5px] text-muted-foreground">
                {config.difficulty === 1
                  ? "基础：每个方向不追问"
                  : config.difficulty === 2
                    ? "进阶：每个方向最多追问 1 次"
                    : "挑战：每个方向最多追问 2 次"}
              </p>
            </div>

            <label className="block space-y-1.5">
              <span className="block text-xs font-semibold text-[#52677f]">目标岗位</span>
              <select
                disabled={confirmed}
                value={config.position}
                onChange={(e) => setConfig({ ...config, position: e.target.value })}
                className={SELECT_CLASS}
                aria-label="目标岗位"
              >
                <option value="后端">后端</option>
                <option value="前端">前端</option>
                <option value="算法">算法</option>
              </select>
            </label>
          </div>
          <p className="text-[11px] leading-5 text-muted-foreground">
            目标岗位用于提示词与报告展示，不改变五个维度的评分权重。
          </p>
        </section>

        {error ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3.5 py-2.5 text-xs leading-5 text-[#a3313a]"
          >
            <AlertCircle className="mt-0.5 size-3.5 shrink-0" />
            <span>{error}</span>
          </div>
        ) : null}
      </div>

      {!confirmed ? (
        <div className="mt-5 flex flex-col-reverse gap-3 border-t border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-[11px] leading-5 text-muted-foreground">
            确认后将保存画像并开始面试官初始化与联网核验，完成后即可进入面试。
          </p>
          <Button type="button" size="lg" className="shrink-0" disabled={submitting} onClick={handleConfirm}>
            {submitting ? <Loader2 className="animate-spin" /> : null}
            {submitting ? "正在确认……" : "确认画像，开始初始化"}
            {!submitting ? <ArrowRight /> : null}
          </Button>
        </div>
      ) : (
        <div className="mt-5 flex items-start gap-2 rounded-lg border border-border bg-[#f8fafc] px-3.5 py-2.5 text-xs leading-5 text-muted-foreground">
          <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-[#218278]" />
          画像已确认并保存，初始化与核验进度见上方任务面板。
        </div>
      )}
    </section>
  );
}

/* -------------------------------------------------------------------------- */
/* 步骤 3：初始化结果 + 核验条目 + 开始入口                                     */
/* -------------------------------------------------------------------------- */
const STAGE_NAMES: Record<number, string> = {
  1: "开场",
  2: "项目深挖",
  3: "原理追问",
  4: "挑战提问",
  5: "收尾",
};

const DIFFICULTY_LABELS: Record<number, string> = { 1: "基础", 2: "进阶", 3: "挑战" };

function InitSection({ detail }: { detail: InterviewDetail }) {
  return (
    <div className="space-y-5">
      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.06fr)_minmax(0,0.94fr)] xl:items-start">
        <div className="space-y-5">
          <PersonaCard persona={detail.persona} />
          <DirectionsSection detail={detail} />
        </div>
        <VerificationSection detail={detail} />
      </div>
      <StartPanel detail={detail} />
    </div>
  );
}

function PersonaCard({ persona }: { persona: Persona | null }) {
  if (!persona) return null;
  return (
    <section className="panel overflow-hidden" aria-label="面试官人设">
      <div className="border-b border-border bg-gradient-to-br from-[#eef5ff] to-white p-5 sm:p-6">
        <div className="flex items-start gap-3.5">
          <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-[#246fc9] to-[#5298df] text-base font-bold text-white shadow-[0_6px_16px_rgba(35,105,194,0.24)]">
            {persona.name ? persona.name.slice(0, 1) : <User className="size-5" />}
          </span>
          <div className="min-w-0">
            <p className="eyebrow">INTERVIEWER PERSONA</p>
            <h2 className="mt-1 text-base font-semibold tracking-[-0.01em] text-foreground">面试官人设</h2>
            <p className="mt-1 text-[11px] leading-5 text-muted-foreground">
              由画像与面试配置生成，开场白将在面试开始时使用。
            </p>
            <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
              <span className="text-sm font-semibold text-foreground">{persona.name}</span>
              <Badge variant="secondary">{persona.style}</Badge>
              <Badge variant="info">难度 · {DIFFICULTY_LABELS[persona.difficulty] ?? persona.difficulty}</Badge>
              <Badge variant="outline">{persona.position}</Badge>
            </div>
          </div>
        </div>
      </div>
      <div className="p-5 sm:p-6">
        <p className="text-[11px] font-semibold tracking-[0.04em] text-muted-foreground">开场白预览</p>
        <blockquote className="mt-2 rounded-r-lg border-l-2 border-primary bg-[#f5f9ff] px-3.5 py-3 text-[12.5px] leading-7 text-[#35536f]">
          {persona.opening}
        </blockquote>
      </div>
    </section>
  );
}

function DirectionsSection({ detail }: { detail: InterviewDetail }) {
  const directions = detail.directions;
  if (!directions?.length) return null;
  const researchBusy =
    detail.research_status === "pending" || detail.research_status === "running";
  const researchSettled =
    detail.research_status === "done" || detail.research_status === "partial";

  return (
    <section className="panel p-5 sm:p-6" aria-label="提问方向">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">提问方向</h2>
          <p className="panel-desc">
            按面试阶段组织；每条方向都引用可核验证据（F-xxx 来自项目分析，C-xxx 来自联网核验）。
          </p>
        </div>
        <Badge variant="secondary" className="shrink-0">{directions.length} 个方向</Badge>
      </div>

      <div className="mt-4 space-y-4">
        {[1, 2, 3, 4, 5].map((stage) => {
          const items = directions.filter((d) => d.stage === stage);
          if (items.length === 0) {
            if (stage === 4 && researchBusy) {
              return (
                <div
                  key={stage}
                  className="flex items-start gap-2 rounded-lg border border-dashed border-[#cbd9e8] bg-[#f8fafd] px-3 py-2.5 text-[11.5px] leading-5 text-muted-foreground"
                >
                  <Clock className="mt-0.5 size-3.5 shrink-0" />
                  <span>第 4 阶段（挑战提问）方向将在联网核验完成后追加……</span>
                </div>
              );
            }
            if (stage === 4 && researchSettled) {
              return (
                <div
                  key={stage}
                  className="flex items-start gap-2 rounded-lg border border-dashed border-[#cbd9e8] bg-[#f8fafd] px-3 py-2.5 text-[11.5px] leading-5 text-muted-foreground"
                >
                  <Info className="mt-0.5 size-3.5 shrink-0" />
                  <span>核验未发现需要挑战追问的条目，面试时将跳过第 4 阶段。</span>
                </div>
              );
            }
            return null;
          }
          return (
            <section key={stage}>
              <div className="flex items-center gap-2">
                <span className="grid size-5 shrink-0 place-items-center rounded-md bg-[#eaf2ff] text-[10px] font-bold text-primary">
                  {stage}
                </span>
                <h3 className="text-xs font-semibold text-[#36536f]">
                  第 {stage} 阶段 · {STAGE_NAMES[stage]}
                </h3>
              </div>
              <ul className="mt-2 space-y-2">
                {items.map((d) => (
                  <DirectionRow key={d.id} direction={d} />
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </section>
  );
}

function DirectionRow({ direction }: { direction: QuestionDirection }) {
  return (
    <li className="flex flex-wrap items-start gap-x-2.5 gap-y-2 rounded-lg border border-border bg-card px-3 py-2.5 text-xs sm:flex-nowrap">
      <Badge variant="secondary" className="mt-0.5 shrink-0 font-mono text-[10px]">
        {direction.id}
      </Badge>
      <span className="min-w-0 flex-1 leading-6 text-[#324d69]">{direction.topic}</span>
      <span className="flex shrink-0 flex-wrap items-center gap-1.5">
        {direction.evidence_ids.map((id) => (
          <EvidenceChip key={id} id={id} />
        ))}
        {direction.priority === 1 ? <Badge variant="warning">重点</Badge> : null}
      </span>
    </li>
  );
}

const VERIFY_STATUS_META: Record<
  VerificationStatus,
  { label: string; variant: "success" | "destructive" | "warning" | "secondary" }
> = {
  verified: { label: "已核实", variant: "success" },
  contradicted: { label: "存在矛盾", variant: "destructive" },
  suspicious: { label: "有疑点", variant: "warning" },
  unverifiable: { label: "无法核验", variant: "secondary" },
};

function VerificationSection({ detail }: { detail: InterviewDetail }) {
  const items = detail.verification_items ?? [];
  const status = detail.research_status;
  if (items.length === 0 && status !== "failed") return null;

  return (
    <section className="panel p-5 sm:p-6" aria-label="联网背景核验">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">联网背景核验</h2>
          <p className="panel-desc">
            基于公开信息的核验结论，仅供面试提问参考；存在矛盾或疑点的条目将在第 4 阶段追问。
          </p>
        </div>
        {items.length > 0 ? <Badge variant="secondary" className="shrink-0">{items.length} 条</Badge> : null}
      </div>

      <div className="mt-4 space-y-2.5">
        {status === "failed" && items.length === 0 ? (
          <p className="rounded-lg border border-dashed border-[#cbd9e8] bg-[#f8fafd] px-3.5 py-3 text-xs text-muted-foreground">
            核验未产出条目，可在上方任务面板重试。
          </p>
        ) : (
          items.map((item) => <VerificationRow key={item.id} item={item} />)
        )}
        {status === "partial" ? (
          <p className="flex items-start gap-1.5 text-[11px] leading-5 text-muted-foreground">
            <Info className="mt-0.5 size-3.5 shrink-0" />
            核验部分完成（超时或达到调用上限），已保留现有条目。
          </p>
        ) : null}
      </div>
    </section>
  );
}

function VerificationRow({ item }: { item: VerificationItem }) {
  const meta = VERIFY_STATUS_META[item.status] ?? { label: item.status, variant: "secondary" as const };
  return (
    <article className="rounded-xl border border-border bg-[#fbfcfe] p-3.5 text-xs">
      <div className="flex flex-wrap items-center gap-1.5">
        <EvidenceChip id={item.id} className="shrink-0" />
        <span className="min-w-0 flex-1 basis-40 text-[12.5px] leading-5 font-semibold text-foreground">
          {item.claim}
        </span>
        <Badge variant={meta.variant}>{meta.label}</Badge>
        {item.risk_level === "high" ? <Badge variant="destructive">高风险</Badge> : null}
        {item.risk_level === "medium" ? <Badge variant="warning">中风险</Badge> : null}
      </div>
      {item.note ? (
        <p className="mt-2 text-[11.5px] leading-6 text-muted-foreground">{item.note}</p>
      ) : null}
      {item.evidence.length > 0 ? (
        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 border-t border-border/80 pt-2">
          {item.evidence.map((e, i) => (
            <a
              key={`${e.url}-${i}`}
              href={e.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex max-w-full items-center gap-1 text-[11px] text-[#2b65a0] underline-offset-2 hover:text-primary hover:underline"
            >
              <span className="truncate">{e.title || e.url.replace(/^https?:\/\//, "").slice(0, 48)}</span>
              <ExternalLink className="size-3 shrink-0" />
            </a>
          ))}
        </div>
      ) : null}
    </article>
  );
}

function StartPanel({ detail }: { detail: InterviewDetail }) {
  if (detail.status !== "ready") return null;
  const researchBusy =
    detail.research_status === "pending" || detail.research_status === "running";
  return (
    <section className="overflow-hidden rounded-2xl border border-[#b9d4f6] bg-gradient-to-r from-[#edf5ff] via-[#f8fbff] to-white p-5 shadow-[var(--shadow-card)] sm:p-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-primary text-white shadow-[0_5px_14px_rgba(28,101,216,0.25)]">
            <MessageSquare className="size-[18px]" />
          </span>
          <div>
            <p className="text-[15px] font-semibold text-[#164576]">面试官已就绪</p>
            <p className="mt-1 max-w-xl text-xs leading-6 text-[#4f6c88]">
              {researchBusy
                ? "联网核验仍在进行，不阻塞开始面试；核验完成后会追加挑战提问方向。"
                : "初始化与核验均已结束，可以开始面试。"}
            </p>
          </div>
        </div>
        <Button asChild size="lg" className="shrink-0">
          <Link href={`/interview?id=${detail.id}`}>
            进入面试
            <ArrowRight />
          </Link>
        </Button>
      </div>
    </section>
  );
}

/* -------------------------------------------------------------------------- */
/* 小件：带标签的输入框 / 简单行编辑器                                          */
/* -------------------------------------------------------------------------- */
function FieldLabel({ children }: { children: ReactNode }) {
  return <span className="mb-1 block text-xs font-semibold text-[#52677f]">{children}</span>;
}

function LabeledInput({
  label,
  value,
  onChange,
  placeholder,
  disabled,
  inputMode,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  inputMode?: "url" | "text";
}) {
  return (
    <label className="block">
      <FieldLabel>{label}</FieldLabel>
      <Input
        value={value}
        disabled={disabled}
        placeholder={placeholder}
        inputMode={inputMode}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}

function SimpleListSection({
  title,
  headers,
  items,
  onChange,
  disabled,
}: {
  title: string;
  headers: string[];
  items: string[][];
  onChange: (rows: string[][]) => void;
  disabled?: boolean;
}) {
  const columns = headers.length;
  return (
    <section className="min-w-0 space-y-2.5">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-[13px] font-semibold text-foreground">
          {title} <span className="ml-1 font-normal text-muted-foreground">{items.length} 项</span>
        </h3>
        {!disabled ? (
          <Button
            type="button"
            variant="outline"
            size="xs"
            onClick={() => onChange([...items, new Array(columns).fill("")])}
          >
            <Plus />
            添加
          </Button>
        ) : null}
      </div>
      {items.length === 0 ? (
        <p className="rounded-xl border border-dashed border-[#c4d4e5] bg-[#f8fafd] px-3.5 py-3 text-xs text-muted-foreground">
          暂无{title}，解析时未从简历中识别到对应内容。
        </p>
      ) : (
        <div className="space-y-2">
          {items.map((row, rowIndex) => (
            <div
              key={rowIndex}
              className={cn(
                "grid grid-cols-2 gap-2 rounded-xl border border-border bg-[#fbfcfe] p-3",
                columns === 4
                  ? "sm:grid-cols-[1.05fr_1fr_1fr_1.4fr_auto]"
                  : "sm:grid-cols-[1fr_1fr_1.2fr_auto]",
              )}
            >
              {headers.map((header, colIndex) => (
                <Input
                  key={header}
                  value={row[colIndex] ?? ""}
                  disabled={disabled}
                  placeholder={header}
                  aria-label={`${title}第 ${rowIndex + 1} 项 ${header}`}
                  className="h-8 px-2.5 text-xs"
                  onChange={(e) => {
                    const next = items.map((r, i) =>
                      i === rowIndex ? r.map((c, j) => (j === colIndex ? e.target.value : c)) : r,
                    );
                    onChange(next);
                  }}
                />
              ))}
              {!disabled ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  aria-label={`删除${title}第 ${rowIndex + 1} 项`}
                  className="justify-self-end text-[#8a9cb1] hover:bg-[#fff0f1] hover:text-destructive"
                  onClick={() => onChange(items.filter((_, i) => i !== rowIndex))}
                >
                  <Trash2 />
                </Button>
              ) : null}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
