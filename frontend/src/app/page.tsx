"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  FileSearch,
  FileText,
  MessageSquare,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { PageHeader } from "@/components/page-header";
import { InterviewStatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api, getToken, setToken } from "@/lib/api";
import type { InterviewSummary, UserOut } from "@/types/api";

const JOURNEY = [
  { title: "简历与公开项目", desc: "画像 + F 证据" },
  { title: "背景核验与人设", desc: "联网结论 + C 证据" },
  { title: "五阶段模拟面试", desc: "作答核实 + V 证据" },
  { title: "评估报告与回放", desc: "评分、引文、改进计划" },
];

function hrefFor(interview: InterviewSummary): string {
  if (interview.status === "finished") return `/report?id=${interview.id}`;
  if (interview.status === "aborted") return `/replay?id=${interview.id}`;
  return ["ready", "queued", "running"].includes(interview.status)
    ? `/interview?id=${interview.id}`
    : `/prepare?id=${interview.id}`;
}

function primaryActionLabel(status: InterviewSummary["status"]): string {
  switch (status) {
    case "finished":
      return "查看报告";
    case "aborted":
      return "查看回放";
    case "awaiting_confirm":
      return "继续准备";
    case "preparing":
    case "initializing":
      return "查看进度";
    case "queued":
      return "查看排队";
    case "running":
      return "继续面试";
    default:
      return "进入面试";
  }
}

function formatDateTime(value: string): string {
  return new Date(value).toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

function InterviewIcon({ status }: { status: InterviewSummary["status"] }) {
  if (status === "finished") {
    return (
      <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-[#e7f6f1] text-[#188078]">
        <FileText className="size-[18px]" />
      </span>
    );
  }
  if (status === "awaiting_confirm") {
    return (
      <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-[#fff3df] text-[#a46513]">
        <FileSearch className="size-[18px]" />
      </span>
    );
  }
  if (["ready", "queued", "running"].includes(status)) {
    return (
      <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-[#e8f1ff] text-primary">
        <MessageSquare className="size-[18px]" />
      </span>
    );
  }
  return (
    <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-[#edf2f8] text-[#5e7894]">
      <Clock className="size-[18px]" />
    </span>
  );
}

export default function HomePage() {
  const router = useRouter();
  const [interviews, setInterviews] = useState<InterviewSummary[] | null>(null);
  const [me, setMe] = useState<UserOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<InterviewSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    try {
      const [list, user] = await Promise.all([
        api<InterviewSummary[]>("/interviews"),
        api<UserOut>("/users/me"),
      ]);
      setInterviews(list);
      setMe(user);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    }
  }, []);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    // setTimeout 把首拉取踢出 effect 同步段（react-hooks/set-state-in-effect）
    const timer = setTimeout(() => void load(), 0);
    return () => clearTimeout(timer);
  }, [load, router]);

  async function confirmDelete() {
    if (!deleteTarget) return;
    const target = deleteTarget;
    setDeleting(true);
    try {
      await api(`/interviews/${target.id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败");
    } finally {
      setDeleting(false);
      setDeleteTarget(null);
    }
  }

  function handleLogout() {
    setToken(null);
    router.replace("/login");
  }

  const total = interviews?.length ?? 0;
  const finished = interviews?.filter((item) => item.status === "finished") ?? [];
  const scored = finished.filter((item) => item.total_score != null);
  const averageScore = scored.length
    ? scored.reduce((sum, item) => sum + Number(item.total_score), 0) / scored.length
    : null;
  const latest = interviews?.[0];
  const displayName = me?.display_name || me?.username;

  return (
    <AppShell
      active="home"
      user={me}
      onLogout={handleLogout}
      breadcrumbs={[{ label: "工作区" }, { label: "训练台" }]}
      topRight={
        <span className="hidden items-center gap-1.5 text-[11px] text-muted-foreground sm:inline-flex">
          <span className="size-1.5 rounded-full bg-[#3c9c89]" />
          免费额度每日重置
        </span>
      }
    >
      <div className="space-y-5">
        <PageHeader
          title="训练台"
          description={
            displayName
              ? `欢迎回来，${displayName}。把项目讲清楚，把短板练出来。`
              : "上传简历，围绕真实项目完成一场有据可依的模拟面试。"
          }
          actions={
            <Button asChild size="lg">
              <Link href="/new">
                <Plus />
                开始一场新面试
              </Link>
            </Button>
          }
        />

        <section className="relative overflow-hidden rounded-2xl border border-[#cfdff5] bg-gradient-to-br from-white via-[#f7faff] to-[#edf4ff] p-6 shadow-[var(--shadow-card)] sm:p-7">
          <div className="grid gap-7 lg:grid-cols-[1.22fr_0.95fr] lg:items-center">
            <div className="min-w-0">
              <p className="eyebrow text-[#52749c]">YOUR NEXT INTERVIEW</p>
              <h2 className="mt-2.5 max-w-xl text-[25px] leading-[1.35] font-semibold tracking-[-0.025em] text-[#152f49] sm:text-[28px]">
                把项目讲清楚，
                <br className="hidden sm:block" />
                让准备更有方向。
              </h2>
              <p className="mt-3 max-w-lg text-[12.5px] leading-6 text-muted-foreground">
                上传简历后，系统会解析个人画像、寻找公开仓库，并围绕真实项目生成面试问题与可回查的评估报告。
              </p>
              <div className="mt-5 flex flex-wrap items-center gap-2.5">
                <Button asChild size="lg">
                  <Link href="/new">
                    上传简历，开始准备
                    <ArrowRight />
                  </Link>
                </Button>
                {latest ? (
                  <Button asChild variant="outline" size="lg">
                    <Link href={hrefFor(latest)}>查看最近一场</Link>
                  </Button>
                ) : null}
              </div>
            </div>

            <div className="rounded-xl border border-[#c9dcf6] bg-white/85 p-4 shadow-[0_8px_24px_rgba(39,99,185,0.07)]">
              <p className="eyebrow text-[10px]">从简历到复盘</p>
              <ol className="mt-2.5 space-y-0.5">
                {JOURNEY.map((step, index) => (
                  <li key={step.title} className="relative grid grid-cols-[24px_minmax(0,1fr)_auto] items-center gap-2.5 py-1.5">
                    {index < JOURNEY.length - 1 ? (
                      <span aria-hidden="true" className="absolute top-[30px] left-[11.5px] h-[14px] w-px bg-[#bdd3f0]" />
                    ) : null}
                    <span className="grid size-6 place-items-center rounded-[7px] bg-[#e8f1ff] text-[10px] font-bold text-[#1d62bb]">
                      {index + 1}
                    </span>
                    <span className="truncate text-[11.5px] font-semibold text-[#24445f]">{step.title}</span>
                    <span className="text-[10px] whitespace-nowrap text-[#7890a7]">{step.desc}</span>
                  </li>
                ))}
              </ol>
            </div>
          </div>
        </section>

        <div className="grid gap-4 md:grid-cols-3">
          <div className="panel p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="eyebrow">今日免费面试额度</span>
              <Clock className="size-4 text-[#7e94ac]" />
            </div>
            {me ? (
              me.has_custom_llm ? (
                <>
                  <div className="mt-2.5 flex items-baseline gap-1">
                    <span className="text-[23px] leading-none font-bold tracking-[-0.03em] text-[#177069]">不占额度</span>
                    <Badge variant="success" className="ml-1.5">自定义模型</Badge>
                  </div>
                  <p className="mt-3 text-[11px] text-muted-foreground">使用你自己的模型，不消耗每日免费场次。</p>
                </>
              ) : (
                <>
                  <div className="mt-2.5 flex items-baseline gap-1.5">
                    <span className="text-[30px] leading-none font-bold tracking-[-0.04em] text-foreground tabular-nums">
                      {me.quota_remaining}
                    </span>
                    <span className="text-xs text-muted-foreground">/ 4 场</span>
                  </div>
                  <div className="mt-3 flex gap-1.5" aria-label={`今日剩余 ${me.quota_remaining} 场，共 4 场`}>
                    {Array.from({ length: 4 }).map((_, index) => (
                      <span
                        key={index}
                        className={`h-1.5 flex-1 rounded-full ${index < me.quota_remaining ? "bg-primary" : "bg-[#dce5ef]"}`}
                      />
                    ))}
                  </div>
                  <p className="mt-2.5 text-[11px] text-muted-foreground">
                    今日已用 {me.quota_used} 场，免费额度至当日 24:00 重置。
                  </p>
                </>
              )
            ) : error ? (
              <p className="mt-3 text-sm text-muted-foreground">额度信息暂不可用</p>
            ) : (
              <div className="mt-3 space-y-2.5">
                <div className="skeleton h-7 w-24" />
                <div className="skeleton h-1.5 w-full" />
              </div>
            )}
          </div>

          <div className="panel p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="eyebrow">当前使用的模型</span>
              {me ? (
                <Badge variant={me.has_custom_llm ? "success" : "secondary"}>
                  {me.has_custom_llm ? "自定义模型" : "项目默认"}
                </Badge>
              ) : null}
            </div>
            {me ? (
              <>
                <div className="mt-2.5 truncate text-[23px] leading-tight font-semibold tracking-[-0.025em] text-foreground">
                  {me.has_custom_llm ? (me.llm_model ?? "已配置") : "项目默认模型"}
                </div>
                <p className="mt-3 text-[11px] text-muted-foreground">
                  {me.has_custom_llm
                    ? "解析、核验、面试与报告均使用你的模型配置。"
                    : "解析、核验、面试与报告使用项目统一模型。"}
                </p>
              </>
            ) : error ? (
              <p className="mt-3 text-sm text-muted-foreground">模型信息暂不可用</p>
            ) : (
              <div className="mt-3 space-y-2.5">
                <div className="skeleton h-7 w-36" />
                <div className="skeleton h-3 w-3/4" />
              </div>
            )}
          </div>

          <div className="panel p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="eyebrow">训练档案</span>
              <FileText className="size-4 text-[#7e94ac]" />
            </div>
            <div className="mt-2.5 flex items-baseline gap-1.5">
              <span className="text-[30px] leading-none font-bold tracking-[-0.04em] text-foreground tabular-nums">
                {interviews ? total : "—"}
              </span>
              <span className="text-xs text-muted-foreground">场记录</span>
            </div>
            <p className="mt-3 text-[11px] text-muted-foreground">
              {interviews
                ? total === 0
                  ? "上传一份简历，开始第一场模拟面试。"
                  : `已结束 ${finished.length} 场${
                      averageScore != null ? ` · 平均得分 ${averageScore.toFixed(1)}` : " · 暂无已评分报告"
                    }`
                : error
                  ? "历史记录暂不可用"
                  : "正在读取训练记录……"}
            </p>
          </div>
        </div>

        <section className="panel p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
            <div className="flex items-center gap-2.5">
              <h2 className="text-[15px] font-semibold tracking-[-0.01em]">历史面试</h2>
              {interviews ? <Badge variant="secondary">共 {total} 场</Badge> : null}
            </div>
            <span className="text-[11px] text-muted-foreground">按最近创建排序</span>
          </div>

          {error ? (
            <div
              role="alert"
              className="mt-4 flex flex-wrap items-center gap-3 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3.5 py-2.5 text-xs text-[#a3313a]"
            >
              <AlertCircle className="size-4 shrink-0" />
              <span className="min-w-0 flex-1">{error}</span>
              <Button variant="outline" size="xs" onClick={() => void load()}>
                重试
              </Button>
            </div>
          ) : null}

          {interviews === null && !error ? (
            <div className="mt-4 space-y-2.5" aria-label="正在加载历史面试">
              {Array.from({ length: 3 }).map((_, index) => (
                <div key={index} className="flex items-center gap-3 rounded-xl border border-border p-4">
                  <div className="skeleton size-10 shrink-0" />
                  <div className="min-w-0 flex-1 space-y-2">
                    <div className="skeleton h-3.5 w-1/3" />
                    <div className="skeleton h-3 w-1/2" />
                  </div>
                  <div className="skeleton h-8 w-20" />
                </div>
              ))}
            </div>
          ) : null}

          {interviews && interviews.length === 0 ? (
            <div className="mt-4 flex flex-col items-center rounded-xl border border-dashed border-[#bccde0] bg-[#f8fafd] px-6 py-12 text-center">
              <span className="grid size-12 place-items-center rounded-2xl bg-[#e8f1ff] text-primary">
                <FileText className="size-5" />
              </span>
              <p className="mt-3 text-sm font-semibold text-foreground">还没有面试记录</p>
              <p className="mt-1.5 max-w-md text-xs leading-6 text-muted-foreground">
                上传一份简历，开始第一场有据可依的模拟面试。系统会帮你整理画像、分析项目并定位需要加强的地方。
              </p>
              <Button asChild className="mt-4">
                <Link href="/new">
                  <Plus />
                  新建面试
                </Link>
              </Button>
            </div>
          ) : null}

          {interviews && interviews.length > 0 ? (
            <div className="mt-4 space-y-2.5">
              {interviews.map((interview) => {
                const href = hrefFor(interview);
                const meta = [
                  formatDateTime(interview.created_at),
                  ["ready", "queued", "running"].includes(interview.status) ? `当前第 ${interview.stage} / 5 阶段` : null,
                ]
                  .filter(Boolean)
                  .join(" · ");
                return (
                  <article
                    key={interview.id}
                    className="grid gap-3 rounded-xl border border-border bg-card p-3.5 transition-colors hover:border-[#b4cbea] hover:bg-[#fbfdff] sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:gap-4"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <InterviewIcon status={interview.status} />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <Link
                            href={href}
                            className="text-[13px] font-semibold text-foreground underline-offset-4 outline-none hover:text-primary hover:underline focus-visible:ring-2 focus-visible:ring-ring/40"
                          >
                            面试 #{interview.id}
                          </Link>
                          <InterviewStatusBadge status={interview.status} />
                          {interview.position ? (
                            <span className="text-xs text-muted-foreground">{interview.position}</span>
                          ) : null}
                        </div>
                        <p className="mt-1 text-[11px] text-muted-foreground">{meta}</p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 sm:justify-end">
                      {interview.total_score != null ? (
                        <div className="mr-1 text-right">
                          <span className="text-xl font-bold tracking-[-0.04em] text-foreground tabular-nums">
                            {Number(interview.total_score).toFixed(1)}
                          </span>
                          <span className="ml-1 text-[10px] text-muted-foreground">分</span>
                        </div>
                      ) : null}
                      <Button
                        asChild
                        size="sm"
                        variant={interview.status === "awaiting_confirm" ? "default" : "outline"}
                      >
                        <Link href={href}>
                          {primaryActionLabel(interview.status)}
                          <ArrowRight />
                        </Link>
                      </Button>
                      {interview.status === "finished" ? (
                        <Button asChild size="sm" variant="ghost">
                          <Link href={`/replay?id=${interview.id}`}>回放</Link>
                        </Button>
                      ) : null}
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        aria-label={`删除面试 ${interview.id}`}
                        title={`删除面试 ${interview.id}`}
                        className="text-[#8a9cb1] hover:bg-[#fff0f1] hover:text-destructive"
                        onClick={() => setDeleteTarget(interview)}
                      >
                        <Trash2 />
                      </Button>
                    </div>
                  </article>
                );
              })}
            </div>
          ) : null}

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3.5 text-[11px] text-muted-foreground">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="size-3.5" />
              简历原件保留 30 天，对话与报告可持续回看
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="size-3.5" />
              每项评分都附带可回查的依据
            </span>
          </div>
        </section>
      </div>

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open && !deleting) setDeleteTarget(null);
        }}
        title={`删除面试 #${deleteTarget?.id ?? ""}`}
        description="删除后，本场面试的对话记录、评估报告与简历原件将一并清除，且无法恢复。"
        confirmLabel={deleting ? "正在删除……" : "删除面试"}
        cancelLabel="保留记录"
        destructive
        busy={deleting}
        onConfirm={() => void confirmDelete()}
      />
    </AppShell>
  );
}
