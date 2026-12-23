import type { EvidenceCitation, InterviewDetail, InterviewMessage } from "@/types/api";

export const STAGES = ["开场", "项目深挖", "原理追问", "挑战提问", "收尾"];

export function duration(seconds: number) {
  return [Math.floor(seconds / 60), seconds % 60].map((v) => String(v).padStart(2, "0")).join(":");
}

export function evidenceIndex(detail: InterviewDetail | null, messages: InterviewMessage[]) {
  const entries = new Map<string, EvidenceCitation>();
  for (const project of detail?.project_reports ?? []) {
    for (const item of project.findings) {
      entries.set(item.id, {
        kind: "finding", id: item.id, text: item.text, sources: [{ url: item.source_url }],
      });
    }
  }
  for (const item of detail?.verification_items ?? []) {
    entries.set(item.id, {
      kind: "verification", id: item.id, text: item.claim, status: item.status, note: item.note, sources: item.evidence,
    });
  }
  for (const { verify_result: item } of messages) {
    if (item) entries.set(item.id, {
      kind: "answer", id: item.id, text: item.note, status: item.status, sources: item.evidence,
    });
  }
  return entries;
}
