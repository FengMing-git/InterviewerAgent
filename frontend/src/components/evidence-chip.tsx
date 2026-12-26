import type { EvidenceCitation } from "@/types/api";
import { cn } from "@/lib/utils";

export type EvidenceKind = EvidenceCitation["kind"];

/** 证据编号前缀与类型的对应关系：F=项目事实，C=联网核验，V=回答核实。 */
export function evidenceKind(id: string): EvidenceKind | null {
  if (/^F-/i.test(id)) return "finding";
  if (/^C-/i.test(id)) return "verification";
  if (/^V-/i.test(id)) return "answer";
  return null;
}

export function evidenceChipClass(id: string, className?: string) {
  const kind = evidenceKind(id);
  return cn(
    "evidence-chip",
    kind === "verification" && "evidence-chip-verification",
    kind === "answer" && "evidence-chip-answer",
    className,
  );
}

export function EvidenceChip({
  id,
  className,
  title,
}: {
  id: string;
  className?: string;
  title?: string;
}) {
  return (
    <span className={evidenceChipClass(id, className)} title={title ?? `证据 ${id}`}>
      {id}
    </span>
  );
}

export const EVIDENCE_KIND_LABEL: Record<EvidenceKind, string> = {
  finding: "项目分析事实",
  verification: "联网背景核验",
  answer: "面试回答核实",
};
