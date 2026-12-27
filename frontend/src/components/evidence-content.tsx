import { ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { EvidenceChip } from "@/components/evidence-chip";
import { cn } from "@/lib/utils";
import type { EvidenceCitation } from "@/types/api";

const LABELS = {
  verified: "已核实",
  contradicted: "存在矛盾",
  suspicious: "有疑点",
  unverifiable: "无法核验",
};

const STATUS_VARIANT: Record<NonNullable<EvidenceCitation["status"]>, "success" | "destructive" | "warning" | "secondary"> = {
  verified: "success",
  contradicted: "destructive",
  suspicious: "warning",
  unverifiable: "secondary",
};

export function EvidenceContent({ item, className }: { item: EvidenceCitation; className?: string }) {
  // 核验条目 text 为简历陈述，note 为结论说明；回答核实两者可能相同，避免重复展示。
  const note = item.note && item.note !== item.text ? item.note : null;

  return (
    <div className={cn("space-y-3 text-[13px] leading-relaxed [overflow-wrap:anywhere]", className)}>
      <div className="flex items-start gap-2.5">
        <EvidenceChip id={item.id} className="mt-0.5 shrink-0" />
        {item.status && (
          <Badge variant={STATUS_VARIANT[item.status]} className="mt-0.5 shrink-0">
            {LABELS[item.status]}
          </Badge>
        )}
        <p className="min-w-0 flex-1 whitespace-pre-wrap text-foreground">{item.text}</p>
      </div>
      {note && <p className="whitespace-pre-wrap text-muted-foreground">{note}</p>}
      {item.sources.length > 0 && (
        <div className="space-y-2.5 border-t border-border/80 pt-3">
          <p className="text-[11px] font-semibold tracking-[0.06em] text-muted-foreground">
            {item.sources.length} 个来源
          </p>
          {item.sources.map((source, i) => (
            <div key={`${source.url}-${i}`} className="space-y-1.5">
              {/^https?:\/\//i.test(source.url) && (
                <a
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-start gap-1 text-xs font-medium text-[#2166ad] underline-offset-2 hover:text-primary hover:underline"
                >
                  <span className="min-w-0 [overflow-wrap:anywhere]">{source.title || source.url}</span>
                  <ExternalLink className="mt-0.5 size-3 shrink-0 print:hidden" />
                  {source.title && <span className="hidden print:inline">（{source.url}）</span>}
                </a>
              )}
              {source.snippet && (
                <blockquote className="whitespace-pre-wrap rounded-r-md border-l-2 border-[#bdcfe2] bg-[#f6f9fc] px-3 py-2 text-xs leading-relaxed text-[#526b84]">
                  {source.snippet}
                </blockquote>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
