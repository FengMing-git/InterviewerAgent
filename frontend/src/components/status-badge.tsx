"use client";

/**
 * 状态徽标：后台任务多态 + 面试状态的中文与配色（准备页 / 首页 / 面试页共用）。
 * 颜色仅作辅助，文本始终明确显示当前状态。
 */

import { Badge } from "@/components/ui/badge";
import type { InterviewStatus, TaskStatus } from "@/types/api";

type BadgeVariant = "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info" | "muted";

const TASK_STATUS: Record<TaskStatus, { label: string; variant: BadgeVariant }> = {
  pending: { label: "等待中", variant: "muted" },
  running: { label: "进行中", variant: "info" },
  done: { label: "已完成", variant: "success" },
  partial: { label: "部分完成", variant: "warning" },
  failed: { label: "失败", variant: "destructive" },
  needs_repos: { label: "待补充仓库", variant: "warning" },
};

const INTERVIEW_STATUS: Record<InterviewStatus, { label: string; variant: BadgeVariant }> = {
  preparing: { label: "准备中", variant: "secondary" },
  awaiting_confirm: { label: "待确认画像", variant: "warning" },
  initializing: { label: "初始化中", variant: "info" },
  ready: { label: "就绪", variant: "success" },
  queued: { label: "排队中", variant: "warning" },
  running: { label: "面试进行中", variant: "info" },
  finished: { label: "已结束", variant: "success" },
  aborted: { label: "已中止", variant: "destructive" },
};

function StatusDot() {
  return <span aria-hidden="true" className="inline-block size-1.5 shrink-0 rounded-full bg-current opacity-80" />;
}

export function TaskStatusBadge({ status }: { status: TaskStatus }) {
  const meta = TASK_STATUS[status] ?? { label: status, variant: "muted" as const };
  return (
    <Badge variant={meta.variant}>
      <StatusDot />
      {meta.label}
    </Badge>
  );
}

export function InterviewStatusBadge({ status }: { status: InterviewStatus }) {
  const meta = INTERVIEW_STATUS[status] ?? { label: status, variant: "muted" as const };
  return (
    <Badge variant={meta.variant}>
      <StatusDot />
      {meta.label}
    </Badge>
  );
}

export function interviewStatusLabel(status: InterviewStatus): string {
  return INTERVIEW_STATUS[status]?.label ?? status;
}
