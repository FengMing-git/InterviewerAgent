import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function PageHeader({
  title,
  titleAddon,
  description,
  actions,
  className,
}: {
  title: ReactNode;
  titleAddon?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between", className)}>
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-[24px] leading-tight font-semibold tracking-[-0.025em] text-foreground sm:text-[27px]">
            {title}
          </h1>
          {titleAddon ? <span className="flex flex-wrap items-center gap-2">{titleAddon}</span> : null}
        </div>
        {description ? (
          <p className="mt-1.5 max-w-3xl text-[12.5px] leading-6 text-muted-foreground">{description}</p>
        ) : null}
      </div>
      {actions ? <div className="flex shrink-0 flex-wrap items-center gap-2 print:hidden">{actions}</div> : null}
    </div>
  );
}
