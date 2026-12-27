"use client";

/**
 * 标签输入器：技能 / 技术栈等字符串列表的编辑控件。
 * 回车或逗号提交，点击 × 删除；受控组件（value 为 string[]）。
 */

import { useState } from "react";
import { X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

interface TagInputProps {
  value: string[];
  onChange: (next: string[]) => void;
  placeholder?: string;
  className?: string;
  disabled?: boolean;
}

export function TagInput({
  value,
  onChange,
  placeholder,
  className,
  disabled,
}: TagInputProps) {
  const [draft, setDraft] = useState("");

  function commit() {
    const items = draft
      .split(/[,，]/)
      .map((s) => s.trim())
      .filter((s) => s && !value.includes(s));
    if (items.length) onChange([...value, ...items]);
    setDraft("");
  }

  return (
    <div className={cn("space-y-1.5", className)}>
      <div
        className={cn(
          "flex min-h-9 w-full flex-wrap items-center gap-1.5 rounded-lg border border-input bg-card px-2 py-1.5 transition-[border-color,box-shadow] focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/20",
          disabled && "border-border bg-[#f2f5f9]",
        )}
      >
        {value.map((tag) => (
          <span
            key={tag}
            className="inline-flex max-w-full items-center gap-1 rounded-md border border-[#dbe5f0] bg-[#eef3f9] py-0.5 pr-1 pl-2 text-xs font-medium text-[#36526f]"
          >
            <span className="truncate">{tag}</span>
            {!disabled && (
              <button
                type="button"
                aria-label={`删除 ${tag}`}
                className="grid size-4 shrink-0 place-items-center rounded text-[#70859c] transition-colors hover:bg-white/70 hover:text-destructive"
                onClick={() => onChange(value.filter((t) => t !== tag))}
              >
                <X className="size-3" />
              </button>
            )}
          </span>
        ))}
        <Input
          value={draft}
          disabled={disabled}
          placeholder={value.length ? "" : (placeholder ?? "输入后按回车或逗号添加")}
          className="h-6 min-w-24 flex-1 border-0 bg-transparent px-1 py-0 shadow-none focus-visible:border-transparent focus-visible:ring-0 disabled:border-transparent disabled:bg-transparent"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === "," || e.key === "，") {
              e.preventDefault();
              commit();
            } else if (e.key === "Backspace" && !draft && value.length) {
              onChange(value.slice(0, -1));
            }
          }}
          onBlur={commit}
        />
      </div>
    </div>
  );
}
