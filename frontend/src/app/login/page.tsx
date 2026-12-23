"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { api, setToken } from "@/lib/api";
import { useRegistrationEnabled } from "@/lib/registration";
import type { LoginRequest, TokenResponse } from "@/types/api";

export default function LoginPage() {
  const router = useRouter();
  const registrationEnabled = useRegistrationEnabled();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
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
    <main className="flex flex-1 items-center justify-center px-4 py-16">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle className="text-xl">登录</CardTitle>
          <CardDescription>登录 InterviewerAgent，开始模拟面试</CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="username">用户名</Label>
              <Input
                id="username"
                autoComplete="username"
                placeholder="字母、数字或下划线"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">密码</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            {error ? (
              <p className="text-sm text-destructive" role="alert">
                {error}
              </p>
            ) : null}
          </CardContent>
          <CardFooter className="flex flex-col gap-3">
            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? "登录中……" : "登录"}
            </Button>
            {registrationEnabled === true ? (
              <p className="text-sm text-muted-foreground">
                还没有账号？{" "}
                <Link href="/register" className="text-primary underline-offset-4 hover:underline">
                  注册一个
                </Link>
              </p>
            ) : registrationEnabled === false ? (
              <p className="text-sm text-muted-foreground">
                暂未开放注册，请联系管理员获取测试账号。
              </p>
            ) : null}
          </CardFooter>
        </form>
      </Card>
    </main>
  );
}
