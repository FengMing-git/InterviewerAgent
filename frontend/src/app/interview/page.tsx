"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { InterviewRoute } from "@/components/interview-route";
import { STAGES, evidenceIndex } from "@/lib/interview";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { InterviewStatusBadge } from "@/components/status-badge";
import { api } from "@/lib/api";
import { postStream } from "@/lib/sse";
import type {
  AnswerRequest,
  InterviewDetail,
  InterviewMessage,
  StopGenerationResponse,
} from "@/types/api";

export default function InterviewPage() {
  return <InterviewRoute component={InterviewRoom} />;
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
  const started = useRef(0);
  const activeController = useRef<AbortController | null>(null);
  const stopRequested = useRef(false);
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

  const evidence = evidenceIndex(detail, messages);

  const running = detail?.status === "running";
  const activeStage = stage ?? detail?.stage ?? 1;
  const generating = Boolean(detail?.generating || (busy && !syncing));

  return (
    <main className="mx-auto max-w-3xl space-y-5 p-4 sm:p-8">
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-semibold">模拟面试</h1>
          {detail && <InterviewStatusBadge status={detail.status} />}
        </div>
        <Button variant="outline" asChild><Link href="/">返回首页</Link></Button>
      </header>
      <ol aria-label="面试阶段" className="flex flex-wrap gap-2 text-sm">
        {STAGES.map((name, index) => <li key={name} aria-current={activeStage === index + 1 ? "step" : undefined}
          className={activeStage === index + 1 ? "rounded-md bg-primary px-3 py-1 text-primary-foreground" : "rounded-md bg-muted px-3 py-1 text-muted-foreground"}>
          {index + 1}. {name}
        </li>)}
      </ol>
      {queued && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-sm">
          当前面试人数已满，已进入排队{detail?.queue_position ? `（第 ${detail.queue_position} 位）` : ""}。
          系统将自动重试，有空位时继续开始面试；排队期间不消耗免费额度。
        </div>
      )}
      <section aria-label="面试对话" className="min-h-40 space-y-3 rounded-lg border p-4">
        {!messages.length && !preview && <p className="text-sm text-muted-foreground">暂无对话</p>}
        {messages.map((message) => (
          <article key={message.id} className={`w-fit max-w-full rounded-lg ${message.role === "candidate" ? "ml-auto bg-muted" : "bg-primary/5"}`}>
            <div className="rounded-lg px-4 py-3">
              <p className="mb-1 text-xs font-medium text-muted-foreground">
                {message.role === "candidate" ? "你" : detail?.persona?.name || "面试官"}
              </p>
              <p className="whitespace-pre-wrap break-words">{message.content}</p>
              {!!message.evidence_ids?.length && <div className="mt-2 flex flex-wrap gap-2">
                {message.evidence_ids.map((key) => <span key={key} className="group relative rounded border px-1 text-xs" tabIndex={0}>
                  {key}
                  <span role="tooltip" className="absolute left-0 top-full z-10 hidden w-56 whitespace-pre-wrap rounded border bg-popover p-2 text-popover-foreground shadow group-hover:block group-focus:block">
                    {[evidence.get(key)?.text, evidence.get(key)?.note, ...(evidence.get(key)?.sources ?? []).map((s) => s.snippet)]
                      .filter(Boolean).join("\n") || "该证据暂不可用"}
                  </span>
                </span>)}
              </div>}
              {message.verify_result && <p className="mt-2 text-xs text-muted-foreground">{message.verify_result.note}</p>}
            </div>
          </article>
        ))}
        {preview && <p className="whitespace-pre-wrap rounded-lg bg-primary/5 p-4">{preview}</p>}
        <p role="status" className="text-sm text-muted-foreground">{status || (detail?.generating && !busy ? "正在等待上一轮完成……" : "")}</p>
      </section>
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      {error && <Button variant="outline" disabled={busy || syncing} onClick={() => {
        setSyncing(true);
        void sync().then(() => setError("")).catch((err: Error) => setError(err.message)).finally(() => setSyncing(false));
      }}>同步对话</Button>}
      {detail && ["ready", "queued"].includes(detail.status) && (
        <div className="flex flex-wrap gap-2">
          <Button disabled={inProgress} onClick={() => void perform("start")}>{queued ? "重新检查空位" : "开始面试"}</Button>
          {generating && (
            <Button type="button" variant="outline" disabled={stopping} onClick={() => void stopGeneration()}>
              {stopping ? "正在停止……" : "停止生成"}
            </Button>
          )}
        </div>
      )}
      {running && <form onSubmit={submit} className="space-y-3">
        {!pending && !retry && <Textarea aria-label="你的回答" placeholder="输入你的回答" rows={4} maxLength={2000} value={draft}
          onFocus={() => { if (!started.current) started.current = Date.now(); }}
          onChange={(event) => setDraft(event.target.value)} disabled={inProgress} />}
        <div className="flex flex-wrap gap-2">
          <Button disabled={inProgress || (!pending && !retry && !draft.trim())} type="submit">{pending || retry ? "重试本轮回答" : "提交回答"}</Button>
          <Button type="button" variant="outline" disabled={inProgress || !!pending || !!retry} onClick={() => void perform("skip")}>跳过本阶段</Button>
          <Button type="button" variant="outline" disabled={inProgress} onClick={() => {
            if (window.confirm("确定结束本场面试？")) void perform("finish");
          }}>结束面试</Button>
          {generating && (
            <Button type="button" variant="outline" disabled={stopping} onClick={() => void stopGeneration()}>
              {stopping ? "正在停止……" : "停止生成"}
            </Button>
          )}
        </div>
      </form>}
      {detail && ["finished", "aborted"].includes(detail.status) && (
        <div className="flex flex-wrap gap-2">
          {detail.status === "finished" && <Button asChild><Link href={`/report?id=${id}`}>查看评估报告</Link></Button>}
          <Button asChild variant="outline"><Link href={`/replay?id=${id}`}>回放面试</Link></Button>
        </div>
      )}
      <p className="text-xs text-muted-foreground">内容由 AI 生成，仅供训练参考</p>
    </main>
  );
}
