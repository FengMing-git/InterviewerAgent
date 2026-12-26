"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  History,
  Info,
  Loader2,
  MessageSquare,
  RotateCcw,
  Send,
  ShieldCheck,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { EvidenceContent } from "@/components/evidence-content";
import { evidenceChipClass } from "@/components/evidence-chip";
import { InterviewRoute } from "@/components/interview-route";
import { PageHeader } from "@/components/page-header";
import { Stepper } from "@/components/stepper";
import { InterviewStatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";
import { duration, evidenceIndex, STAGES } from "@/lib/interview";
import { postStream } from "@/lib/sse";
import { cn } from "@/lib/utils";
import type {
  AnswerRequest,
  AnswerVerification,
  EvidenceCitation,
  InterviewDetail,
  InterviewMessage,
  StopGenerationResponse,
} from "@/types/api";

const DIFFICULTY_LABELS: Record<number, string> = { 1: "基础", 2: "进阶", 3: "挑战" };
const STAGE_TIPS = [
  "简要介绍教育背景、技术方向，以及最有代表性的项目。",
  "讲清你的职责、关键实现和取舍，尽量对应到公开仓库中的具体模块。",
  "先给结论，再解释原理、边界和替代方案，让推理过程清晰可查。",
  "面对与简历或公开信息不一致的描述，直接说明事实与上下文。",
  "总结本场表现，也可以向面试官提出你想进一步了解的问题。",
];

function verificationCitation(item: AnswerVerification): EvidenceCitation {
  return {
    kind: "answer",
    id: item.id,
    text: item.note,
    status: item.status,
    sources: item.evidence,
  };
}

export default function InterviewPage() {
  return <InterviewRoute component={InterviewRoom} />;
}

function MessageBubble({
  message,
  personaName,
  evidence,
}: {
  message: InterviewMessage;
  personaName: string;
  evidence: Map<string, EvidenceCitation>;
}) {
  const [openKey, setOpenKey] = useState<string | null>(null);
  const candidate = message.role === "candidate";
  const evidenceIds = message.evidence_ids ?? [];
  const stageName = message.stage ? STAGES[message.stage - 1] : null;

  function toggleEvidence(key: string) {
    setOpenKey((previous) => (previous === key ? null : key));
  }

  return (
    <article className={cn("flex items-start gap-2.5", candidate && "flex-row-reverse")}>
      <span
        className={cn(
          "grid size-8 shrink-0 place-items-center rounded-[9px] text-[11px] font-bold",
          candidate ? "bg-[#dcefe8] text-[#17766e]" : "bg-[#e3eefc] text-[#2465b5]",
        )}
        aria-hidden="true"
      >
        {candidate ? "我" : personaName.slice(0, 1)}
      </span>

      <div className={cn("min-w-0 max-w-[92%]", candidate && "flex flex-col items-end")}>
        <div
          className={cn(
            "mb-1.5 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-[10.5px] text-muted-foreground",
            candidate && "justify-end",
          )}
        >
          <span className="text-xs font-semibold text-foreground">{candidate ? "你" : personaName}</span>
          {stageName ? <span>第 {message.stage} 阶段 · {stageName}</span> : null}
          {message.is_followup ? (
            <span className="rounded bg-[#e8f0ff] px-1.5 py-0.5 text-[10px] font-semibold text-[#315aa9]">追问</span>
          ) : null}
          {message.answer_duration_s != null ? <span>作答 {duration(message.answer_duration_s)}</span> : null}
        </div>

        <div
          className={cn(
            "rounded-2xl border px-4 py-3 text-[13px] leading-[1.85] break-words whitespace-pre-wrap",
            candidate
              ? "rounded-tr-[4px] border-[#cfe6dd] bg-[#eef9f5] text-[#20473f]"
              : "rounded-tl-[4px] border-[#e0e9f3] bg-[#f6f9fc] text-[#213a55]",
          )}
        >
          {message.content}
        </div>

        {!candidate && evidenceIds.length > 0 ? (
          <div className="mt-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[10.5px] font-medium text-muted-foreground">提问依据</span>
              {evidenceIds.map((key) => (
                <button
                  key={key}
                  type="button"
                  aria-expanded={openKey === key}
                  aria-controls={`evidence-${message.id}-${key}`}
                  className={cn(evidenceChipClass(key), "cursor-pointer outline-none transition-shadow hover:shadow-[0_0_0_2px_rgba(28,101,216,0.12)] focus-visible:ring-2 focus-visible:ring-ring/40")}
                  onClick={() => toggleEvidence(key)}
                >
                  {key}
                </button>
              ))}
              <span className="text-[10px] text-muted-foreground">点击查看依据</span>
            </div>
            {openKey && evidenceIds.includes(openKey) ? (
              <div
                id={`evidence-${message.id}-${openKey}`}
                className="mt-2 w-full max-w-[580px] rounded-xl border border-[#d2e0ee] bg-card p-3.5 text-left shadow-[var(--shadow-card)]"
              >
                {evidence.get(openKey) ? (
                  <EvidenceContent item={evidence.get(openKey)!} className="text-xs" />
                ) : (
                  <p className="text-xs text-muted-foreground">该证据暂不可用。</p>
                )}
              </div>
            ) : null}
          </div>
        ) : null}

        {candidate && message.verify_result ? (
          <div className="mt-2.5 w-full max-w-[580px] rounded-xl border border-[#c9e4d9] bg-[#f5fcf9] p-3.5 text-left">
            <p className="mb-2 flex items-center gap-1.5 text-[10.5px] font-semibold tracking-[0.04em] text-[#37726c]">
              <ShieldCheck className="size-3.5" />
              回答核实
            </p>
            <EvidenceContent item={verificationCitation(message.verify_result)} className="text-xs" />
          </div>
        ) : null}
      </div>
    </article>
  );
}

function InterviewRoom({ id }: { id: string }) {
  const router = useRouter();
  const path = `/interviews/${id}`;
  const [detail, setDetail] = useState<InterviewDetail | null>(null);
  const [messages, setMessages] = useState<InterviewMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [retry, setRetry] = useState<AnswerRequest | null>(null);
  const [busy, setBusy] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [status, setStatus] = useState("");
  const [syncing, setSyncing] = useState(false);
  const [preview, setPreview] = useState("");
  const [stage, setStage] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [queuePaused, setQueuePaused] = useState(false);
  const [finishConfirmOpen, setFinishConfirmOpen] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const started = useRef(0);
  const activeController = useRef<AbortController | null>(null);
  const stopRequested = useRef(false);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const last = messages.at(-1);
  const inProgress = busy || syncing || detail?.generating;
  const pending = last?.role === "candidate" ? last : null;

  const sync = useCallback(async () => {
    const detail = await api<InterviewDetail>(path);
    const messages = await api<InterviewMessage[]>(`${path}/messages`);
    setDetail(detail);
    setMessages(messages);
    setRetry((previous) => previous && messages.some((m, i) =>
      m.client_msg_id === previous.client_msg_id && messages[i + 1]?.role === "interviewer",
    ) ? null : previous);
  }, [path]);

  useEffect(() => {
    const timer = window.setTimeout(() => void sync().catch((err: Error) => setError(err.message)), 0);
    return () => window.clearTimeout(timer);
  }, [sync]);

  useEffect(() => {
    if (busy || !detail?.generating) return;
    let cancelled = false;
    let timer: number;
    async function poll() {
      try {
        await sync();
      } catch (err) {
        if (!cancelled) {
          setError((err as Error).message);
          timer = window.setTimeout(poll, 2000);
        }
      }
    }
    timer = window.setTimeout(poll, 1200);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [busy, detail, sync]);

  // 面试进行中展示本场用时；数据来自现有 started_at，不额外请求接口。
  useEffect(() => {
    if (detail?.status !== "running" || !detail.started_at) return;
    const startedAt = new Date(detail.started_at).getTime();
    const tick = () => setElapsed(Math.max(0, Math.floor((Date.now() - startedAt) / 1000)));
    const first = window.setTimeout(tick, 0);
    const timer = window.setInterval(tick, 1000);
    return () => { window.clearTimeout(first); window.clearInterval(timer); };
  }, [detail?.status, detail?.started_at]);

  // 新消息或流式预览出现时，将对话区滚动到底部（只影响内部滚动容器）。
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ block: "nearest" });
  }, [messages.length, preview, busy, status]);

  const perform = useCallback(async (action: "start" | "answers" | "skip" | "finish", body?: AnswerRequest) => {
    if (inProgress) return;
    setBusy(true);
    setError("");
    setStatus(action === "finish" ? "正在结束面试……" : "请求处理中……");
    stopRequested.current = false;
    const controller = new AbortController();
    activeController.current = controller;
    let finished = false;
    try {
      if (action === "finish") {
        await api(`${path}/finish`, { method: "POST" });
        finished = true;
      } else {
        await postStream(`${path}/${action}`, body, ({ event, data }) => {
          if (event === "done") finished = data.interview_status === "finished";
          if (event === "stage") setStage(data.stage);
          if (event === "status") setStatus(data.text);
          if (event === "token") {
            setStatus("");
            setPreview((value) => value + data.text);
          }
        }, controller.signal);
      }
      if (action === "answers") {
        setDraft("");
        setRetry(null);
      }
      started.current = 0;
      if (finished) router.push(`/report?id=${id}`);
      if (action === "start") setQueuePaused(false);
    } catch (err) {
      // 主动停止时本地读取被 abort 属于预期；真正的取消状态由后端 /stop 保证。
      if ((err as Error).name !== "AbortError" && !stopRequested.current) {
        setError((err as Error).message);
        if ((err as { code?: number }).code === 42902) setQueuePaused(true);
      }
    } finally {
      if (activeController.current === controller) activeController.current = null;
      await sync().catch((err: Error) => setError(err.message));
      setBusy(false);
      setStopping(false);
      setStatus("");
      setPreview("");
      setStage(null);
    }
  }, [inProgress, path, id, router, sync]);

  // 排队状态合理轮询：每 3 秒重新调用 start，有空位时自动进入 running。
  const queued = detail?.status === "queued";
  useEffect(() => {
    if (!queued || busy || syncing || queuePaused) return;
    const timer = window.setTimeout(() => void perform("start"), 3000);
    return () => window.clearTimeout(timer);
  }, [queued, busy, syncing, queuePaused, perform]);

  async function stopGeneration() {
    if (stopping) return;
    setStopping(true);
    stopRequested.current = true;
    setError("");
    try {
      await api<StopGenerationResponse>(`${path}/stop`, { method: "POST" });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      // 断开本地 SSE 等待；后台旧任务返回后会因 generation 失效而丢弃结果。
      activeController.current?.abort();
      await sync().catch((err: Error) => setError(err.message));
      setStopping(false);
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    const body = pending?.client_msg_id ? {
      content: pending.content, client_msg_id: pending.client_msg_id,
    } : retry ?? {
      content: draft.trim(),
      client_msg_id: crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(new Uint8Array(16)),
        (byte) => byte.toString(16).padStart(2, "0")).join(""),
      answer_duration_s: started.current ? Math.round((Date.now() - started.current) / 1000) : undefined,
    };
    if (!body.content || inProgress) return;
    setRetry(body);
    void perform("answers", body);
  }

  function syncConversation() {
    if (busy || syncing) return;
    setSyncing(true);
    void sync()
      .then(() => setError(""))
      .catch((err: Error) => setError(err.message))
      .finally(() => setSyncing(false));
  }

  const evidence = evidenceIndex(detail, messages);
  const personaName = detail?.persona?.name || "面试官";
  const running = detail?.status === "running";
  const activeStage = stage ?? detail?.stage ?? 1;
  const generating = Boolean(detail?.generating || (busy && !syncing));
  const finishedStatus = detail?.status === "finished" || detail?.status === "aborted";
  const stageCurrent = detail?.status === "finished" ? STAGES.length + 1 : activeStage;
  const configText = detail?.config
    ? `${detail.config.position} · ${detail.config.style} · 难度 ${DIFFICULTY_LABELS[detail.config.difficulty] ?? detail.config.difficulty}`
    : null;
  const stageTip = STAGE_TIPS[Math.min(Math.max(activeStage, 1), STAGES.length) - 1];

  return (
    <AppShell
      active="interview"
      wide
      breadcrumbs={[{ label: "工作区", href: "/" }, { label: `面试 #${id}` }]}
      topRight={
        running && detail?.started_at ? (
          <span className="hidden items-center gap-1.5 font-mono text-[11px] text-muted-foreground tabular-nums sm:inline-flex">
            <Clock className="size-3.5" />
            {duration(elapsed)}
          </span>
        ) : null
      }
    >
      <div className="space-y-4">
        <PageHeader
          title="模拟面试"
          titleAddon={detail ? <InterviewStatusBadge status={detail.status} /> : null}
          description={configText ? `${personaName} · ${configText}` : "正在读取本场面试信息……"}
          actions={
            <Button variant="outline" asChild>
              <Link href="/">返回训练台</Link>
            </Button>
          }
        />

        {detail ? (
          <Stepper steps={STAGES} current={stageCurrent} ariaLabel="面试阶段" />
        ) : (
          <div className="skeleton h-12 w-full" />
        )}

        {queued ? (
          <div className="warn-note flex items-start gap-2.5 px-4 py-3.5 text-xs leading-6" role="status">
            <Clock className="mt-1 size-4 shrink-0" />
            <div>
              <p className="font-semibold">
                当前面试人数已满，已进入排队{detail?.queue_position ? `（第 ${detail.queue_position} 位）` : ""}。
              </p>
              <p>系统将自动重试，有空位时继续开始面试；排队期间不消耗免费额度。</p>
            </div>
          </div>
        ) : null}

        <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_278px] xl:items-start">
          <section
            aria-label="面试对话"
            className="panel flex min-h-[540px] min-w-0 flex-col overflow-hidden"
          >
            <header className="flex items-center justify-between gap-3 border-b border-border px-4 py-3.5 sm:px-5">
              <div className="flex min-w-0 items-center gap-2.5">
                <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-gradient-to-br from-[#236dc9] to-[#5498e1] text-white shadow-[0_5px_14px_rgba(35,105,194,0.2)]">
                  <MessageSquare className="size-[17px]" />
                </span>
                <div className="min-w-0">
                  <p className="truncate text-[13px] font-semibold text-foreground">
                    {detail?.persona ? `${personaName} · 技术面试官` : "AI 面试官"}
                  </p>
                  <p className="mt-0.5 truncate text-[10.5px] text-muted-foreground">
                    {configText ?? "等待读取面试配置"}
                  </p>
                </div>
              </div>
              <Badge variant="success" className="shrink-0">AI 面试官</Badge>
            </header>

            <div
              className="max-h-[60vh] min-h-[340px] flex-1 space-y-5 overflow-y-auto px-4 py-5 sm:px-6 sm:py-6"
              aria-live="polite"
            >
              {!messages.length && !preview ? (
                <div className="flex h-full min-h-[280px] flex-col items-center justify-center rounded-xl border border-dashed border-[#c5d5e6] bg-[#fafcff] px-6 py-10 text-center">
                  <span className="grid size-12 place-items-center rounded-2xl bg-[#e7f1ff] text-primary">
                    <MessageSquare className="size-5" />
                  </span>
                  <p className="mt-3 text-sm font-semibold text-foreground">
                    {queued ? "正在排队等待开始" : detail?.status === "ready" ? "面试官已就绪" : "暂无对话"}
                  </p>
                  <p className="mt-1.5 max-w-sm text-xs leading-6 text-muted-foreground">
                    {queued
                      ? "系统会自动检查空位，有空位时继续开始面试；排队期间不消耗免费额度。"
                      : detail?.status === "ready"
                        ? "点击下方“开始面试”，面试官会先做开场，再根据你的回答推进五个阶段。"
                        : "开始面试后，面试官会围绕你的简历与公开项目展开提问。"}
                  </p>
                </div>
              ) : null}

              {messages.map((message) => (
                <MessageBubble key={message.id} message={message} personaName={personaName} evidence={evidence} />
              ))}

              {preview ? (
                <article className="flex items-start gap-2.5">
                  <span className="grid size-8 shrink-0 place-items-center rounded-[9px] bg-[#e3eefc] text-[11px] font-bold text-[#2465b5]" aria-hidden="true">
                    {personaName.slice(0, 1)}
                  </span>
                  <div className="min-w-0 max-w-[92%]">
                    <div className="mb-1.5 flex items-center gap-1.5 text-[10.5px] text-muted-foreground">
                      <span className="text-xs font-semibold text-foreground">{personaName}</span>
                      <span>正在输出</span>
                    </div>
                    <div className="rounded-2xl rounded-tl-[4px] border border-[#e0e9f3] bg-[#f6f9fc] px-4 py-3 text-[13px] leading-[1.85] break-words whitespace-pre-wrap text-[#213a55]">
                      {preview}
                      <span className="stream-caret" aria-hidden="true" />
                    </div>
                  </div>
                </article>
              ) : null}

              {(busy && status) || (!busy && detail?.generating) ? (
                <div role="status" className="flex items-center gap-2 pl-10 text-xs text-muted-foreground">
                  <span className="inline-flex items-center gap-1" aria-hidden="true">
                    <span className="size-1.5 animate-pulse rounded-full bg-[#5d86b7]" />
                    <span className="size-1.5 animate-pulse rounded-full bg-[#5d86b7] [animation-delay:150ms]" />
                    <span className="size-1.5 animate-pulse rounded-full bg-[#5d86b7] [animation-delay:300ms]" />
                  </span>
                  <span>{busy ? status : "正在等待上一轮完成……"}</span>
                </div>
              ) : null}
              <p role="status" className="sr-only">
                {status || (!busy && detail?.generating ? "正在等待上一轮完成……" : "")}
              </p>
              <div ref={chatEndRef} />
            </div>

            <div className="border-t border-border bg-[#fbfcfe] p-4 sm:p-5">
              {error ? (
                <div
                  role="alert"
                  className="mb-3 flex flex-wrap items-center gap-2.5 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3.5 py-2.5 text-xs leading-5 text-[#a3313a]"
                >
                  <AlertCircle className="size-4 shrink-0" />
                  <span className="min-w-0 flex-1">{error}</span>
                  <Button variant="outline" size="xs" disabled={busy || syncing} onClick={syncConversation}>
                    {syncing ? <Loader2 className="animate-spin" /> : <RotateCcw />}
                    {syncing ? "同步中…" : "同步对话"}
                  </Button>
                </div>
              ) : null}

              {detail && ["ready", "queued"].includes(detail.status) ? (
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-[13px] font-semibold text-foreground">
                      {queued
                        ? `正在等待面试空位${detail.queue_position ? `（第 ${detail.queue_position} 位）` : ""}`
                        : "准备好后，点击开始面试"}
                    </p>
                    <p className="mt-1 text-[11px] leading-5 text-muted-foreground">
                      {queued
                        ? "系统约每 3 秒自动检查一次空位；排队期间不消耗免费额度。"
                        : "面试官将先做开场，再根据你的回答推进五个阶段。"}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button size="lg" disabled={inProgress} onClick={() => void perform("start")}>
                      {busy && !syncing ? <Loader2 className="animate-spin" /> : <MessageSquare />}
                      {queued ? "重新检查空位" : "开始面试"}
                    </Button>
                    {generating ? (
                      <Button type="button" variant="outline" disabled={stopping} onClick={() => void stopGeneration()}>
                        {stopping ? <Loader2 className="animate-spin" /> : null}
                        {stopping ? "正在停止……" : "停止生成"}
                      </Button>
                    ) : null}
                  </div>
                </div>
              ) : null}

              {running ? (
                <form onSubmit={submit} className="space-y-3">
                  {!pending && !retry ? (
                    <>
                      <label htmlFor="answer" className="sr-only">你的回答</label>
                      <Textarea
                        id="answer"
                        rows={4}
                        maxLength={2000}
                        placeholder="输入你的回答。建议先说明结论，再展开关键依据与取舍……"
                        value={draft}
                        onFocus={() => { if (!started.current) started.current = Date.now(); }}
                        onChange={(event) => setDraft(event.target.value)}
                        disabled={inProgress}
                        className="min-h-[108px] resize-y bg-white text-[13px] leading-7"
                        onKeyDown={(event) => {
                          if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                            event.preventDefault();
                            if (!inProgress && draft.trim()) event.currentTarget.form?.requestSubmit();
                          }
                        }}
                      />
                    </>
                  ) : (
                    <div className="soft-note flex items-start gap-2.5 px-3.5 py-3 text-xs leading-6">
                      <RotateCcw className="mt-0.5 size-4 shrink-0" />
                      <div>
                        <p className="font-semibold">
                          {pending ? "上一条回答已保存，等待面试官回应。" : "上一轮生成没有完成。"}
                        </p>
                        <p className="text-[11.5px] text-[#587390]">
                          点击“重试本轮回答”继续，不会重复保存你的回答。
                        </p>
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[10.5px] text-muted-foreground">
                      {!pending && !retry ? <span className="tabular-nums">{draft.length} / 2000 字</span> : null}
                      <span>
                        {inProgress
                          ? status || "面试官正在生成回应……"
                          : !pending && !retry
                            ? "Ctrl / ⌘ + Enter 提交 · Enter 换行"
                            : ""}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="ghost"
                        disabled={inProgress || !!pending || !!retry}
                        onClick={() => void perform("skip")}
                      >
                        跳过本阶段
                      </Button>
                      <Button
                        type="submit"
                        disabled={inProgress || (!pending && !retry && !draft.trim())}
                      >
                        {inProgress && !pending && !retry ? (
                          <Loader2 className="animate-spin" />
                        ) : pending || retry ? (
                          <RotateCcw />
                        ) : (
                          <Send />
                        )}
                        {pending || retry ? "重试本轮回答" : "提交回答"}
                      </Button>
                      {generating ? (
                        <Button
                          type="button"
                          variant="outline"
                          disabled={stopping}
                          onClick={() => void stopGeneration()}
                        >
                          {stopping ? <Loader2 className="animate-spin" /> : null}
                          {stopping ? "正在停止……" : "停止生成"}
                        </Button>
                      ) : null}
                      <Button
                        type="button"
                        variant="outline"
                        className="text-[#a13941] hover:border-[#e7b8bd] hover:bg-[#fff3f4] hover:text-[#a13941]"
                        disabled={inProgress}
                        onClick={() => setFinishConfirmOpen(true)}
                      >
                        结束面试
                      </Button>
                    </div>
                  </div>
                </form>
              ) : null}

              {detail && finishedStatus ? (
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-[13px] font-semibold text-foreground">
                      {detail.status === "finished" ? "本场面试已结束" : "本场面试已中止"}
                    </p>
                    <p className="mt-1 text-[11px] leading-5 text-muted-foreground">
                      {detail.status === "finished"
                        ? "评估报告会自动生成，完成后可查看评分、评语与引文依据。"
                        : "可以回放本场已保存的对话与证据。"}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {detail.status === "finished" ? (
                      <Button asChild size="lg">
                        <Link href={`/report?id=${id}`}>
                          查看评估报告
                          <ArrowRight />
                        </Link>
                      </Button>
                    ) : null}
                    <Button asChild variant="outline">
                      <Link href={`/replay?id=${id}`}>
                        <History />
                        回放面试
                      </Link>
                    </Button>
                  </div>
                </div>
              ) : null}
            </div>
          </section>

          <aside className="space-y-4">
            <section className="panel p-4 sm:p-5" aria-label="本场面试进度">
              <p className="eyebrow">本场面试</p>
              {detail?.persona ? (
                <>
                  <p className="mt-2 text-[15px] font-semibold tracking-[-0.01em] text-foreground">
                    {detail.persona.name}
                  </p>
                  <p className="mt-1 text-[11.5px] leading-5 text-muted-foreground">
                    {configText}。{detail.persona.style}风格，{DIFFICULTY_LABELS[detail.persona.difficulty] ?? detail.persona.difficulty}难度，共 5 个阶段。
                  </p>
                </>
              ) : (
                <>
                  <p className="mt-2 text-[15px] font-semibold text-foreground">五阶段模拟面试</p>
                  <p className="mt-1 text-[11.5px] leading-5 text-muted-foreground">
                    难度越高，可追问次数越多；每场最多 30 轮提问，达到上限后进入收尾。
                  </p>
                </>
              )}

              <div className="my-3.5 h-px bg-border" />

              <ul className="space-y-1.5">
                {STAGES.map((name, index) => {
                  const number = index + 1;
                  const done =
                    detail?.status === "finished" ||
                    (detail ? number < activeStage : false);
                  const current = Boolean(detail && !finishedStatus && number === activeStage);
                  return (
                    <li
                      key={name}
                      className={cn(
                        "flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-xs",
                        current && "bg-[#edf4ff] font-semibold text-[#1959ae]",
                        done && "text-[#2c7369]",
                        !current && !done && "text-muted-foreground",
                      )}
                    >
                      <span
                        className={cn(
                          "grid size-5 shrink-0 place-items-center rounded-md text-[10px] font-bold",
                          done && "bg-[#e2f4ef] text-[#187c72]",
                          current && "bg-primary text-primary-foreground",
                          !done && !current && "bg-[#edf2f8] text-[#6b8199]",
                        )}
                      >
                        {done ? <Check className="size-3" /> : number}
                      </span>
                      <span>{name}</span>
                      <span className="ml-auto text-[10px] font-normal">
                        {done ? "已完成" : current ? (running ? "进行中" : "待开始") : "待进行"}
                      </span>
                    </li>
                  );
                })}
              </ul>
            </section>

            <section className="panel p-4 sm:p-5" aria-label="答题与操作提示">
              <p className="flex items-center gap-1.5 text-[12px] font-semibold text-foreground">
                <Info className="size-3.5 text-primary" />
                {running ? `第 ${activeStage} 阶段答题提示` : "模拟面试说明"}
              </p>
              <p className="mt-2 text-[11.5px] leading-6 text-muted-foreground">
                {running ? stageTip : "按五个阶段逐步推进：开场、项目深挖、原理追问、挑战提问、收尾。难度决定每个方向可追问的次数。"}
              </p>
              <div className="my-3.5 h-px bg-border" />
              <div className="space-y-2 text-[11px] leading-5 text-muted-foreground">
                <p><b className="font-semibold text-[#48637f]">停止生成：</b>只取消当前轮，已提交的回答会保留。</p>
                <p><b className="font-semibold text-[#48637f]">跳过本阶段：</b>结束当前阶段剩余的全部方向。</p>
                <p><b className="font-semibold text-[#48637f]">结束面试：</b>保存对话并生成评估报告。</p>
              </div>
              <div className="soft-note mt-3.5 flex items-start gap-2 px-3 py-2.5 text-[10.5px] leading-5">
                <CheckCircle2 className="mt-0.5 size-3.5 shrink-0" />
                <span>刷新页面或断线后，已保存的对话可以从后端恢复；失败的一轮可直接重试。</span>
              </div>
            </section>
          </aside>
        </div>

        <p className="pb-1 text-center text-[11px] text-muted-foreground">内容由 AI 生成，仅供训练参考</p>
      </div>

      <ConfirmDialog
        open={finishConfirmOpen}
        onOpenChange={(open) => {
          if (!open && !busy) setFinishConfirmOpen(false);
        }}
        title="结束本场面试"
        description="结束后将保存当前对话，并开始生成评估报告；本场不能继续作答，请确认是否结束。"
        confirmLabel="结束并生成报告"
        cancelLabel="继续面试"
        destructive
        onConfirm={() => {
          setFinishConfirmOpen(false);
          void perform("finish");
        }}
      />
    </AppShell>
  );
}
