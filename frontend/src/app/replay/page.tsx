"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  Clock,
  Info,
  MessageSquare,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { EvidenceContent } from "@/components/evidence-content";
import { EvidenceChip, evidenceChipClass, evidenceKind, EVIDENCE_KIND_LABEL } from "@/components/evidence-chip";
import { InterviewRoute } from "@/components/interview-route";
import { PageHeader } from "@/components/page-header";
import { InterviewStatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { duration, evidenceIndex, STAGES } from "@/lib/interview";
import { cn } from "@/lib/utils";
import type { InterviewDetail, InterviewMessage } from "@/types/api";

const DIFFICULTY_LABELS: Record<number, string> = { 1: "基础", 2: "进阶", 3: "挑战" };

export default function ReplayPage() {
  return <InterviewRoute component={Replay} />;
}

function Replay({ id }: { id: string }) {
  const focus = useSearchParams().get("message");
  const [record, setRecord] = useState<{ detail: InterviewDetail; messages: InterviewMessage[] } | null>(null);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  // undefined = 默认展示当前定位消息的首条证据；null = 用户主动收起；对象 = 手动选择。
  const [selection, setSelection] = useState<{ key: string; messageId: number } | null | undefined>(undefined);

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
  const personaName = detail?.persona?.name || "面试官";
  const configText = detail?.config
    ? `${detail.config.position} · ${detail.config.style} · 难度 ${DIFFICULTY_LABELS[detail.config.difficulty] ?? detail.config.difficulty}`
    : null;
  const answerCount = messages.filter((m) => m.role === "candidate").length;

  const focusMessage = focus ? messages.find((m) => String(m.id) === focus) : undefined;
  const defaultKey = focusMessage
    ? (focusMessage.verify_result?.id ?? focusMessage.evidence_ids?.[0] ?? null)
    : null;
  const activeKey = selection === undefined ? defaultKey : (selection?.key ?? null);
  const activeMessageId = selection === undefined
    ? (defaultKey && focusMessage ? focusMessage.id : null)
    : (selection?.messageId ?? null);
  const activeItem = activeKey ? evidence.get(activeKey) : undefined;
  const activeKind = activeItem?.kind ?? (activeKey ? evidenceKind(activeKey) : null);
  const activeLabel = activeKind ? EVIDENCE_KIND_LABEL[activeKind] : null;

  function toggleEvidence(key: string, messageId: number) {
    if (activeKey === key && activeMessageId === messageId) setSelection(null);
    else setSelection({ key, messageId });
  }

  const description = detail
    ? [
        detail.persona?.name ? `${detail.persona.name}（面试官）` : "AI 面试官",
        configText,
        detail.created_at ? detail.created_at.slice(0, 16).replace("T", " ") : null,
      ]
        .filter(Boolean)
        .join(" · ")
    : "正在读取本场对话与证据……";

  return (
    <AppShell
      active="replay"
      wide
      breadcrumbs={[{ label: "工作区", href: "/" }, { label: `面试回放 #${id}` }]}
      topRight={
        detail ? (
          <div className="flex items-center gap-2">
            <span className="hidden text-[11px] text-muted-foreground sm:inline">AI 生成 · 仅供训练参考</span>
            <InterviewStatusBadge status={detail.status} />
          </div>
        ) : null
      }
      asideCard={
        <div className="rounded-xl border border-white/10 bg-white/[0.055] p-3.5 text-[11px] leading-[1.75] text-[#b8cde5]">
          <p className="flex items-center gap-1.5 text-xs font-semibold text-white/95">
            <ShieldCheck className="size-3.5 text-[#83b9ff]" />
            回放怎么看？
          </p>
          <p className="mt-1.5">
            每条提问引用本场可回查的事实与核验条目；带回答核实的问题旁会出现 V 证据。点击证据即可查看来源。
          </p>
        </div>
      }
    >
      <div className="space-y-5">
        <PageHeader
          title="面试回放"
          titleAddon={<span className="text-[15px] font-medium text-muted-foreground">#{id}</span>}
          description={description}
          actions={
            <>
              <Button asChild variant="outline">
                <Link href="/">返回训练台</Link>
              </Button>
              {detail?.status === "finished" ? (
                <Button asChild>
                  <Link href={`/report?id=${id}`}>
                    查看评估报告
                    <ArrowRight />
                  </Link>
                </Button>
              ) : null}
              {detail?.status === "running" ? (
                <Button asChild>
                  <Link href={`/interview?id=${id}`}>
                    继续面试
                    <ArrowRight />
                  </Link>
                </Button>
              ) : null}
            </>
          }
        />

        {error ? (
          <div role="alert" className="panel p-6">
            <div className="flex items-start gap-2.5 text-sm text-[#a3313a]">
              <AlertCircle className="mt-0.5 size-4 shrink-0" />
              <span>{error}</span>
            </div>
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => { setError(""); setRefresh((n) => n + 1); }}
            >
              <RefreshCw />
              重新加载
            </Button>
          </div>
        ) : !record ? (
          <div className="space-y-4" aria-label="正在读取对话">
            <div className="skeleton h-12 w-full" />
            <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_304px]">
              <div className="space-y-4">
                <div className="skeleton h-32 w-full" />
                <div className="skeleton h-32 w-full" />
                <div className="skeleton h-40 w-full" />
              </div>
              <div className="hidden skeleton h-52 w-full xl:block" />
            </div>
          </div>
        ) : !messages.length ? (
          <div className="panel flex flex-col items-center px-6 py-12 text-center">
            <span className="grid size-12 place-items-center rounded-2xl bg-[#e8f1ff] text-primary">
              <MessageSquare className="size-5" />
            </span>
            <p className="mt-3 text-sm font-semibold text-foreground">本场暂无对话记录</p>
            <p className="mt-1.5 max-w-md text-xs leading-6 text-muted-foreground">
              开始模拟面试后，面试官的问题、你的回答与证据依据都会保存在这里，方便随时回放复盘。
            </p>
            {record.detail.status === "running" ? (
              <Button asChild className="mt-4">
                <Link href={`/interview?id=${id}`}>
                  继续面试
                  <ArrowRight />
                </Link>
              </Button>
            ) : null}
          </div>
        ) : (
          <>
            <div className="panel flex flex-wrap items-center justify-between gap-2.5 px-4 py-3">
              <nav aria-label="跳转阶段" className="flex flex-wrap items-center gap-1.5">
                <span className="mr-1 text-[11px] font-semibold text-muted-foreground">阶段定位</span>
                {STAGES.map((name, i) =>
                  stages.has(i + 1) ? (
                    <a
                      key={name}
                      href={`#stage-${i + 1}`}
                      className="inline-flex items-center gap-1.5 rounded-md border border-border bg-[#f8fafd] px-2.5 py-1 text-[11px] font-medium text-[#3c5b7c] transition-colors hover:border-[#a8c3e5] hover:bg-[#eef5ff] hover:text-primary"
                    >
                      <span className="font-mono text-[10px] text-[#6d86a0]">{i + 1}</span>
                      {name}
                    </a>
                  ) : null,
                )}
              </nav>
              <span className="text-[11px] text-muted-foreground">
                {messages.length} 条消息 · {answerCount} 次作答
              </span>
            </div>

            <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_304px] xl:items-start">
              <section aria-label="面试时间线" className="relative min-w-0">
                <div
                  aria-hidden="true"
                  className="absolute top-3 bottom-4 left-[8.5px] hidden w-px bg-[#cfdce9] sm:block"
                />
                <ol className="relative space-y-4">
                  {messages.map((m, index) => {
                    const candidate = m.role === "candidate";
                    const messageEvidence = new Set(m.evidence_ids ?? []);
                    if (m.verify_result) messageEvidence.add(m.verify_result.id);
                    const keys = [...messageEvidence];
                    const isFocus = Boolean(focus && String(m.id) === focus);
                    const showStage = Boolean(m.stage && m.stage !== messages[index - 1]?.stage);
                    const showInlineEvidence = Boolean(activeKey && activeMessageId === m.id && keys.includes(activeKey));

                    return (
                      <li key={m.id} className="relative grid grid-cols-1 gap-2 sm:grid-cols-[18px_minmax(0,1fr)] sm:gap-3.5">
                        <span
                          aria-hidden="true"
                          className={cn(
                            "mt-11 hidden size-[18px] rounded-full border-[5px] border-background sm:block",
                            candidate ? "bg-[#2f948e]" : "bg-[#8a9eb5]",
                            isFocus && "ring-2 ring-[#3b8eb8] ring-offset-2 ring-offset-background",
                          )}
                        />

                        <div className="min-w-0">
                          {showStage && m.stage ? (
                            <h2
                              id={`stage-${m.stage}`}
                              className="scroll-mt-24 mb-2.5 flex items-center gap-2 text-xs font-semibold text-[#365877]"
                            >
                              <span className="grid size-5 shrink-0 place-items-center rounded-md bg-[#eaf2ff] text-[10px] font-bold text-primary">
                                {m.stage}
                              </span>
                              <span className="shrink-0">第 {m.stage} 阶段 · {STAGES[m.stage - 1]}</span>
                              <span className="h-px flex-1 bg-border" aria-hidden="true" />
                            </h2>
                          ) : null}

                          <article
                            id={`message-${m.id}`}
                            className={cn(
                              "scroll-mt-24 rounded-xl border bg-card p-4 shadow-[var(--shadow-card)] transition-[border-color,box-shadow]",
                              candidate ? "border-[#d1e4dc] bg-[#fbfefd]" : "border-border",
                              isFocus && "border-[#68a5cf] ring-2 ring-[#2f8ab3]/20 shadow-[0_8px_24px_rgba(24,88,123,0.12)]",
                            )}
                          >
                            <header className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[10.5px] text-muted-foreground">
                              <span
                                className={cn(
                                  "grid size-7 shrink-0 place-items-center rounded-lg text-[11px] font-bold",
                                  candidate ? "bg-[#dcefe8] text-[#17766e]" : "bg-[#e4eefc] text-[#2465b5]",
                                )}
                                aria-hidden="true"
                              >
                                {candidate ? "我" : personaName.slice(0, 1)}
                              </span>
                              <b className="text-xs font-semibold text-foreground">{candidate ? "你" : personaName}</b>
                              <span>#{m.id} · 第 {m.seq} 条</span>
                              {isFocus ? (
                                <span className="rounded bg-[#e3f1fa] px-1.5 py-0.5 text-[10px] font-semibold text-[#216a92]">
                                  当前定位
                                </span>
                              ) : null}
                              {m.is_followup ? (
                                <span className="rounded bg-[#e8f0ff] px-1.5 py-0.5 text-[10px] font-semibold text-[#345eae]">
                                  追问
                                </span>
                              ) : null}
                              <span className="ml-auto flex flex-wrap items-center gap-x-2 gap-y-1">
                                {m.answer_duration_s != null ? (
                                  <span className="inline-flex items-center gap-1">
                                    <Clock className="size-3" />
                                    作答 {duration(m.answer_duration_s)}
                                  </span>
                                ) : null}
                                {m.response_ms != null ? <span>响应 {m.response_ms} ms</span> : null}
                                <time className="font-mono tabular-nums" dateTime={m.created_at}>
                                  {m.created_at.slice(11, 19)}
                                </time>
                              </span>
                            </header>

                            <p
                              className={cn(
                                "mt-2.5 text-[13px] leading-[1.85] break-words whitespace-pre-wrap",
                                candidate
                                  ? "rounded-lg border-l-[3px] border-[#2e9a92] bg-[#f2f9f6] px-3.5 py-3 text-[#20473f]"
                                  : "text-[#243f5a]",
                              )}
                            >
                              {m.content}
                            </p>

                            {keys.length > 0 ? (
                              <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-border/75 pt-3">
                                <span className="mr-0.5 text-[10.5px] font-medium text-muted-foreground">证据</span>
                                {keys.map((key) => {
                                  const isActive = activeKey === key && activeMessageId === m.id;
                                  const keyKind = evidence.get(key)?.kind ?? evidenceKind(key);
                                  return (
                                    <button
                                      key={key}
                                      type="button"
                                      aria-pressed={isActive}
                                      title={`${key} · ${key === m.verify_result?.id ? "回答核实" : keyKind ? EVIDENCE_KIND_LABEL[keyKind] : "证据"}`}
                                      className={cn(
                                        evidenceChipClass(key),
                                        "cursor-pointer outline-none transition hover:brightness-95 focus-visible:ring-2 focus-visible:ring-ring/40",
                                        isActive && "shadow-[0_0_0_2px_rgba(28,101,216,0.22)]",
                                      )}
                                      onClick={() => toggleEvidence(key, m.id)}
                                    >
                                      {key}
                                    </button>
                                  );
                                })}
                                <span className="ml-auto hidden text-[10px] text-muted-foreground sm:inline">
                                  点击编号查看依据
                                </span>
                              </div>
                            ) : null}

                            {showInlineEvidence && activeKey ? (
                              <div className="mt-3 rounded-xl border border-[#cbdcec] bg-[#f8fbff] p-3.5 xl:hidden">
                                {activeItem ? (
                                  <EvidenceContent item={activeItem} className="text-xs" />
                                ) : (
                                  <p className="text-xs text-muted-foreground">该证据暂不可用。</p>
                                )}
                              </div>
                            ) : null}
                          </article>
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </section>

              <aside className="hidden xl:sticky xl:top-[84px] xl:block" aria-label="证据详情">
                <section className="panel overflow-hidden">
                  <div className="border-b border-border bg-[#f8fafd] px-4 py-3.5">
                    <p className="eyebrow">EVIDENCE DETAIL</p>
                    <h2 className="mt-1 text-[14px] font-semibold tracking-[-0.01em] text-foreground">证据详情</h2>
                  </div>
                  <div className="p-4">
                    {activeKey ? (
                      activeItem ? (
                        <>
                          <p className="mb-3 text-[11px] font-semibold tracking-[0.04em] text-muted-foreground">
                            {activeLabel ?? "证据内容"}
                          </p>
                          <EvidenceContent item={activeItem} className="text-xs" />
                        </>
                      ) : (
                        <div className="rounded-lg border border-dashed border-[#c5d5e6] bg-[#f8fafd] px-3.5 py-4 text-xs leading-6 text-muted-foreground">
                          <p className="font-semibold text-foreground">{activeKey}</p>
                          <p className="mt-1">该证据暂不可用，可能未随本场记录保存。</p>
                        </div>
                      )
                    ) : (
                      <>
                        <div className="flex items-start gap-2.5">
                          <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-[#e9f2ff] text-primary">
                            <ShieldCheck className="size-[17px]" />
                          </span>
                          <p className="text-xs leading-6 text-muted-foreground">
                            点击任意消息后的 <b className="font-semibold text-foreground">F / C / V</b> 编号，在这里查看原始说明、核验结论与来源链接。
                          </p>
                        </div>
                        <div className="mt-4 space-y-2 rounded-xl border border-border bg-[#f8fafd] p-3">
                          <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                            <EvidenceChip id="F-001" />
                            <span>项目分析事实</span>
                          </div>
                          <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                            <EvidenceChip id="C-001" />
                            <span>联网背景核验</span>
                          </div>
                          <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                            <EvidenceChip id="V-001" />
                            <span>面试回答核实</span>
                          </div>
                        </div>
                      </>
                    )}
                  </div>
                </section>
                {activeKey && activeItem ? (
                  <div className="mt-3 flex flex-wrap items-center gap-2 px-1 text-[10.5px] text-muted-foreground">
                    <Badge variant="outline">{activeItem.kind === "finding" ? "公开项目" : activeItem.kind === "verification" ? "公开信息" : "本场核实"}</Badge>
                    <span>来源与结论均取自本场已保存记录</span>
                  </div>
                ) : null}
              </aside>
            </div>
          </>
        )}

        <p className="flex items-center justify-center gap-1.5 pb-1 text-[11px] text-muted-foreground">
          <Info className="size-3.5" />
          内容由 AI 生成，仅供训练参考
        </p>
      </div>
    </AppShell>
  );
}
