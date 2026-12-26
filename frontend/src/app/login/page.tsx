"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, Eye, EyeOff, Info, Loader2 } from "lucide-react";
import { AuthLayout } from "@/components/auth-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, setToken } from "@/lib/api";
import { useRegistrationEnabled } from "@/lib/registration";
import type { LoginRequest, TokenResponse } from "@/types/api";

export default function LoginPage() {
  const router = useRouter();
  const registrationEnabled = useRegistrationEnabled();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!username || !password) {
      setError("请输入用户名和密码");
      return;
    }
    setSubmitting(true);
    try {
      const body: LoginRequest = { username, password };
      const res = await api<TokenResponse>("/auth/login", { json: body });
      setToken(res.token);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "登录失败，请稍后重试");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout>
      <section className="rounded-2xl border border-border bg-card p-6 shadow-[var(--shadow-float)] sm:p-8">
        <div className="mb-6">
          <p className="eyebrow">WELCOME BACK</p>
          <h1 className="mt-2 text-[22px] font-semibold tracking-[-0.025em] text-foreground">欢迎回来</h1>
          <p className="mt-1.5 text-[13px] leading-6 text-muted-foreground">登录后继续你的面试训练。</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="username">用户名</Label>
            <Input
              id="username"
              autoComplete="username"
              placeholder="字母、数字或下划线"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="h-10"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="password">密码</Label>
            <div className="relative">
              <Input
                id="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="输入密码"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="h-10 pr-11"
              />
              <button
                type="button"
                aria-label={showPassword ? "隐藏密码" : "显示密码"}
                aria-pressed={showPassword}
                className="absolute top-1/2 right-1 grid size-8 -translate-y-1/2 place-items-center rounded-md text-[#71859b] transition-colors hover:bg-muted hover:text-foreground"
                onClick={() => setShowPassword((value) => !value)}
              >
                {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
              </button>
            </div>
          </div>

          {error ? (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3 py-2.5 text-xs leading-5 text-[#a3313a]"
            >
              <AlertCircle className="mt-0.5 size-3.5 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}

          <Button type="submit" size="lg" className="mt-1 h-10 w-full" disabled={submitting}>
            {submitting ? <Loader2 className="animate-spin" /> : null}
            {submitting ? "登录中……" : "登录"}
            {!submitting ? <ArrowRight /> : null}
          </Button>
        </form>

        {registrationEnabled === true ? (
          <p className="mt-5 text-center text-xs text-muted-foreground">
            还没有账号？{" "}
            <Link href="/register" className="font-semibold text-primary underline-offset-4 hover:underline">
              注册一个
            </Link>
          </p>
        ) : registrationEnabled === false ? (
          <div className="soft-note mt-5 flex items-start gap-2 px-3 py-2.5 text-[11.5px] leading-5">
            <Info className="mt-0.5 size-3.5 shrink-0" />
            <span>暂未开放注册，请联系管理员获取测试账号。</span>
          </div>
        ) : (
          <p className="mt-5 text-center text-[11px] text-muted-foreground">正在确认账号选项……</p>
        )}

        <div className="mt-5 border-t border-border pt-4 text-center text-[11px] leading-5 text-muted-foreground">
          登录后可查看自己的面试记录与评估报告
        </div>
      </section>
    </AuthLayout>
  );
}
