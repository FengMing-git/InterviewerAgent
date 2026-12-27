import type { ReactNode } from "react";
import { BrainCircuit, FileText, MessageSquare, ShieldCheck, History } from "lucide-react";

const PILLARS = [
  { icon: FileText, title: "从真实项目出发", desc: "简历画像 + 公开仓库" },
  { icon: ShieldCheck, title: "给每道题一个依据", desc: "F / C / V 证据记录" },
  { icon: MessageSquare, title: "五阶段陪练", desc: "按难度决定是否追问" },
  { icon: History, title: "每次作答都能回查", desc: "引文、报告与回放" },
];

/** 登录 / 注册共用的品牌侧与表单容器。窄屏时省略宣传区，保留紧凑品牌标识。 */
export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#f4f8fd] px-4 py-8 sm:px-6 lg:py-10">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-36 -left-28 size-[560px] rounded-full bg-[#dce9ff] opacity-70 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-28 -bottom-40 size-[520px] rounded-full bg-[#dcf3ee] opacity-65 blur-3xl"
      />

      <div className="relative mx-auto grid w-full max-w-[1120px] items-center gap-10 lg:grid-cols-[1.04fr_0.96fr] lg:gap-16">
        <section className="hidden px-2 lg:block">
          <div className="flex items-center gap-2.5 text-[#164773]">
            <span className="grid size-10 place-items-center rounded-xl bg-primary text-white shadow-[0_8px_20px_rgba(28,101,216,0.25)]">
              <BrainCircuit className="size-[22px]" />
            </span>
            <span className="text-[15px] font-bold tracking-[-0.01em]">InterviewerAgent</span>
          </div>

          <p className="eyebrow mt-10 text-[#537ea9]">PRACTICE WITH EVIDENCE</p>
          <h1 className="mt-3 text-[42px] leading-[1.32] font-semibold tracking-[-0.035em] text-[#152e46]">
            每一道问题，
            <br />
            都有据可依。
          </h1>
          <p className="mt-5 max-w-[410px] text-[13px] leading-7 text-[#5d7893]">
            面向计算机类在校生的简历核验与模拟面试训练。把真实项目、可查证据和每一次成长连成一条清晰的路径。
          </p>

          <div className="mt-9 grid max-w-[430px] grid-cols-2 gap-3">
            {PILLARS.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.title}
                  className="flex items-center gap-2.5 rounded-xl border border-[#d5e3f2] bg-white/70 px-3.5 py-3"
                >
                  <Icon className="size-4 shrink-0 text-primary" />
                  <span className="min-w-0">
                    <span className="block text-xs font-semibold text-[#20466b]">{item.title}</span>
                    <span className="mt-0.5 block text-[10.5px] text-[#738ba3]">{item.desc}</span>
                  </span>
                </div>
              );
            })}
          </div>
        </section>

        <section className="mx-auto w-full max-w-[432px]">
          <div className="mb-7 flex items-center gap-2.5 lg:hidden">
            <span className="grid size-9 place-items-center rounded-[10px] bg-primary text-white">
              <BrainCircuit className="size-5" />
            </span>
            <span>
              <span className="block text-sm font-bold tracking-[-0.01em] text-[#183b60]">InterviewerAgent</span>
              <span className="block text-[9px] font-semibold tracking-[0.15em] text-[#6e8ba9]">
                INTERVIEW STUDIO
              </span>
            </span>
          </div>
          {children}
          <p className="mt-5 text-center text-[11px] text-muted-foreground">AI 生成内容仅供训练参考</p>
        </section>
      </div>
    </main>
  );
}
