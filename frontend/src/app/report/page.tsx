"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowRight, Download, History, Info, Loader2, Printer, RefreshCw } from "lucide-react";
import Markdown from "react-markdown";
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer } from "recharts";
import { AppShell } from "@/components/app-shell";
import { EvidenceContent } from "@/components/evidence-content";
import { evidenceChipClass, EVIDENCE_KIND_LABEL } from "@/components/evidence-chip";
import { InterviewRoute } from "@/components/interview-route";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api, apiRequest } from "@/lib/api";
import { duration, STAGES } from "@/lib/interview";
import { cn } from "@/lib/utils";
import type { InterviewDetail, InterviewReport, ReportReferences } from "@/types/api";

const REPORT_STATUS_LABELS: Record<string, string> = {
  pending: "报告等待生成",
  running: "报告生成中",
  done: "报告已完成",
  partial: "报告部分完成",
  failed: "报告生成失败",
};

const PRIORITY_META: Record<1 | 2 | 3, { label: string; className: string }> = {
  1: { label: "最高优先级", className: "border-[#efd4ad] bg-[#fff3df] text-[#895715]" },
  2: { label: "重要", className: "border-[#cbdcf5] bg-[#eaf3ff] text-[#1d5bad]" },
  3: { label: "持续改进", className: "border-[#d8e2ed] bg-[#f0f4f8] text-[#50677f]" },
};

function formatStamp(value: string | null | undefined): string {
  return value ? value.slice(0, 19).replace("T", " ") : "未记录";
}

export default function ReportPage() {
  return <InterviewRoute component={ReportView} />;
}

function ReportView({ id }: { id: string }) {
  const path = `/interviews/${id}`;
  const [report, setReport] = useState<InterviewReport | null>(null);
  const [detail, setDetail] = useState<InterviewDetail | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let cancelled = false;
    let timer: number;
    async function poll() {
      try {
        const current = await api<InterviewDetail>(path);
        if (cancelled) return;
        setDetail(current);
        if (current.status !== "finished" || current.report_status === "failed") return;
        if (current.report_status === "done" || current.report_status === "partial") {
          const saved = await api<InterviewReport>(`${path}/report`);
          if (!cancelled) setReport(saved);
        } else {
          timer = window.setTimeout(poll, 2000);
        }
      } catch (err) {
        if (!cancelled) setError((err as Error).message);
      }
    }
    void poll();
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [path, refresh]);

  async function generate() {
    setBusy(true);
    try {
      // 历史面试可能在报告功能上线前已结束，复用幂等的结束接口补派发。
      const route = detail?.report_status === "failed" ? "retry/report" : "finish";
      await api(`${path}/${route}`, { method: "POST" });
      setDetail(null);
      setRefresh((n) => n + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function download() {
    setBusy(true);
    setError("");
    try {
      const response = await apiRequest(`${path}/report.md`);
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = `interview-${id}.md`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const warning = detail?.warnings?.filter((w) => w.task === "report").at(-1);
  const config = report?.config ?? detail?.config ?? null;
  const metaText = report
    ? [
        config ? `${config.position} · ${config.style} · 难度 ${config.difficulty}` : null,
        `${formatStamp(report.started_at)} 至 ${formatStamp(report.ended_at)}`,
        report.duration_s != null ? `时长 ${duration(report.duration_s)}` : null,
        `作答 ${report.answer_count} 次`,
      ]
        .filter(Boolean)
        .join(" · ")
    : "内容由 AI 生成，仅供训练参考";

  return (
    <AppShell
      active="report"
      wide
      breadcrumbs={[{ label: "工作区", href: "/" }, { label: `评估报告 #${id}` }]}
      topRight={
        <div className="flex items-center gap-2">
          {detail ? (
            <span className="hidden text-[11px] text-muted-foreground sm:inline">
              {REPORT_STATUS_LABELS[detail.report_status] ?? detail.report_status}
            </span>
          ) : null}
          <Badge variant="outline">AI 生成</Badge>
        </div>
      }
    >
      <div className="report mx-auto w-full max-w-[1180px] space-y-5 print:max-w-none print:space-y-4">
        <PageHeader
          title="面试评估报告"
          titleAddon={<span className="text-[15px] font-medium text-muted-foreground">#{id}</span>}
          description={metaText}
          actions={
            <>
              <Button asChild variant="outline">
                <Link href={`/replay?id=${id}`}>
                  <History />
                  面试回放
                </Link>
              </Button>
              {report ? (
                <>
                  <Button variant="outline" disabled={busy} onClick={download}>
                    {busy ? <Loader2 className="animate-spin" /> : <Download />}
                    下载 Markdown
                  </Button>
                  <Button onClick={() => window.print()}>
                    <Printer />
                    打印 / 保存 PDF
                  </Button>
                </>
              ) : null}
            </>
          }
        />

        <p className="text-[11px] leading-5 text-muted-foreground print:hidden">
          {report?.notice ?? "内容由 AI 生成，仅供训练参考"}
        </p>

        {error ? (
          <div
            role="alert"
            className="flex flex-wrap items-center gap-2.5 rounded-xl border border-[#f0cdd0] bg-[#fff3f4] px-4 py-3 text-xs leading-5 text-[#a3313a] print:hidden"
          >
            <AlertCircle className="size-4 shrink-0" />
            <span className="min-w-0 flex-1">{error}</span>
            {!report ? (
              <Button
                variant="outline"
                size="xs"
                onClick={() => { setError(""); setRefresh((n) => n + 1); }}
              >
                <RefreshCw />
                重新加载
              </Button>
            ) : null}
          </div>
        ) : null}

        {report ? (
          <ReportBody report={report} />
        ) : !error ? (
          <section className="panel p-6 sm:p-8" role="status">
            {detail && detail.status !== "finished" ? (
              <div className="flex flex-col items-start gap-3">
                <span className="grid size-11 place-items-center rounded-xl bg-[#eef4fc] text-[#4e78a7]">
                  <Info className="size-5" />
                </span>
                <div>
                  <p className="text-sm font-semibold text-foreground">本场尚未完成，暂时没有评估报告</p>
                  <p className="mt-1 text-xs leading-6 text-muted-foreground">
                    完成面试后，系统会自动生成附引文的评估报告。你可以先继续完成剩余问题。
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button asChild>
                    <Link href={`/interview?id=${id}`}>
                      继续面试
                      <ArrowRight />
                    </Link>
                  </Button>
                  <Button asChild variant="outline">
                    <Link href={`/replay?id=${id}`}>查看回放</Link>
                  </Button>
                </div>
              </div>
            ) : detail?.report_status === "failed" ? (
              <div>
                <div className="flex items-start gap-3">
                  <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-[#fff0f1] text-[#b43c44]">
                    <AlertCircle className="size-5" />
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-foreground">评估报告生成失败</p>
                    <p className="mt-1 text-xs leading-6 text-muted-foreground">
                      {warning?.message || "评估报告生成失败。"} 已保存的对话不受影响。
                    </p>
                  </div>
                </div>
                <Button className="mt-4" disabled={busy} onClick={generate}>
                  {busy ? <Loader2 className="animate-spin" /> : <RefreshCw />}
                  重新生成报告
                </Button>
              </div>
            ) : (
              <div className="flex items-start gap-3">
                <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-[#eaf3ff] text-primary">
                  <Loader2 className="size-5 animate-spin" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-foreground">
                    {!detail
                      ? "正在读取报告……"
                      : detail.report_status === "pending"
                        ? "报告等待生成……"
                        : "正在评估作答、核对引文……"}
                  </p>
                  <p className="mt-1 text-xs leading-6 text-muted-foreground">
                    完成后会自动显示。你也可以先回放面试，稍后从首页查看报告。
                  </p>
                  <div className="mt-4 flex flex-wrap gap-2">
                    {detail?.report_status === "pending" ? (
                      <Button variant="outline" disabled={busy} onClick={generate}>
                        {busy ? <Loader2 className="animate-spin" /> : null}
                        生成报告
                      </Button>
                    ) : null}
                    <Button asChild variant="ghost">
                      <Link href={`/replay?id=${id}`}>
                        <History />
                        先回放面试
                      </Link>
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </section>
        ) : null}
      </div>
    </AppShell>
  );
}

function References({ item }: { item: ReportReferences }) {
  const hasRefs = item.message_ids.length > 0 || item.evidence_ids.length > 0;
  if (!hasRefs) return null;
  return (
    <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[10.5px] text-muted-foreground">
      <span>依据</span>
      {item.message_ids.map((key) => (
        <a key={`message-${key}`} href={`#cite-${key}`} className="reference-chip">
          消息 #{key}
        </a>
      ))}
      {item.evidence_ids.map((key) => (
        <a
          key={`evidence-${key}`}
          href={`#cite-${key}`}
          className={evidenceChipClass(String(key), "transition hover:brightness-95")}
        >
          {key}
        </a>
      ))}
    </div>
  );
}

function ReportBody({ report }: { report: InterviewReport }) {
  const { config, dimensions, total_score: score } = report;
  const strongest = dimensions.length ? dimensions.reduce((best, item) => (item.score > best.score ? item : best)) : null;
  const weakest = dimensions.length ? dimensions.reduce((low, item) => (item.score < low.score ? item : low)) : null;

  return (
    <div className="space-y-5 print:space-y-4">
      <section className="grid gap-4 lg:grid-cols-[minmax(0,0.94fr)_minmax(0,1.06fr)] lg:items-stretch">
        <article className="relative flex flex-col justify-between overflow-hidden rounded-2xl bg-gradient-to-br from-[#11314e] via-[#174264] to-[#1e516c] p-5 text-white shadow-[0_12px_32px_rgba(17,49,78,0.18)] sm:p-6">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[10px] font-bold tracking-[0.14em] text-[#a9cde7]">OVERALL SCORE / 综合得分</span>
              {config ? (
                <span className="rounded-md border border-white/15 bg-white/10 px-2 py-1 text-[10.5px] text-[#d7e8f6]">
                  {config.position} · {config.style} · 难度 {config.difficulty}
                </span>
              ) : null}
            </div>

            {score == null ? (
              <div className="mt-4">
                <p className="text-[24px] leading-tight font-semibold tracking-[-0.02em]">材料不足，未评分</p>
                <p className="mt-1.5 text-[11.5px] text-[#b6d3e8]">本场未形成足够的可回查作答依据。</p>
              </div>
            ) : (
              <div className="mt-3 flex items-end gap-1.5">
                <span className="text-[62px] leading-[0.95] font-bold tracking-[-0.06em] text-white tabular-nums sm:text-[68px]">
                  {score.toFixed(1)}
                </span>
                <span className="mb-1 text-xs text-[#b5d3e9]">/ 100</span>
              </div>
            )}

            <div className="mt-4 text-[12.5px] leading-7 text-[#dcebf7] [&_p]:m-0 [&_strong]:font-semibold [&_strong]:text-white">
              <Markdown allowedElements={["p", "strong", "em", "code", "br"]} unwrapDisallowed skipHtml>
                {report.summary}
              </Markdown>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-white/10 pt-3.5 text-[10.5px] text-[#bcd5e9]">
            <span>{report.answer_count} 次作答</span>
            {report.duration_s != null ? (
              <>
                <span aria-hidden="true">·</span>
                <span>时长 {duration(report.duration_s)}</span>
              </>
            ) : null}
            {score != null ? (
              <>
                <span aria-hidden="true">·</span>
                <span>按五维权重统一计算</span>
              </>
            ) : null}
          </div>
        </article>

        <article className="panel p-4 sm:p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-[13.5px] font-semibold tracking-[-0.01em] text-foreground">五维能力画像</h2>
              <p className="mt-0.5 text-[11px] text-muted-foreground">满分 100 · 图表用于概览，具体分数见下方评分</p>
            </div>
            <Badge variant="info" className="shrink-0">加权总分</Badge>
          </div>

          {dimensions.length > 0 ? (
            <>
              <div
                className="mt-1 h-[252px] w-full min-w-0"
                role="img"
                aria-label={`五维能力雷达图，满分 100：${dimensions.map((d) => `${d.label} ${d.score}`).join("，")}`}
              >
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={dimensions} outerRadius="62%">
                    <PolarGrid stroke="#d5e1ed" />
                    <PolarAngleAxis dataKey="label" tick={{ fontSize: 11, fill: "#405872" }} />
                    <PolarRadiusAxis domain={[0, 100]} tickCount={6} tick={false} axisLine={false} />
                    <Radar
                      name="得分"
                      dataKey="score"
                      stroke="#1c65d8"
                      strokeWidth={2}
                      fill="#4d89df"
                      fillOpacity={0.22}
                      dot={{ r: 3, fill: "#1c65d8", strokeWidth: 1.5, stroke: "#ffffff" }}
                      isAnimationActive={false}
                    />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
              {strongest && weakest ? (
                <div className="rounded-lg border border-border bg-[#f8fafd] px-3.5 py-2.5 text-[11px] leading-5 text-muted-foreground">
                  当前较强：<b className="font-semibold text-foreground">{strongest.label}</b>
                  <span className="mx-1.5 text-[#b3c2d2]">·</span>
                  下一重点：<b className="font-semibold text-foreground">{weakest.label}</b>
                </div>
              ) : null}
            </>
          ) : (
            <div className="mt-4 rounded-xl border border-dashed border-[#c5d5e6] bg-[#f8fafd] px-4 py-8 text-center text-xs text-muted-foreground">
              材料不足，暂无五维评分。
            </div>
          )}
        </article>
      </section>

      <section aria-label="维度评分">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <h2 className="text-[16px] font-semibold tracking-[-0.015em] text-foreground">维度评分</h2>
          <span className="text-[11px] text-muted-foreground">每项都有原文依据，点击依据可定位引文</span>
        </div>
        {dimensions.length > 0 ? (
          <div className="grid gap-3 md:grid-cols-2">
            {dimensions.map((d, index) => (
              <article
                key={d.key}
                className={cn(
                  "panel p-4",
                  dimensions.length % 2 === 1 && index === dimensions.length - 1 && "md:col-span-2",
                )}
              >
                <div className="flex items-center justify-between gap-3">
                  <h3 className="text-[13px] font-semibold text-foreground">
                    {d.label}
                    <span className="ml-1.5 text-[10.5px] font-normal text-muted-foreground">
                      权重 {Number((d.weight * 100).toFixed(2))}%
                    </span>
                  </h3>
                  <span className="text-[24px] leading-none font-bold tracking-[-0.04em] text-[#154c81] tabular-nums">
                    {d.score}
                    <span className="ml-1 text-[10.5px] font-normal text-muted-foreground">分</span>
                  </span>
                </div>
                <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-[#e6edf5]">
                  <div
                    className="h-full rounded-full bg-primary"
                    style={{ width: `${Math.max(0, Math.min(100, d.score))}%` }}
                  />
                </div>
                <p className="mt-3 text-xs leading-6 text-[#405b76]">{d.comment}</p>
                <References item={d} />
              </article>
            ))}
          </div>
        ) : (
          <p className="panel p-4 text-xs text-muted-foreground">本场未形成有效的五维评分。</p>
        )}
      </section>

      <div className="grid gap-5 lg:grid-cols-[1.02fr_0.98fr] lg:items-start">
        <section className="panel p-5 sm:p-6" aria-label="改进计划">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-[16px] font-semibold tracking-[-0.015em] text-foreground">优先改进计划</h2>
            {report.improvement_plan.length > 0 ? (
              <Badge variant="warning">{report.improvement_plan.length} 项行动</Badge>
            ) : null}
          </div>
          {report.improvement_plan.length > 0 ? (
            <div className="mt-3.5 space-y-3">
              {report.improvement_plan.map((step, i) => {
                const priority = PRIORITY_META[step.priority] ?? PRIORITY_META[3];
                return (
                  <article
                    key={`${step.problem}-${i}`}
                    className={cn(
                      "rounded-xl border p-4",
                      step.priority === 1 ? "border-[#eed7b5] bg-[#fffbf5]" : "border-border bg-[#fbfcfe]",
                    )}
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={cn("rounded-md border px-2 py-0.5 text-[10px] font-semibold", priority.className)}>
                        优先级 {step.priority} · {priority.label}
                      </span>
                      <h3 className="text-[12.5px] leading-5 font-semibold text-foreground">{step.problem}</h3>
                    </div>
                    <p className="mt-2 text-xs leading-6 text-[#405a74]">
                      <span className="font-semibold text-[#295481]">下一步怎么做：</span>
                      {step.action}
                    </p>
                  </article>
                );
              })}
            </div>
          ) : (
            <p className="mt-3.5 rounded-xl border border-dashed border-[#c5d5e6] bg-[#f8fafd] px-4 py-5 text-xs leading-6 text-muted-foreground">
              本场暂未给出具体的改进计划。可以先从维度评分和问题点中挑选一项，在下一场面试前针对性练习。
            </p>
          )}
        </section>

        <div className="space-y-5">
          {report.stage_performance.length > 0 ? (
            <section className="panel p-5" aria-label="各阶段表现">
              <h2 className="text-[15px] font-semibold tracking-[-0.01em] text-foreground">各阶段表现</h2>
              <div className="mt-2.5">
                {report.stage_performance.map((stage) => (
                  <article
                    key={stage.stage}
                    className="grid gap-1 border-b border-border/75 py-2.5 text-xs leading-6 last:border-b-0 sm:grid-cols-[104px_minmax(0,1fr)] sm:gap-3"
                  >
                    <h3 className="font-semibold text-[#3c5f80]">
                      {stage.stage}. {STAGES[stage.stage - 1]}
                    </h3>
                    <p className="text-[#405a74]">{stage.comment}</p>
                  </article>
                ))}
              </div>
            </section>
          ) : null}

          {report.issues.length > 0 ? (
            <section className="panel p-5" aria-label="问题点">
              <h2 className="text-[15px] font-semibold tracking-[-0.01em] text-foreground">问题点</h2>
              <div className="mt-3 space-y-3.5">
                {report.issues.map((issue, i) => (
                  <article key={i} className="border-l-2 border-[#95b4d7] pl-3.5">
                    <p className="text-xs leading-6 text-[#36536f]">{issue.problem}</p>
                    <References item={issue} />
                  </article>
                ))}
              </div>
            </section>
          ) : null}
        </div>
      </div>

      <section aria-label="引文与来源">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-[16px] font-semibold tracking-[-0.015em] text-foreground">引文与来源</h2>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              引文均来自本场真实消息或 F / C / V 证据，点击消息引文可回到回放中的具体上下文。
            </p>
          </div>
          {report.citations.length > 0 ? (
            <Badge variant="secondary">{report.citations.length} 条</Badge>
          ) : null}
        </div>

        {report.citations.length > 0 ? (
          <div className="space-y-3">
            {report.citations.map((c) => (
              <article
                key={`${c.kind}-${c.id}`}
                id={`cite-${c.id}`}
                className="scroll-mt-24 rounded-xl border border-border bg-card p-4 shadow-[var(--shadow-card)] transition-[border-color,background-color,box-shadow] target:border-[#2f8cb8] target:bg-[#f2f9fd] target:ring-2 target:ring-[#2f8cb8]/15"
              >
                {c.kind === "message" ? (
                  <>
                    <h3 className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-muted-foreground">
                      <span className="reference-chip">消息 #{c.id}</span>
                      <span>第 {c.seq} 条</span>
                      <span aria-hidden="true">·</span>
                      <span>{c.role === "candidate" ? "候选人" : "面试官"}</span>
                      {c.answer_duration_s != null ? (
                        <>
                          <span aria-hidden="true">·</span>
                          <span>作答 {duration(c.answer_duration_s)}</span>
                        </>
                      ) : null}
                      <Link
                        href={`/replay?id=${report.interview_id}&message=${c.id}`}
                        className="ml-auto inline-flex items-center gap-1 text-[11px] font-semibold text-primary underline-offset-2 hover:underline print:hidden"
                      >
                        回放上下文
                        <ArrowRight className="size-3.5" />
                      </Link>
                    </h3>
                    <blockquote className="mt-2.5 rounded-r-md border-l-2 border-[#a6bdd6] bg-[#f6f9fc] px-3.5 py-3 text-xs leading-6 whitespace-pre-wrap text-[#2f4b68]">
                      {c.text}
                    </blockquote>
                  </>
                ) : (
                  <>
                    <h3 className="mb-2.5 text-[11px] font-semibold tracking-[0.04em] text-muted-foreground">
                      {EVIDENCE_KIND_LABEL[c.kind]}
                    </h3>
                    <EvidenceContent item={c} className="text-xs" />
                  </>
                )}
              </article>
            ))}
          </div>
        ) : (
          <p className="panel p-4 text-xs text-muted-foreground">本报告暂无引文。</p>
        )}
      </section>

      <div className="flex items-center justify-center gap-1.5 border-t border-border pt-4 text-[11px] text-muted-foreground print:border-t print:border-[#cbd5e1]">
        <Info className="size-3.5" />
        <span>{report.notice}</span>
      </div>
    </div>
  );
}
