"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { EvidenceContent } from "@/components/evidence-content";
import { InterviewRoute } from "@/components/interview-route";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { duration, evidenceIndex, STAGES } from "@/lib/interview";
import type { InterviewDetail, InterviewMessage } from "@/types/api";

export default function ReplayPage() {
  return <InterviewRoute component={Replay} />;
}

function Replay({ id }: { id: string }) {
  const focus = useSearchParams().get("message");
  const [record, setRecord] = useState<{ detail: InterviewDetail; messages: InterviewMessage[] } | null>(null);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const path = `/interviews/${id}`;
    Promise.all([api<InterviewDetail>(path), api<InterviewMessage[]>(`${path}/messages`)])
      .then(([detail, messages]) => { if (!cancelled) setRecord({ detail, messages }); })
      .catch((err: Error) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, [id, refresh]);

  useEffect(() => {
    if (record && focus) document.getElementById(`message-${focus}`)?.scrollIntoView({ block: "center" });
  }, [record, focus]);

  const detail = record?.detail;
  const messages = record?.messages ?? [];
  const evidence = evidenceIndex(detail ?? null, messages);
  const stages = new Set(messages.map((m) => m.stage));
  return (
    <main className="mx-auto w-full max-w-3xl space-y-6 px-4 py-8 text-sm sm:px-8">
      <nav className="flex flex-wrap gap-2">
        <Button variant="outline" asChild><Link href="/">返回首页</Link></Button>
        {detail?.status === "finished" && <Button asChild><Link href={`/report?id=${id}`}>查看评估报告</Link></Button>}
        {detail?.status === "running" && <Button asChild><Link href={`/interview?id=${id}`}>继续面试</Link></Button>}
      </nav>
      <header>
        <h1 className="text-2xl font-semibold">面试回放 <span className="text-base text-muted-foreground">#{id}</span></h1>
        <p className="mt-1 text-xs text-muted-foreground">内容由 AI 生成，仅供训练参考</p>
      </header>
      {error ? <div role="alert" className="space-y-2">
        <p className="text-destructive">{error}</p>
        <Button variant="outline" onClick={() => { setError(""); setRefresh((n) => n + 1); }}>重新加载</Button>
      </div> : !record ? <p role="status">正在读取对话……</p> : !messages.length ? <p>本场暂无对话记录。</p> : <>
        <nav aria-label="跳转阶段" className="flex flex-wrap gap-2">
          {STAGES.map((name, i) => stages.has(i + 1) && (
            <a key={name} className="rounded-md bg-muted px-3 py-1 hover:underline" href={`#stage-${i + 1}`}>{i + 1}. {name}</a>
          ))}
        </nav>
        <ol className="ml-2 space-y-4 border-l pl-5 [overflow-wrap:anywhere]">
          {messages.map((m, index) => {
            const candidate = m.role === "candidate";
            const ids = new Set(m.evidence_ids ?? []);
            if (m.verify_result) ids.add(m.verify_result.id);
            return (
              <li key={m.id} className="relative space-y-3">
                {m.stage && m.stage !== messages[index - 1]?.stage && (
                  <h2 id={`stage-${m.stage}`} className="scroll-mt-5 pt-2 text-base font-semibold">{m.stage}. {STAGES[m.stage - 1]}</h2>
                )}
                <article id={`message-${m.id}`} className={`relative space-y-2 rounded-xl border p-4 ${candidate ? "bg-muted/50" : ""} ${String(m.id) === focus ? "ring-2 ring-teal-600" : ""}`}>
                  <span aria-hidden className={`absolute top-5 -left-[27px] size-3 rounded-full border-2 border-background ${candidate ? "bg-teal-600" : "bg-slate-500"}`} />
                  <header className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                    <strong className="text-sm text-foreground">{candidate ? "你" : detail?.persona?.name || "面试官"}</strong>
                    <span>第 {m.seq} 条 · #{m.id}</span>
                    {m.is_followup && <Badge variant="outline">追问</Badge>}
                    {m.answer_duration_s != null && <span>作答 {duration(m.answer_duration_s)}</span>}
                    {m.response_ms != null && <span>响应 {m.response_ms} ms</span>}
                    <time className="ml-auto tabular-nums" dateTime={m.created_at}>{m.created_at.slice(11, 19)}</time>
                  </header>
                  <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
                  {[...ids].map((key) => {
                    const item = evidence.get(key);
                    return (
                      <details key={key} className="space-y-2 border-t pt-2">
                        <summary className="cursor-pointer text-xs text-teal-800">{key} · {key === m.verify_result?.id ? "回答核实" : "提问依据"}</summary>
                        {item ? <EvidenceContent item={item} /> : <p>该证据暂不可用。</p>}
                      </details>
                    );
                  })}
                </article>
              </li>
            );
          })}
        </ol>
      </>}
    </main>
  );
}
