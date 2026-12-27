"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowLeft, ArrowRight, Info, Loader2 } from "lucide-react";
import { AuthLayout } from "@/components/auth-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, setToken } from "@/lib/api";
import { useRegistrationEnabled } from "@/lib/registration";
import type { RegisterRequest, TokenResponse } from "@/types/api";

export default function RegisterPage() {
  const router = useRouter();
  const registrationEnabled = useRegistrationEnabled();
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (username.length < 4 || username.length > 32 || !/^[A-Za-z0-9_]+$/.test(username)) {
      setError("用户名需为 4~32 位字母、数字或下划线");
      return;
    }
    if (password.length < 8 || password.length > 64) {
      setError("密码长度需为 8~64 位");
      return;
    }
    if (password !== password2) {
      setError("两次输入的密码不一致");
      return;
    }
    setSubmitting(true);
    try {
      const body: RegisterRequest = {
        username,
        password,
        display_name: displayName.trim() || null,
      };
      // 注册成功即视为登录（后端直接发 token）
      const res = await api<TokenResponse>("/auth/register", { json: body });
      setToken(res.token);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "注册失败，请稍后重试");
    } finally {
      setSubmitting(false);
    }
  }

  if (registrationEnabled !== true) {
    return (
      <AuthLayout>
        <section className="rounded-2xl border border-border bg-card p-6 shadow-[var(--shadow-float)] sm:p-8">
          <p className="eyebrow">CREATE ACCOUNT</p>
          <h1 className="mt-2 text-[22px] font-semibold tracking-[-0.025em] text-foreground">注册</h1>
          <div className="soft-note mt-5 flex items-start gap-2.5 px-3.5 py-3 text-[12.5px] leading-6">
            {registrationEnabled === null ? (
              <Loader2 className="mt-1 size-4 shrink-0 animate-spin" />
            ) : (
              <Info className="mt-1 size-4 shrink-0" />
            )}
            <span>
              {registrationEnabled === null ? "正在检查注册状态……" : "暂未开放注册，请联系管理员获取测试账号。"}
            </span>
          </div>
          <Button asChild variant="outline" className="mt-6 w-full">
            <Link href="/login">
              <ArrowLeft />
              返回登录
            </Link>
          </Button>
        </section>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout>
      <section className="rounded-2xl border border-border bg-card p-6 shadow-[var(--shadow-float)] sm:p-8">
        <div className="mb-6">
          <p className="eyebrow">CREATE ACCOUNT</p>
          <h1 className="mt-2 text-[22px] font-semibold tracking-[-0.025em] text-foreground">创建账号</h1>
          <p className="mt-1.5 text-[13px] leading-6 text-muted-foreground">开始你的第一次模拟面试。</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="username">用户名</Label>
            <Input
              id="username"
              autoComplete="username"
              placeholder="4~32 位字母、数字或下划线"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="h-10"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="displayName">
              昵称 <span className="font-normal text-muted-foreground">（可选）</span>
            </Label>
            <Input
              id="displayName"
              placeholder="展示用昵称"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="h-10"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="password">密码</Label>
            <Input
              id="password"
              type="password"
              autoComplete="new-password"
              placeholder="8~64 位"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-10"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="password2">确认密码</Label>
            <Input
              id="password2"
              type="password"
              autoComplete="new-password"
              placeholder="再次输入密码"
              value={password2}
              onChange={(e) => setPassword2(e.target.value)}
              className="h-10"
            />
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
            {submitting ? "注册中……" : "注册并登录"}
            {!submitting ? <ArrowRight /> : null}
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-muted-foreground">
          已有账号？{" "}
          <Link href="/login" className="font-semibold text-primary underline-offset-4 hover:underline">
            直接登录
          </Link>
        </p>
      </section>
    </AuthLayout>
  );
}
