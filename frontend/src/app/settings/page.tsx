"use client";

/**
 * 设置页（P5）：个人资料状态、每日免费额度与自定义模型配置。
 * API Key 仅保存在当前表单内存中，提交后立即清空；不写入 localStorage。
 */

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, getToken } from "@/lib/api";
import type { LLMConfigUpdate, UserOut } from "@/types/api";

export default function SettingsPage() {
  const router = useRouter();
  const [me, setMe] = useState<UserOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [baseUrl, setBaseUrl] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const user = await api<UserOut>("/users/me");
      setMe(user);
      setBaseUrl(user.llm_base_url ?? "");
      setModel(user.llm_model ?? "");
      setLoadError(null);
      setError(null);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : "加载设置失败");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load, router]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (saving || deleting) return;
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const body: LLMConfigUpdate = {
        base_url: baseUrl.trim(),
        model: model.trim(),
        api_key: apiKey.trim(),
      };
      const updated = await api<UserOut>("/users/me/llm-config", { method: "PUT", json: body });
      setMe(updated);
      setApiKey("");
      setBaseUrl(updated.llm_base_url ?? "");
      setModel(updated.llm_model ?? "");
      setMessage("自定义模型配置已保存，后续解析、面试与报告将使用该模型。");
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败，请稍后重试");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (saving || deleting) return;
    if (!window.confirm("确定删除自定义模型配置吗？删除后将回退项目默认模型，并恢复每日免费额度限制。")) return;
    setError(null);
    setMessage(null);
    setDeleting(true);
    try {
      await api<void>("/users/me/llm-config", { method: "DELETE" });
      setApiKey("");
      setBaseUrl("");
      setModel("");
      setMe(await api<UserOut>("/users/me"));
      setMessage("已删除自定义模型配置，后续将使用项目默认模型。");
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败，请稍后重试");
    } finally {
      setDeleting(false);
    }
  }

  const busy = saving || deleting;
  const canSave = Boolean(baseUrl.trim() && model.trim() && apiKey.trim()) && !busy;

  return (
    <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-10">
      <header className="mb-6 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">设置</h1>
          <p className="mt-1 text-sm text-muted-foreground">账号状态、免费额度与自定义模型配置</p>
        </div>
        <Button variant="outline" asChild><Link href="/">返回首页</Link></Button>
      </header>

      {loading && !me ? (
        <p className="text-sm text-muted-foreground">加载中……</p>
      ) : loadError && !me ? (
        <div role="alert" className="space-y-2 text-sm text-destructive">
          <p>{loadError}</p>
          <Button variant="outline" onClick={() => void load()}>重新加载</Button>
        </div>
      ) : me ? (
        <div className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle>当前状态</CardTitle>
              <CardDescription>账号 {me.username}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p>
                模型来源：
                <span className="font-medium">
                  {me.has_custom_llm ? `自定义模型（${me.llm_model ?? "已配置"}）` : "项目默认模型"}
                </span>
              </p>
              {me.has_custom_llm && me.llm_base_url ? (
                <p className="break-all text-muted-foreground">接口地址：{me.llm_base_url}</p>
              ) : null}
              <p>
                每日免费面试额度：
                <span className="font-medium">
                  {me.has_custom_llm
                    ? "不占用（使用自定义模型）"
                    : `剩余 ${me.quota_remaining} / 4 场（今日已用 ${me.quota_used} 场）`}
                </span>
              </p>
              <p className="text-xs text-muted-foreground">
                免费额度按服务器本地日期每日重置；API Key 仅加密存储，页面与接口不会回显。
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{me.has_custom_llm ? "修改自定义模型" : "配置自定义模型"}</CardTitle>
              <CardDescription>
                支持 OpenAI 兼容接口；base_url 必须为 HTTPS 地址。配置生效后解析、面试、核验与报告均使用该模型。
              </CardDescription>
            </CardHeader>
            <form onSubmit={handleSave}>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="baseUrl">接口地址（HTTPS）</Label>
                  <Input
                    id="baseUrl"
                    type="url"
                    placeholder="https://api.example.com/v1"
                    autoComplete="off"
                    value={baseUrl}
                    disabled={busy}
                    onChange={(e) => setBaseUrl(e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="model">模型名称</Label>
                  <Input
                    id="model"
                    placeholder="例如 deepseek-chat"
                    autoComplete="off"
                    value={model}
                    disabled={busy}
                    onChange={(e) => setModel(e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="apiKey">API Key</Label>
                  <Input
                    id="apiKey"
                    type="password"
                    autoComplete="new-password"
                    placeholder={me.has_custom_llm ? "输入新的 API Key 以保存修改" : "输入 API Key"}
                    value={apiKey}
                    disabled={busy}
                    onChange={(e) => setApiKey(e.target.value)}
                  />
                </div>
                {message ? <p role="status" className="text-sm text-teal-700">{message}</p> : null}
                {error ? <p role="alert" className="text-sm text-destructive">{error}</p> : null}
              </CardContent>
              <CardFooter className="flex flex-wrap gap-2">
                <Button type="submit" disabled={!canSave}>
                  {saving ? "保存中…" : "保存配置"}
                </Button>
                <Button type="button" variant="outline" disabled={busy || !me.has_custom_llm} onClick={() => void handleDelete()}>
                  {deleting ? "删除中…" : "删除自定义配置"}
                </Button>
              </CardFooter>
            </form>
          </Card>
        </div>
      ) : null}
    </main>
  );
}
