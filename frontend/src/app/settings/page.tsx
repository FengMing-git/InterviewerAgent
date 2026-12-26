"use client";

/**
 * 设置页（P5）：个人资料状态、每日免费额度与自定义模型配置。
 * API Key 仅保存在当前表单内存中，提交后立即清空；不写入 localStorage。
 */

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  CheckCircle2,
  Code2,
  Eye,
  EyeOff,
  Info,
  Loader2,
  Lock,
  ShieldCheck,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, getToken, setToken } from "@/lib/api";
import type { LLMConfigUpdate, UserOut } from "@/types/api";

export default function SettingsPage() {
  const router = useRouter();
  const [me, setMe] = useState<UserOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [baseUrl, setBaseUrl] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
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

  function handleLogout() {
    setToken(null);
    router.replace("/login");
  }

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
      setShowKey(false);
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
    setError(null);
    setMessage(null);
    setDeleting(true);
    try {
      await api<void>("/users/me/llm-config", { method: "DELETE" });
      setApiKey("");
      setShowKey(false);
      setBaseUrl("");
      setModel("");
      setMe(await api<UserOut>("/users/me"));
      setMessage("已删除自定义模型配置，后续将使用项目默认模型。");
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败，请稍后重试");
    } finally {
      setDeleting(false);
      setDeleteConfirmOpen(false);
    }
  }

  const busy = saving || deleting;
  const canSave = Boolean(baseUrl.trim() && model.trim() && apiKey.trim()) && !busy;
  const saveHint = canSave
    ? "保存后立即对后续任务生效。"
    : me?.has_custom_llm && !apiKey.trim()
      ? "当前配置已保存；如需修改接口或模型，请重新输入 API Key。"
      : "请完整填写接口地址、模型名称与 API Key 后保存。";

  return (
    <AppShell
      active="settings"
      user={me}
      onLogout={handleLogout}
      breadcrumbs={[{ label: "工作区", href: "/" }, { label: "模型与设置" }]}
      topRight={
        me ? <span className="hidden text-[11px] text-muted-foreground sm:inline">账号 @{me.username}</span> : null
      }
      asideCard={
        <div className="rounded-xl border border-white/10 bg-white/[0.055] p-3.5 text-[11px] leading-[1.7] text-[#b8cde5]">
          <p className="flex items-center gap-1.5 text-xs font-semibold text-white/95">
            <Lock className="size-3.5 text-[#83b9ff]" />
            密钥不会回显
          </p>
          <p className="mt-1.5">
            API Key 仅加密存储。保存或修改时需重新输入，当前值与脱敏片段都不会显示在页面上。
          </p>
        </div>
      }
    >
      <div className="space-y-5">
        <PageHeader
          title="模型与设置"
          description="查看账号状态与每日免费额度，或配置兼容 OpenAI 协议的自定义模型。"
          actions={
            <Button asChild variant="outline">
              <Link href="/">返回训练台</Link>
            </Button>
          }
        />

        {loading && !me ? (
          <div className="space-y-4" aria-label="正在加载设置">
            <div className="panel space-y-4 p-5 sm:p-6">
              <div className="skeleton h-4 w-28" />
              <div className="grid gap-3 md:grid-cols-3">
                <div className="skeleton h-24 w-full" />
                <div className="skeleton h-24 w-full" />
                <div className="skeleton h-24 w-full" />
              </div>
            </div>
            <div className="panel space-y-4 p-5 sm:p-6">
              <div className="skeleton h-4 w-40" />
              <div className="skeleton h-9 w-full" />
              <div className="skeleton h-9 w-full" />
              <div className="skeleton h-9 w-full" />
            </div>
          </div>
        ) : loadError && !me ? (
          <div role="alert" className="panel p-6">
            <div className="flex items-start gap-2.5 text-sm text-destructive">
              <AlertCircle className="mt-0.5 size-4 shrink-0" />
              <span>{loadError}</span>
            </div>
            <Button variant="outline" className="mt-4" onClick={() => void load()}>
              重新加载
            </Button>
          </div>
        ) : me ? (
          <>
            <section className="panel p-5 sm:p-6">
              <div className="panel-header border-b border-border pb-4">
                <div>
                  <h2 className="panel-title">当前状态</h2>
                  <p className="panel-desc">
                    账号 {me.username}
                    {me.display_name ? ` · ${me.display_name}` : ""}
                  </p>
                </div>
                <Badge variant={me.has_custom_llm ? "success" : "secondary"}>
                  {me.has_custom_llm ? "使用自定义模型" : "使用项目默认模型"}
                </Badge>
              </div>

              <div className="mt-4 grid gap-3 md:grid-cols-3">
                <div className="rounded-xl border border-border bg-[#f8fafd] p-4">
                  <span className="eyebrow">当前模型</span>
                  <div className="mt-2.5 flex items-center gap-2.5">
                    <span className="grid size-9 shrink-0 place-items-center rounded-[9px] bg-[#e7f0ff] text-primary">
                      <Code2 className="size-[17px]" />
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-[13px] font-semibold text-foreground">
                        {me.has_custom_llm ? (me.llm_model ?? "已配置") : "项目默认模型"}
                      </p>
                      <p className="mt-0.5 text-[11px] text-muted-foreground">
                        {me.has_custom_llm ? "个人自定义配置" : "由项目统一提供"}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-border bg-[#f8fafd] p-4">
                  <span className="eyebrow">每日免费面试额度</span>
                  {me.has_custom_llm ? (
                    <>
                      <p className="mt-2.5 text-[24px] leading-none font-bold tracking-[-0.03em] text-[#177069]">
                        不占用
                      </p>
                      <p className="mt-2.5 text-[11px] text-muted-foreground">已配置自定义模型，不消耗免费场次。</p>
                    </>
                  ) : (
                    <>
                      <p className="mt-2.5 flex items-baseline gap-1.5">
                        <span className="text-[26px] leading-none font-bold tracking-[-0.04em] text-foreground tabular-nums">
                          {me.quota_remaining}
                        </span>
                        <span className="text-xs text-muted-foreground">/ 4 场可用</span>
                      </p>
                      <p className="mt-2.5 text-[11px] text-muted-foreground">
                        今日已用 {me.quota_used} 场，额度每日重置。
                      </p>
                    </>
                  )}
                </div>

                <div className="rounded-xl border border-border bg-[#f8fafd] p-4">
                  <span className="eyebrow">接口地址</span>
                  <p className="mt-2.5 font-mono text-[12px] leading-5 font-medium break-all text-foreground">
                    {me.has_custom_llm && me.llm_base_url ? me.llm_base_url : "由项目统一配置"}
                  </p>
                  <p className="mt-2 text-[11px] text-muted-foreground">
                    {me.has_custom_llm ? "仅允许 HTTPS 公网地址" : "无需在页面中配置"}
                  </p>
                </div>
              </div>

              <p className="mt-4 flex items-start gap-2 text-[11px] leading-5 text-muted-foreground">
                <Info className="mt-0.5 size-3.5 shrink-0" />
                <span>免费额度按服务器本地日期每日重置；API Key 仅加密存储，页面与接口都不会回显。</span>
              </p>
            </section>

            <section className="panel p-5 sm:p-6">
              <div className="panel-header">
                <div>
                  <h2 className="panel-title">{me.has_custom_llm ? "修改自定义模型" : "配置自定义模型"}</h2>
                  <p className="panel-desc">
                    支持 OpenAI 兼容接口，接口地址必须为 HTTPS。配置生效后，解析、核验、面试与报告均使用该模型。
                  </p>
                </div>
                <Badge variant="outline" className="shrink-0">
                  密钥不回显
                </Badge>
              </div>

              <form onSubmit={handleSave} className="mt-5">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="baseUrl">接口地址（HTTPS）</Label>
                    <Input
                      id="baseUrl"
                      type="url"
                      placeholder="https://api.example.com/v1"
                      autoComplete="off"
                      className="font-mono text-[12px]"
                      value={baseUrl}
                      disabled={busy}
                      onChange={(e) => setBaseUrl(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="model">模型名称</Label>
                    <Input
                      id="model"
                      placeholder="例如 deepseek-chat"
                      autoComplete="off"
                      className="font-mono text-[12px]"
                      value={model}
                      disabled={busy}
                      onChange={(e) => setModel(e.target.value)}
                    />
                  </div>
                </div>

                <div className="mt-4 space-y-1.5">
                  <Label htmlFor="apiKey">
                    API Key <span className="font-normal text-muted-foreground">· 修改时需重新输入</span>
                  </Label>
                  <div className="relative">
                    <Input
                      id="apiKey"
                      type={showKey ? "text" : "password"}
                      autoComplete="new-password"
                      className="pr-11 font-mono text-[12px]"
                      placeholder={me.has_custom_llm ? "输入新的 API Key 以保存修改" : "输入 API Key"}
                      value={apiKey}
                      disabled={busy}
                      onChange={(e) => setApiKey(e.target.value)}
                    />
                    <button
                      type="button"
                      aria-label={showKey ? "隐藏 API Key" : "显示 API Key"}
                      aria-pressed={showKey}
                      disabled={busy}
                      className="absolute top-1/2 right-1 grid size-8 -translate-y-1/2 place-items-center rounded-md text-[#71859b] transition-colors hover:bg-muted hover:text-foreground disabled:opacity-50"
                      onClick={() => setShowKey((value) => !value)}
                    >
                      {showKey ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                    </button>
                  </div>
                </div>

                <div className="soft-note mt-4 flex items-start gap-2.5 px-3.5 py-3 text-[11.5px] leading-5">
                  <ShieldCheck className="mt-0.5 size-4 shrink-0" />
                  <span>
                    API Key 只保存在当前表单内存中，提交后立即清空，不会写入浏览器存储；接口会拦截本机、回环与内网地址。
                  </span>
                </div>

                {message ? (
                  <div role="status" className="success-note mt-4 flex items-start gap-2 px-3.5 py-2.5 text-xs leading-5">
                    <CheckCircle2 className="mt-0.5 size-3.5 shrink-0" />
                    <span>{message}</span>
                  </div>
                ) : null}
                {error ? (
                  <div role="alert" className="mt-4 flex items-start gap-2 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3.5 py-2.5 text-xs leading-5 text-[#a3313a]">
                    <AlertCircle className="mt-0.5 size-3.5 shrink-0" />
                    <span>{error}</span>
                  </div>
                ) : null}

                <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <Button type="submit" disabled={!canSave}>
                      {saving ? <Loader2 className="animate-spin" /> : null}
                      {saving ? "保存中…" : "保存配置"}
                    </Button>
                    <Button
                      type="button"
                      variant="destructive"
                      disabled={busy || !me.has_custom_llm}
                      onClick={() => setDeleteConfirmOpen(true)}
                    >
                      {deleting ? <Loader2 className="animate-spin" /> : null}
                      {deleting ? "删除中…" : "删除自定义配置"}
                    </Button>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{saveHint}</p>
                </div>
              </form>
            </section>

            <p className="flex items-center justify-center gap-1.5 pb-1 text-center text-[11px] text-muted-foreground">
              <Lock className="size-3.5" />
              自定义模型配置经加密存储；页面不展示或回传已有密钥。
            </p>
          </>
        ) : null}
      </div>

      <ConfirmDialog
        open={deleteConfirmOpen}
        onOpenChange={(open) => {
          if (!open && !deleting) setDeleteConfirmOpen(false);
        }}
        title="删除自定义模型配置"
        description="删除后将回退项目默认模型，并恢复每日免费额度限制。之后如需使用自定义模型，需要重新填写全部配置。"
        confirmLabel={deleting ? "正在删除……" : "删除配置"}
        cancelLabel="保留配置"
        destructive
        busy={deleting}
        onConfirm={() => void handleDelete()}
      />
    </AppShell>
  );
}
