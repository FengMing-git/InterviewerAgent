import { ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { EvidenceCitation } from "@/types/api";

const LABELS = {
  verified: "已核实", contradicted: "存在矛盾", suspicious: "有疑点", unverifiable: "无法核验",
};

export function EvidenceContent({ item }: { item: EvidenceCitation }) {
  return (
    <div className="space-y-2 text-sm leading-relaxed [overflow-wrap:anywhere]">
      <p className="whitespace-pre-wrap">
        {item.status && <Badge variant="secondary" className="mr-2">{LABELS[item.status]}</Badge>}
        {item.text}
      </p>
      {item.note && <p>{item.note}</p>}
      {item.sources.map((source, i) => (
        <div key={i} className="space-y-1 text-xs text-muted-foreground">
          {/^https?:\/\//i.test(source.url) && (
            <a href={source.url} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2 hover:text-foreground">
              {source.title || source.url}
              <ExternalLink className="ml-1 inline size-3 print:hidden" />
              {source.title && <span className="hidden print:inline">（{source.url}）</span>}
            </a>
          )}
          {source.snippet && <blockquote className="whitespace-pre-wrap border-l-2 pl-3">{source.snippet}</blockquote>}
        </div>
      ))}
    </div>
  );
}
