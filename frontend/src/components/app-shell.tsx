"use client";

import { useEffect, useState, type ComponentType, type ReactNode } from "react";
import Link from "next/link";
import {
  BrainCircuit,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { UserOut } from "@/types/api";

export type ActiveNav = "home" | "new" | "prepare" | "interview" | "report" | "replay" | "settings";

export interface Crumb {
  label: string;
  href?: string;
}

interface NavItem {
  key: ActiveNav;
  href: string;
  label: string;
  icon: ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { key: "home", href: "/", label: "训练台", icon: LayoutDashboard },
  { key: "new", href: "/new", label: "新建面试", icon: Plus },
  { key: "settings", href: "/settings", label: "模型与设置", icon: Settings },
];

interface AppShellProps {
  active: ActiveNav;
  breadcrumbs: Crumb[];
  topRight?: ReactNode;
  asideCard?: ReactNode;
  user?: UserOut | null;
  onLogout?: () => void;
  wide?: boolean;
  children: ReactNode;
}

/**
 * 登录后的统一工作台外壳：深色侧栏 + 顶栏面包屑 + 浅色内容区。
 * 窄屏下侧栏变为抽屉；仅承担导航与展示，不发起数据请求。
 */
export function AppShell({
  active,
  breadcrumbs,
  topRight,
  asideCard,
  user,
  onLogout,
  wide = false,
  children,
}: AppShellProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const displayName = user?.display_name || user?.username || "";

  useEffect(() => {
    if (!menuOpen) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setMenuOpen(false);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [menuOpen]);

  return (
    <div className="min-h-screen bg-background lg:grid lg:grid-cols-[208px_minmax(0,1fr)] print:block">
      <button
        type="button"
        aria-label="关闭导航"
        tabIndex={menuOpen ? 0 : -1}
        className={cn(
          "fixed inset-0 z-40 bg-[#07182c]/55 backdrop-blur-[1px] transition-opacity lg:hidden print:hidden",
          menuOpen ? "pointer-events-auto opacity-100" : "pointer-events-none opacity-0",
        )}
        onClick={() => setMenuOpen(false)}
      />

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex w-[228px] flex-col bg-sidebar text-sidebar-foreground shadow-2xl transition-transform duration-200 ease-out lg:sticky lg:top-0 lg:z-auto lg:h-screen lg:w-auto lg:translate-x-0 lg:shadow-none print:hidden",
          menuOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <div className="flex h-full min-h-0 flex-col px-3.5 py-5">
          <div className="flex items-center justify-between gap-2 px-1.5">
            <Link
              href="/"
              onClick={() => setMenuOpen(false)}
              className="flex min-w-0 items-center gap-2.5 rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-sidebar-ring"
            >
              <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-[#2e7fe8] text-white shadow-[0_6px_16px_rgba(20,93,202,0.35)]">
                <BrainCircuit className="size-[20px]" />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-[14px] leading-tight font-bold tracking-[-0.01em] text-white">
                  InterviewerAgent
                </span>
                <span className="mt-1 block text-[8.5px] leading-none font-semibold tracking-[0.16em] text-[#8eafd3]">
                  INTERVIEW STUDIO
                </span>
              </span>
            </Link>
            <button
              type="button"
              aria-label="关闭导航"
              className="grid size-8 place-items-center rounded-lg text-[#adc3dd] transition-colors hover:bg-white/10 hover:text-white lg:hidden"
              onClick={() => setMenuOpen(false)}
            >
              <X className="size-4" />
            </button>
          </div>

          <nav aria-label="主要导航" className="mt-8 grid gap-1">
            <p className="px-2.5 pb-2 text-[10px] font-semibold tracking-[0.14em] text-[#7f9fc3]">工作区</p>
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = active === item.key;
              return (
                <Link
                  key={item.key}
                  href={item.href}
                  onClick={() => setMenuOpen(false)}
                  aria-current={isActive ? "page" : undefined}
                  className={cn(
                    "flex items-center gap-2.5 rounded-lg border border-transparent px-2.5 py-2.5 text-[13px] font-medium transition-colors outline-none focus-visible:ring-2 focus-visible:ring-sidebar-ring",
                    isActive
                      ? "border-[#406691] bg-[#274c77] font-semibold text-white"
                      : "text-[#b4c8e0] hover:bg-white/[0.07] hover:text-white",
                  )}
                >
                  <Icon className="size-[17px] shrink-0" />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="mt-6 flex-1" aria-hidden="true" />

          <div className="space-y-3">
            {asideCard ?? (
              <div className="rounded-xl border border-white/10 bg-white/[0.055] p-3.5 text-[11px] leading-[1.7] text-[#b8cde5]">
                <p className="flex items-center gap-1.5 text-xs font-semibold text-white/95">
                  <ShieldCheck className="size-3.5 text-[#83b9ff]" />
                  证据驱动的模拟面试
                </p>
                <p className="mt-1.5">
                  解析简历、分析公开仓库，用可回查的证据出题。每一道问题都有依据。
                </p>
              </div>
            )}

            {user ? (
              <div className="flex items-center gap-2.5 border-t border-sidebar-border px-1 pt-4">
                <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-[#3d6596] text-xs font-bold text-[#eef5ff]">
                  {displayName.slice(0, 1).toUpperCase()}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-xs font-semibold text-white">{displayName}</span>
                  <span className="block truncate text-[10px] text-[#91afd2]">@{user.username}</span>
                </span>
                {onLogout ? (
                  <button
                    type="button"
                    aria-label="退出登录"
                    title="退出登录"
                    className="grid size-8 shrink-0 place-items-center rounded-lg text-[#99b6d7] transition-colors hover:bg-white/10 hover:text-white"
                    onClick={onLogout}
                  >
                    <LogOut className="size-4" />
                  </button>
                ) : null}
              </div>
            ) : (
              <div className="flex items-center gap-2 border-t border-sidebar-border px-1 pt-4 text-[11px] text-[#91afd2]">
                <ShieldCheck className="size-3.5 shrink-0" />
                <span className="min-w-0 flex-1 leading-4">内容由 AI 生成，仅供训练参考</span>
                {onLogout ? (
                  <button
                    type="button"
                    aria-label="退出登录"
                    title="退出登录"
                    className="grid size-8 shrink-0 place-items-center rounded-lg text-[#99b6d7] transition-colors hover:bg-white/10 hover:text-white"
                    onClick={onLogout}
                  >
                    <LogOut className="size-4" />
                  </button>
                ) : null}
              </div>
            )}
          </div>
        </div>
      </aside>

      <div className="min-w-0 print:block">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border bg-card/90 px-4 backdrop-blur-md sm:px-6 lg:px-8 print:hidden">
          <button
            type="button"
            aria-label="打开导航"
            className="grid size-9 shrink-0 place-items-center rounded-lg border border-border bg-card text-[#405a76] transition-colors hover:bg-muted lg:hidden"
            onClick={() => setMenuOpen(true)}
          >
            <Menu className="size-[18px]" />
          </button>
          <nav aria-label="面包屑" className="flex min-w-0 flex-1 items-center gap-1.5 text-xs text-muted-foreground">
            {breadcrumbs.map((crumb, index) => {
              const last = index === breadcrumbs.length - 1;
              return (
                <span key={`${crumb.label}-${index}`} className="flex min-w-0 items-center gap-1.5">
                  {index > 0 ? <span aria-hidden="true" className="text-[#a6b6c8]">/</span> : null}
                  {crumb.href && !last ? (
                    <Link href={crumb.href} className="shrink-0 transition-colors hover:text-primary">
                      {crumb.label}
                    </Link>
                  ) : (
                    <span className={cn("truncate", last ? "font-semibold text-foreground" : "")}>{crumb.label}</span>
                  )}
                </span>
              );
            })}
          </nav>
          {topRight ? <div className="flex shrink-0 items-center gap-2">{topRight}</div> : null}
        </header>
        <main
          className={cn(
            "mx-auto w-full px-4 py-6 sm:px-6 lg:px-8 lg:py-7 print:max-w-none print:p-0",
            wide ? "max-w-[1360px]" : "max-w-[1280px]",
          )}
        >
          {children}
        </main>
      </div>
    </div>
  );
}
