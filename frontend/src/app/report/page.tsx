"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Download, History, LoaderCircle, Printer } from "lucide-react";
import Markdown from "react-markdown";
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer } from "recharts";
import { EvidenceContent } from "@/components/evidence-content";
import { InterviewRoute } from "@/components/interview-route";
import { Button } from "@/components/ui/button";
import { api, apiRequest } from "@/lib/api";
import { duration, STAGES } from "@/lib/interview";
import type { InterviewDetail, InterviewReport, ReportReferences } from "@/types/api";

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
  return (
    <main className="report mx-auto w-full max-w-4xl space-y-7 px-4 py-8 text-sm leading-relaxed [overflow-wrap:anywhere] sm:px-8 print:p-0">
      <nav className="flex flex-wrap items-center gap-2 print:hidden" aria-label="报告操作">
        <Button asChild variant="outline"><Link href="/">返回首页</Link></Button>
        <Button asChild variant="outline"><Link href={`/replay?id=${id}`}><History />面试回放</Link></Button>
        {report && <>
          <Button className="sm:ml-auto" variant="outline" disabled={busy} onClick={download}><Download />下载 Markdown</Button>
          <Button onClick={() => window.print()}><Printer />打印 / 保存 PDF</Button>
        </>}
      </nav>
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">面试评估报告 <span className="text-base text-muted-foreground">#{id}</span></h1>
        <p className="mt-1 text-xs text-muted-foreground">{report?.notice ?? "内容由 AI 生成，仅供训练参考"}</p>
      </header>
      {error && <div role="alert" className="space-y-2 text-destructive print:hidden">
        <p>{error}</p>
        {!report && <Button variant="outline" onClick={() => { setError(""); setRefresh((n) => n + 1); }}>重新加载</Button>}
      </div>}
      {report ? <ReportBody report={report} /> : !error && (
        <section className="space-y-3 rounded-xl border p-6" role="status">
          {detail && detail.status !== "finished" ? <p>本场尚未完成，暂时没有评估报告。</p>
            : detail?.report_status === "failed" ? <>
              <p>{warning?.message || "评估报告生成失败。"} 已保存的对话不受影响。</p>
              <Button disabled={busy} onClick={generate}>重新生成报告</Button>
            </> : <>
              <p className="flex items-center gap-2"><LoaderCircle className="size-4 animate-spin" />
                {!detail ? "正在读取报告……" : detail.report_status === "pending" ? "报告等待生成……" : "正在评估作答、核对引文……"}
              </p>
              <p className="text-muted-foreground">完成后会自动显示。你也可以先回放面试，稍后从首页查看报告。</p>
              {detail?.report_status === "pending" && <Button variant="outline" disabled={busy} onClick={generate}>生成报告</Button>}
            </>}
        </section>
      )}
    </main>
  );
}

function References({ item }: { item: ReportReferences }) {
  return (
    <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
      依据
      {[...item.message_ids, ...item.evidence_ids].map((key) => (
        <a key={key} className="rounded border px-2 py-0.5 hover:bg-muted hover:text-foreground" href={`#cite-${key}`}>
          {typeof key === "number" ? `消息 #${key}` : key}
        </a>
      ))}
    </div>
  );
}

function ReportBody({ report }: { report: InterviewReport }) {
  const { config, dimensions, total_score: score } = report;
  return (
    <>
      <section className="space-y-3 break-inside-avoid">
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
          {config && <span>{config.position} · {config.style} · 难度 {config.difficulty}</span>}
          <span>{report.started_at?.slice(0, 19).replace("T", " ") ?? "未记录"} 至 {report.ended_at?.slice(0, 19).replace("T", " ") ?? "未记录"}</span>
          {report.duration_s != null && <span>时长 {duration(report.duration_s)}</span>}
          <span>作答 {report.answer_count} 次</span>
        </div>
        <div className="grid items-center gap-4 rounded-xl border bg-muted/30 p-5 sm:grid-cols-2 print:grid-cols-2">
          <div className={`space-y-3 ${score == null ? "col-span-full" : ""}`}>
            {score == null ? <h2 className="text-lg font-semibold">材料不足，未评分</h2> : (
              <h2 className="flex items-baseline gap-2 font-medium">综合得分
                <strong className="text-4xl font-semibold tabular-nums text-teal-800">{score.toFixed(1)}</strong> / 100
              </h2>
            )}
            <Markdown allowedElements={["p", "strong", "em", "code", "br"]} unwrapDisallowed skipHtml>{report.summary}</Markdown>
          </div>
          {score != null && (
            <div className="h-64 min-w-0" role="img" aria-label="五维评分雷达图，满分 100，具体数值见维度评分">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={dimensions} outerRadius="62%">
                  <PolarGrid stroke="#cbd5e1" />
                  <PolarAngleAxis dataKey="label" tick={{ fontSize: 12, fill: "#334155" }} />
                  <PolarRadiusAxis domain={[0, 100]} tickCount={6} tick={false} axisLine={false} />
                  <Radar name="得分" dataKey="score" stroke="#0f766e" strokeWidth={2} fill="#0d9488" fillOpacity={0.2} dot isAnimationActive={false} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </section>
      {!!dimensions.length && <section className="space-y-3">
        <h2 className="text-lg font-semibold">维度评分</h2>
        {dimensions.map((d) => (
          <article key={d.key} className="rounded-xl border p-4">
            <h3 className="mb-2 flex items-baseline gap-3 font-semibold">
              {d.label}<span className="text-xs font-normal text-muted-foreground">权重 {Number((d.weight * 100).toFixed(2))}%</span>
              <span className="ml-auto text-lg tabular-nums text-teal-800">{d.score} 分</span>
            </h3>
            <p>{d.comment}</p>
            <References item={d} />
          </article>
        ))}
      </section>}
      {!!report.stage_performance.length && <section className="space-y-3">
        <h2 className="text-lg font-semibold">各阶段表现</h2>
        {report.stage_performance.map((stage) => (
          <article key={stage.stage} className="grid gap-2 sm:grid-cols-[7rem_1fr]">
            <h3 className="font-medium">{stage.stage}. {STAGES[stage.stage - 1]}</h3>
            <p>{stage.comment}</p>
          </article>
        ))}
      </section>}
      {!!report.issues.length && <section className="space-y-3">
        <h2 className="text-lg font-semibold">问题点</h2>
        {report.issues.map((issue, i) => (
          <article key={i} className="border-l-2 pl-4">
            <p>{issue.problem}</p>
            <References item={issue} />
          </article>
        ))}
      </section>}
      {!!report.improvement_plan.length && <section className="space-y-3">
        <h2 className="text-lg font-semibold">改进计划</h2>
        {report.improvement_plan.map((step, i) => (
          <article key={i} className="space-y-1 rounded-xl border p-4">
            <h3 className="font-semibold"><span className="mr-3 text-xs text-teal-800">优先级 {step.priority}</span>{step.problem}</h3>
            <p>{step.action}</p>
          </article>
        ))}
      </section>}
      {!!report.citations.length && <section className="space-y-3">
        <h2 className="text-lg font-semibold">引文与来源</h2>
        {report.citations.map((c) => (
          <article key={c.id} id={`cite-${c.id}`} className="scroll-mt-4 space-y-2 rounded-xl border p-4 target:border-teal-600 target:bg-teal-50/50">
            {c.kind === "message" ? <>
              <h3 className="flex flex-wrap items-center gap-x-2 text-xs font-medium text-muted-foreground">
                消息 #{c.id} · 第 {c.seq} 条 · {c.role === "candidate" ? "候选人" : "面试官"}
                {c.answer_duration_s != null && <span>作答 {duration(c.answer_duration_s)}</span>}
                <Link className="ml-auto underline print:hidden" href={`/replay?id=${report.interview_id}&message=${c.id}`}>回放上下文</Link>
              </h3>
              <blockquote className="whitespace-pre-wrap">{c.text}</blockquote>
            </> : <>
              <h3 className="text-xs font-medium text-muted-foreground">{c.id} · {{ finding: "项目分析", verification: "背景核验", answer: "回答核实" }[c.kind]}</h3>
              <EvidenceContent item={c} />
            </>}
          </article>
        ))}
      </section>}
    </>
  );
}
