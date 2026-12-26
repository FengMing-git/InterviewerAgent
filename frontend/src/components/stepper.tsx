import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

/** 向导步骤条：步骤名称与当前步均以文字表达，不仅依赖颜色。 */
export function Stepper({
  steps,
  current,
  ariaLabel = "流程进度",
  className,
}: {
  steps: string[];
  current: number;
  ariaLabel?: string;
  className?: string;
}) {
  // 五阶段面试在窄屏下用等分的纵向“圆点在上、名称在下”，避免中文标签被截断。
  const dense = steps.length > 4;

  return (
    <ol
      aria-label={ariaLabel}
      className={cn(
        "flex flex-wrap items-center gap-x-2 gap-y-2 rounded-xl border border-border bg-card px-4 py-3 shadow-[var(--shadow-card)] sm:flex-nowrap sm:gap-x-0",
        dense && "max-sm:grid max-sm:grid-cols-5 max-sm:gap-0 max-sm:px-2 max-sm:py-2.5",
        className,
      )}
    >
      {steps.map((label, index) => {
        const number = index + 1;
        const done = number < current;
        const active = number === current;
        return (
          <li
            key={label}
            aria-current={active ? "step" : undefined}
            className={cn(
              "flex min-w-0 flex-1 items-center gap-2",
              dense ? "max-sm:flex-col max-sm:justify-start max-sm:gap-1 max-sm:text-center sm:last:flex-none" : "last:flex-none",
            )}
          >
            <span
              className={cn(
                "grid size-6 shrink-0 place-items-center rounded-full text-[10px] font-bold ring-1 ring-inset",
                dense && "max-sm:size-5 max-sm:text-[9px]",
                done && "bg-[#e5f5ef] text-[#17796f] ring-[#c5e5db]",
                active && "bg-primary text-primary-foreground ring-primary shadow-[0_0_0_3px_rgba(28,101,216,0.12)]",
                !done && !active && "bg-[#f4f7fb] text-[#74879c] ring-[#dbe4ee]",
              )}
            >
              {done ? <Check className="size-3.5" /> : number}
            </span>
            <span
              className={cn(
                "text-xs font-medium sm:text-[13px]",
                active && "font-semibold text-primary",
                done && "text-foreground",
                !done && !active && "text-muted-foreground",
                dense
                  ? "max-sm:text-center max-sm:text-[10px] max-sm:leading-4 max-sm:whitespace-normal sm:truncate"
                  : "truncate",
              )}
            >
              {label}
            </span>
            {index < steps.length - 1 ? (
              <span
                aria-hidden="true"
                className={cn("mx-1 hidden h-px flex-1 sm:block", done ? "bg-[#b4d8e8]" : "bg-[#dbe4ee]")}
              />
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
