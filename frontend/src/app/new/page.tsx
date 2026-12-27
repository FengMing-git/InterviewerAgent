"use client";

/**
 * 新建面试（准备三步中的第 1 步）：
 * 上传简历（pdf/docx/txt/md，≤10MB）+ 隐私告知勾选；仓库地址从简历自动识别。
 * 提交成功跳 /prepare?id= 轮询解析进度。
 */

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  FileText,
  Info,
  Loader2,
  Lock,
  ShieldCheck,
  UploadCloud,
  X,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { PageHeader } from "@/components/page-header";
import { Stepper } from "@/components/stepper";
import { Modal } from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { apiUpload } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { InterviewCreated } from "@/types/api";

const ACCEPT = ".pdf,.docx,.txt,.md";
const MAX_BYTES = 10 * 1024 * 1024;

const NEXT_STEPS = [
  { title: "解析简历与公开项目", desc: "抽取结构化画像，识别并分析 GitHub 仓库" },
  { title: "确认画像与面试配置", desc: "修正识别偏差，选择面试官风格、难度与岗位" },
  { title: "生成人设与联网核验", desc: "初始化面试官人设、提问方向和公开背景核验" },
  { title: "进入五阶段模拟面试", desc: "开场 → 项目深挖 → 原理追问 → 挑战提问 → 收尾" },
];

function formatSize(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  if (bytes < 1024) return `${Math.max(1, Math.round(bytes))} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

export default function NewInterviewPage() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [consent, setConsent] = useState(false);
  const [privacyDialogOpen, setPrivacyDialogOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const canSubmit = Boolean(file) && consent && !submitting;

  function acceptFile(next: File | null) {
    if (!next) return;
    if (!/\.(pdf|docx|txt|md)$/i.test(next.name)) {
      setFile(null);
      setError("简历格式不支持：仅支持 PDF / DOCX / TXT / MD 文件");
      if (fileRef.current) fileRef.current.value = "";
      return;
    }
    if (next.size > MAX_BYTES) {
      setFile(null);
      setError("简历文件超过 10 MB 上限，请压缩或导出后再上传");
      if (fileRef.current) fileRef.current.value = "";
      return;
    }
    setFile(next);
    setError(null);
  }

  function clearFile() {
    setFile(null);
    setError(null);
    if (fileRef.current) fileRef.current.value = "";
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file || !canSubmit) return;
    setError(null);
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append("resume", file);
      const created = await apiUpload<InterviewCreated>("/interviews", form);
      router.push(`/prepare?id=${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建失败，请稍后重试");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell
      active="new"
      breadcrumbs={[{ label: "工作区", href: "/" }, { label: "新建面试" }]}
      topRight={
        <span className="hidden text-[11px] text-muted-foreground sm:inline">
          第 1 步 / 共 3 步
        </span>
      }
    >
      <div className="mx-auto max-w-5xl space-y-5">
        <PageHeader
          title="新建模拟面试"
          description="上传简历后，系统会抽取结构化画像，并从简历中识别公开 GitHub 项目。仓库地址无需在此填写。"
          actions={
            <Button asChild variant="outline">
              <Link href="/">返回训练台</Link>
            </Button>
          }
        />

        <Stepper steps={["上传与解析", "确认画像", "开始面试"]} current={1} />

        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_292px] lg:items-start">
          <form onSubmit={handleSubmit} className="panel min-w-0 p-5 sm:p-6">
            <div className="panel-header">
              <div>
                <h2 className="panel-title">上传你的简历</h2>
                <p className="panel-desc">
                  仅用于生成本场面试的画像与提问依据。系统会自动识别简历里的 GitHub 地址，你也可以稍后在准备页补充。
                </p>
              </div>
              <Badge variant="secondary" className="shrink-0">≤ 10 MB</Badge>
            </div>

            <div
              role="button"
              tabIndex={0}
              aria-label={file ? `已选择 ${file.name}，点击更换简历文件` : "选择或拖入简历文件"}
              onClick={() => fileRef.current?.click()}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  fileRef.current?.click();
                }
              }}
              onDragEnter={(event) => {
                event.preventDefault();
                setDragging(true);
              }}
              onDragOver={(event) => {
                event.preventDefault();
                setDragging(true);
              }}
              onDragLeave={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false);
              }}
              onDrop={(event) => {
                event.preventDefault();
                setDragging(false);
                acceptFile(event.dataTransfer.files?.[0] ?? null);
              }}
              className={cn(
                "mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed px-5 py-9 text-center transition-[border-color,background-color,box-shadow] outline-none focus-visible:ring-[3px] focus-visible:ring-ring/25 sm:py-10",
                dragging
                  ? "border-primary bg-[#eaf3ff] shadow-[inset_0_0_0_1px_rgba(28,101,216,0.15)]"
                  : file
                    ? "border-[#8cb7e2] bg-[#f7faff]"
                    : "border-[#b8c9dc] bg-[#f8fafd] hover:border-[#82a8d2] hover:bg-[#f2f7fd]",
              )}
            >
              <input
                ref={fileRef}
                id="resume"
                type="file"
                accept={ACCEPT}
                className="sr-only"
                onChange={(e) => acceptFile(e.target.files?.[0] ?? null)}
              />

              {file ? (
                <>
                  <span className="grid size-12 place-items-center rounded-2xl bg-[#e3efff] text-primary">
                    <FileText className="size-6" />
                  </span>
                  <div className="mt-3 flex max-w-full items-center gap-2">
                    <span className="truncate text-sm font-semibold text-foreground">{file.name}</span>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center justify-center gap-2 text-[11px] text-muted-foreground">
                    <span>{formatSize(file.size)}</span>
                    <span aria-hidden="true">·</span>
                    <span className="font-medium text-[#18756c]">已选择，可点击更换</span>
                  </div>
                  <div className="mt-3 flex items-center gap-2">
                    <span className="inline-flex h-8 items-center rounded-lg border border-[#c8dcf0] bg-white px-3 text-xs font-semibold text-[#2462ad]">
                      更换简历文件
                    </span>
                    <button
                      type="button"
                      aria-label="移除已选择的简历"
                      className="grid size-8 place-items-center rounded-lg text-[#7e92a8] transition-colors hover:bg-[#fff0f1] hover:text-destructive"
                      onClick={(event) => {
                        event.stopPropagation();
                        clearFile();
                      }}
                    >
                      <X className="size-4" />
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <span className="grid size-12 place-items-center rounded-2xl bg-[#e6f0ff] text-primary">
                    <UploadCloud className="size-6" />
                  </span>
                  <p className="mt-3 text-sm font-semibold text-foreground">拖入简历到这里，或点击选择文件</p>
                  <p className="mt-1.5 text-[11.5px] text-muted-foreground">支持 PDF / DOCX / TXT / MD，单个文件不超过 10 MB</p>
                  <span className="mt-3 inline-flex h-8 items-center rounded-lg border border-[#c8dcf0] bg-white px-3.5 text-xs font-semibold text-[#2462ad]">
                    选择简历文件
                  </span>
                </>
              )}
            </div>

            <div className="mt-4 rounded-xl border border-[#dbe5f0] bg-[#f6f9fc] p-4">
              <div className="flex flex-wrap items-center gap-x-1 gap-y-2">
                <input
                  id="privacy-consent"
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => {
                    if (e.target.checked) setPrivacyDialogOpen(true);
                    else setConsent(false);
                  }}
                  className="size-4 shrink-0 accent-[#1c65d8]"
                />
                <label htmlFor="privacy-consent" className="ml-1 cursor-pointer text-[13px] font-medium text-[#304b68]">
                  我已阅读并同意
                </label>
                <button
                  type="button"
                  onClick={() => setPrivacyDialogOpen(true)}
                  className="text-[13px] font-semibold text-primary underline underline-offset-4 hover:text-[#1555b9]"
                >
                  《隐私告知》
                </button>
                <span className="ml-auto inline-flex items-center gap-1 text-[10.5px] font-medium text-[#5e7e9f]">
                  <Lock className="size-3.5" />
                  上传前确认
                </span>
              </div>
              <div className="mt-3 grid gap-2 border-t border-[#e2eaf3] pt-3 text-[11px] leading-5 text-muted-foreground sm:grid-cols-3">
                <span>原件保留 30 天后自动清理</span>
                <span>扫描件 PDF 前 10 页可能使用云端 OCR</span>
                <span>仅检索 GitHub 公开仓库与公开网页信息</span>
              </div>
            </div>

            {error ? (
              <div
                role="alert"
                className="mt-4 flex items-start gap-2 rounded-lg border border-[#f0cdd0] bg-[#fff3f4] px-3.5 py-2.5 text-xs leading-5 text-[#a3313a]"
              >
                <AlertCircle className="mt-0.5 size-3.5 shrink-0" />
                <span className="min-w-0 flex-1">{error}</span>
              </div>
            ) : null}

            <div className="mt-5 flex flex-col-reverse gap-3 border-t border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-[11px] leading-5 text-muted-foreground">
                {file && consent
                  ? "已准备好，上传后将自动前往准备页。"
                  : !file
                    ? "请先选择一份简历文件，并确认隐私告知。"
                    : "请先阅读并同意《隐私告知》。"}
              </p>
              <Button type="submit" size="lg" className="shrink-0" disabled={!canSubmit}>
                {submitting ? <Loader2 className="animate-spin" /> : null}
                {submitting ? "正在上传……" : "上传并开始解析"}
                {!submitting ? <ArrowRight /> : null}
              </Button>
            </div>
          </form>

          <aside className="space-y-4">
            <section className="panel p-4 sm:p-5">
              <h2 className="text-[13px] font-semibold text-foreground">接下来会发生什么？</h2>
              <p className="mt-1 text-[11px] leading-5 text-muted-foreground">
                从简历到面试，每一步都会先展示结果供你确认。
              </p>
              <ol className="mt-4 space-y-3.5">
                {NEXT_STEPS.map((step, index) => (
                  <li key={step.title} className="flex gap-2.5">
                    <span className="grid size-6 shrink-0 place-items-center rounded-full bg-[#eaf2ff] text-[10px] font-bold text-primary ring-1 ring-[#cddffb] ring-inset">
                      {index + 1}
                    </span>
                    <span className="min-w-0">
                      <span className="block text-xs font-semibold leading-6 text-foreground">{step.title}</span>
                      <span className="mt-0.5 block text-[11px] leading-5 text-muted-foreground">{step.desc}</span>
                    </span>
                  </li>
                ))}
              </ol>
            </section>

            <div className="soft-note flex items-start gap-2 p-3.5 text-[11px] leading-5">
              <Info className="mt-0.5 size-3.5 shrink-0" />
              <span>如果简历里暂时没有可分析的仓库，仍可确认画像进入面试，稍后再补充。</span>
            </div>
          </aside>
        </div>
      </div>

      <Modal
        open={privacyDialogOpen}
        onOpenChange={setPrivacyDialogOpen}
        title="隐私告知"
        description="上传简历前，请了解以下数据处理方式。"
        eyebrow="PRIVACY NOTICE"
        icon={<ShieldCheck className="size-[18px]" />}
        className="max-w-xl"
        footer={
          <div className="ml-auto flex flex-wrap gap-2">
            <Button type="button" variant="outline" onClick={() => setPrivacyDialogOpen(false)}>
              取消
            </Button>
            <Button
              type="button"
              onClick={() => {
                setConsent(true);
                setPrivacyDialogOpen(false);
              }}
            >
              我已了解并同意
            </Button>
          </div>
        }
      >
        <div className="space-y-4">
          {[
            {
              no: "01",
              title: "简历原件只保留 30 天",
              text: "上传的简历仅用于生成本场面试的结构化画像与提问依据；原件以随机文件名存放，保留 30 天后自动删除（已过期原件会清理并清空记录中的路径，面试对话、画像与报告仍会保留），也可随时删除面试记录一并清除原件。",
            },
            {
              no: "02",
              title: "扫描件 PDF 可能使用云端 OCR",
              text: "无有效文字层的扫描件 PDF 可能调用云端 OCR：最多前 10 页会发送至 AI Studio 进行文字识别；若不愿使用云端 OCR，请上传含可复制文字的 PDF、DOCX、TXT 或 MD 简历。",
            },
            {
              no: "03",
              title: "仅核查公开信息",
              text: "系统会从简历中识别 GitHub 仓库地址或个人主页（github.com/<user>），仅检索对应的公开仓库与公开网页信息，不查询私密数据；请勿在简历中包含与求职无关的敏感信息。",
            },
          ].map((section) => (
            <div key={section.no} className="flex items-start gap-3">
              <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-[#e9f2ff] font-mono text-[10px] font-bold text-[#2261b7]">
                {section.no}
              </span>
              <div className="min-w-0">
                <h3 className="text-[13px] font-semibold text-foreground">{section.title}</h3>
                <p className="mt-1 text-xs leading-6 text-muted-foreground">{section.text}</p>
              </div>
            </div>
          ))}
        </div>
      </Modal>
    </AppShell>
  );
}
