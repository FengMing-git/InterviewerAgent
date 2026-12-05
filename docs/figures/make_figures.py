# -*- coding: utf-8 -*-
"""生成《概要设计说明书》插图（风格与初稿一致：浅色方框 + 灰色细边框）。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PURPLE = "#F3EEF9"
BLUE = "#DEEBF7"
GRAY = "#F5F5F5"
GREEN = "#E8F4E8"
EDGE = "#888888"
OUT = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, text, fc=PURPLE, fs=10, bold=False, ec=EDGE, lw=0.9):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.04",
                       fc=fc, ec=ec, lw=lw)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", linespacing=1.5)
    return (x, y, w, h)


def arrow(ax, p1, p2, label="", fs=8.5, color="#555555", style="-|>", lw=1.0,
          rad=0.0, ls="-", lx=0, ly=0):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=11,
                        color=color, lw=lw, linestyle=ls,
                        connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    if label:
        mx, my = (p1[0] + p2[0]) / 2 + lx, (p1[1] + p2[1]) / 2 + ly
        ax.text(mx, my, label, ha="center", va="center", fontsize=fs, color="#333333",
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


def R(b):  # right center
    return (b[0] + b[2], b[1] + b[3] / 2)


def L(b):
    return (b[0], b[1] + b[3] / 2)


def T(b):
    return (b[0] + b[2] / 2, b[1] + b[3])


def B(b):
    return (b[0] + b[2] / 2, b[1])


def new_ax(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight",
                facecolor="white", pad_inches=0.08)
    plt.close(fig)
    print("saved", name)


# ---------------- 图2-1 部署拓扑 ----------------
fig, ax = new_ax(10.5, 5.6)
ax.add_patch(FancyBboxPatch((27, 6), 46, 88, boxstyle="round,pad=0.02,rounding_size=0.04",
                            fc="#FBFBFB", ec="#AAAAAA", lw=0.9))
ax.text(50, 90, "阿里云 ECS（Linux，2 vCPU / 2 GiB / 3 Mbps / 40 GB）",
        ha="center", fontsize=10.5, fontweight="bold")
b_br = box(ax, 1, 66, 22, 12, "浏览器\nChrome/Edge/Firefox/Safari", fs=8.5)
b_ad = box(ax, 2, 20, 20, 10, "管理员\n（SSH 运维）", fs=9)
b_uv = box(ax, 31, 60, 38, 16, "Uvicorn 单进程（FastAPI）\nREST + SSE + 静态资源托管\nBackgroundTasks 后台任务", fc=BLUE, fs=9.5)
b_up = box(ax, 31, 36, 17, 12, "uploads/\n简历原件（30 天）", fc=GRAY, fs=8.5)
b_my = box(ax, 52, 36, 17, 12, "MySQL 8\n3 张表（回环访问）", fc=GRAY, fs=8.5)
b_llm = box(ax, 79, 76, 19, 11, "阿里云百炼\n大模型服务", fs=9)
b_tv = box(ax, 79, 58, 19, 11, "Tavily\n检索服务", fs=9)
b_gh = box(ax, 79, 40, 19, 11, "GitHub\nREST API", fs=9)
b_ocr = box(ax, 79, 22, 19, 11, "AI Studio\nPaddleOCR-VL（OCR）", fs=8.5)
arrow(ax, R(b_br), L(b_uv), "HTTPS 443", ly=3)
arrow(ax, R(b_ad), (27, 25), "SSH 22（白名单）", ly=-3, rad=-0.15)
arrow(ax, R(b_uv), L(b_llm), "HTTPS 出站", ly=3, rad=0.08)
arrow(ax, R(b_uv), L(b_tv), rad=0.03)
arrow(ax, R(b_uv), L(b_gh), rad=-0.05)
arrow(ax, R(b_uv), L(b_ocr), rad=-0.12)
arrow(ax, B(b_uv), T(b_up), "文件", lx=-4, rad=0.12)
arrow(ax, B(b_uv), T(b_my), "SQL", lx=4, rad=-0.12)
ax.text(50, 12, "入站仅开放 443（Web）与 22（运维白名单）；数据库与内部端口只监听回环地址",
        ha="center", fontsize=8.5, color="#555555")
save(fig, "fig2-1-部署拓扑.png")

# ---------------- 图2-2 系统主流程 ----------------
fig, ax = new_ax(7.6, 11.6)
cx = 50
b1 = box(ax, 22, 93, 56, 5.5, "① 上传简历 + 提交 1～3 个仓库地址（POST /interviews）", fc=BLUE, fs=9)
b2 = box(ax, 22, 85.5, 56, 5.5, "校验格式与大小 → 原件落盘 → 创建面试（preparing）", fs=9)
# parallel group 1
ax.add_patch(FancyBboxPatch((8, 68), 84, 14.5, boxstyle="round,pad=0.02,rounding_size=0.04",
                            fc="#FBFBFB", ec="#AAAAAA", lw=0.9, ls="--"))
ax.text(50, 80.6, "后台并行（BackgroundTasks）", ha="center", fontsize=8.5, color="#666666")
b3 = box(ax, 10, 69.5, 39, 9.5, "简历解析\n抽取文本（扫描件→云端 OCR）\n→ LLM 结构化输出 D1 画像", fs=8.5)
b4 = box(ax, 51, 69.5, 39, 9.5, "项目分析（每仓库流水线）\n元数据/README/目录树/关键文件\n→ LLM 生成 D2 项目报告", fs=8.5)
b5 = box(ax, 22, 60.5, 56, 5.5, "两项任务结束 → awaiting_confirm", fs=9)
b6 = box(ax, 22, 53, 56, 5.5, "② 确认画像与面试配置（PUT /profile）→ initializing", fc=BLUE, fs=9)
ax.add_patch(FancyBboxPatch((8, 35), 84, 14.5, boxstyle="round,pad=0.02,rounding_size=0.04",
                            fc="#FBFBFB", ec="#AAAAAA", lw=0.9, ls="--"))
ax.text(50, 47.6, "后台并行（核验不阻塞面试开始）", ha="center", fontsize=8.5, color="#666666")
b7 = box(ax, 10, 36.5, 39, 9.5, "面试官初始化\nD4 人设 + 第 1/2/3/5 阶段方向\n→ init done → ready", fs=8.5)
b8 = box(ax, 51, 36.5, 39, 9.5, "联网核验（ReAct Agent）\n生成 D3 核验条目 → 追加\n第 4 阶段方向（C-xxx 证据）", fs=8.5)
b9 = box(ax, 22, 27.5, 56, 5.5, "③ 开始面试（start：免费额度 / 排队检查）→ running", fc=BLUE, fs=9)
b10 = box(ax, 22, 19.5, 56, 6, "五阶段面试循环（15～30 轮）\n提交回答 → 决策/核实 → 出题 → 幻觉校验 → SSE 推送", fs=8.5)
b11 = box(ax, 22, 12, 56, 5.5, "第 5 阶段完成（或 30 轮强制收尾）→ finished", fs=9)
b12 = box(ax, 22, 4.5, 56, 5.5, "后台生成评估报告 → 查看 / 导出 / 回放", fs=9)
arrow(ax, B(b1), T(b2))
arrow(ax, B(b2), (30, 79), rad=0.08)
arrow(ax, B(b2), (70, 79), rad=-0.08)
arrow(ax, B(b3), (30, 66), rad=0.08)
arrow(ax, B(b4), (70, 66), rad=-0.08)
arrow(ax, B(b5), T(b6))
arrow(ax, B(b6), (30, 46), rad=0.08)
arrow(ax, B(b6), (70, 46), rad=-0.08)
arrow(ax, B(b7), (30, 33), rad=0.08)
arrow(ax, B(b8), (70, 33), "核验异步继续", fs=7.5, lx=11, rad=-0.08)
arrow(ax, B(b9), T(b10))
arrow(ax, B(b10), T(b11))
arrow(ax, B(b11), T(b12))
save(fig, "fig2-2-主流程图.png")

# ---------------- 图2-3 数据流图 ----------------
def poly(ax, pts, label="", fs=8, lpos=None, color="#555555", lw=1.0):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, solid_capstyle="round")
    a = FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=11,
                        color=color, lw=lw)
    ax.add_patch(a)
    if label:
        lx, ly = lpos if lpos else ((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2)
        ax.text(lx, ly, label, ha="center", va="center", fontsize=fs, color="#333333",
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


fig, ax = new_ax(10.5, 7.4)
u = box(ax, 2, 60, 12, 14, "用户\n（浏览器）", fc=BLUE, fs=9.5)
ext = box(ax, 88, 60, 11, 14, "外部服务\n百炼/Tavily\nGitHub/OCR", fc=BLUE, fs=7.8)
p1 = box(ax, 24, 88, 22, 8, "P1 简历解析", fs=9.5)
d1 = box(ax, 26, 79, 18, 5, "D1 简历结构化画像", fc=GRAY, fs=8)
p4 = box(ax, 24, 64, 22, 9, "P4 面试官初始化", fs=9)
d45 = box(ax, 26, 55, 18, 5, "D4 人设 / D5 方向", fc=GRAY, fs=8)
p5 = box(ax, 24, 40, 22, 10, "P5 面试对话\n（核实/幻觉修正）", fs=8.5)
msg = box(ax, 26, 31, 18, 5, "消息（messages）", fc=GRAY, fs=8)
p6 = box(ax, 24, 16, 22, 9, "P6 评估报告", fs=9.5)
rep = box(ax, 26, 7, 18, 5, "评估报告（JSON）", fc=GRAY, fs=8)
p2 = box(ax, 58, 88, 22, 8, "P2 项目分析", fs=9.5)
d2 = box(ax, 60, 79, 18, 5, "D2 项目分析报告", fc=GRAY, fs=8)
p3 = box(ax, 58, 64, 22, 9, "P3 联网核验", fs=9.5)
d3 = box(ax, 60, 55, 18, 5, "D3 核验条目", fc=GRAY, fs=8)
arrow(ax, (8, 74), L(p1), "简历文件", fs=8, lx=-2, ly=3, rad=-0.12)
poly(ax, [(11, 74), (11, 86), (62, 86), (62, 88)], "仓库地址", fs=8, lpos=(32, 87.4))
arrow(ax, B(p1), T(d1))
arrow(ax, B(d1), T(p4))
arrow(ax, B(p2), T(d2))
arrow(ax, B(d2), T(p3))
arrow(ax, B(p3), T(d3))
poly(ax, [(60, 57.5), (50, 57.5), (50, 68.5), (46, 68.5)], "D3（证据与第二批方向）", fs=7.5, lpos=(50, 63))
arrow(ax, B(p4), T(d45))
arrow(ax, B(d45), T(p5))
arrow(ax, (24, 47), (14, 66), "SSE 提问/状态", fs=8, lx=-4, ly=2, rad=0.12)
arrow(ax, (11, 60), (24, 42.5), "回答", fs=8, lx=2, ly=-2, rad=0.12)
arrow(ax, B(p5), T(msg))
arrow(ax, B(msg), T(p6))
arrow(ax, B(p6), T(rep))
poly(ax, [(26, 9.5), (3.5, 9.5), (3.5, 64), (2, 64)], "报告页面/导出", fs=8, lpos=(14, 11))
poly(ax, [(46, 92), (46, 99), (95, 99), (95, 74)], "LLM/OCR", fs=8, lpos=(70, 99))
arrow(ax, R(p2), (90, 74), "GitHub", fs=7.5, lx=2, ly=2, rad=-0.1)
arrow(ax, R(p3), L(ext), "检索", fs=7.5, ly=2)
poly(ax, [(46, 45), (93, 45), (93, 60)], "核实/LLM", fs=8, lpos=(70, 46.4))
poly(ax, [(46, 20), (96.5, 20), (96.5, 60)], "LLM", fs=8, lpos=(70, 21.4))
save(fig, "fig2-3-数据流图.png")

# ---------------- 图2-4 分层架构 ----------------
fig, ax = new_ax(9.5, 6.6)
layers = [
    (78, "浏览器层（M1）", "Next.js 静态页面：登录/注册 · 首页 · 新建 · 准备 · 面试 · 报告 · 回放 · 设置", PURPLE),
    (60, "API 层（api/，M2）", "auth · users · interviews · stream(SSE) · reports · health ｜ JWT 鉴权 · 参数校验 · 统一错误码", BLUE),
    (38, "业务服务层（services/，SRS 8 个功能模块）", "简历解析 · 项目分析 · 联网核验 · 面试官初始化 · 面试流程控制 · 幻觉修正 · 评估报告\n配套：quota（额度/排队）· cleanup（30 天清理）· paddleocr（云端 OCR）", PURPLE),
    (20, "Agent 层（agent/，M13/M14）", "llm.get_llm（用户配置优先）· prompts（人设/阶段/防幻觉/公平性）· tools（github / search / web）", BLUE),
    (2, "数据与外部服务（M12）", "MySQL 8（users / interviews / messages）· uploads/ 简历原件 ｜ 阿里云百炼 · Tavily · GitHub · AI Studio OCR", GRAY),
]
prev = None
for y, title, body, fc in layers:
    h = 14 if y != 38 else 16
    b = box(ax, 6, y, 88, h, "", fc=fc)
    ax.text(50, y + h - 3.2, title, ha="center", fontsize=10, fontweight="bold")
    ax.text(50, y + (h - 5) / 2, body, ha="center", va="center", fontsize=8.6, linespacing=1.6)
    if prev is not None:
        arrow(ax, (50, prev), (50, y + h), lw=1.1)
    prev = y
ax.text(97, 50, "单向依赖\n自上而下", ha="center", fontsize=8.5, color="#666666", rotation=90)
save(fig, "fig2-4-分层架构.png")

# ---------------- 图2-5 模块调用关系 ----------------
fig, ax = new_ax(10.5, 5.8)
api = box(ax, 36, 86, 28, 10, "API 接入（api/）", fc=BLUE, fs=10, bold=True)
qt = box(ax, 2, 86, 16, 10, "额度/排队\nquota", fs=8.5)
cl = box(ax, 82, 86, 16, 10, "清理\ncleanup", fs=8.5)
arrow(ax, L(api), R(qt))
arrow(ax, R(api), L(cl))
names = [
    ("用户管理", "auth/users"),
    ("简历解析", "resume_parser"),
    ("项目分析", "project_analysis"),
    ("联网核验", "research"),
    ("面试官初始化", "interviewer_init"),
    ("面试流程控制", "interview_engine"),
    ("幻觉修正", "hallucination"),
    ("评估报告", "report"),
]
svc = []
for k, (n, code) in enumerate(names):
    x = 2 + k * 12.25
    b = box(ax, x, 58, 11, 14, n + "\n" + code, fs=7.2)
    svc.append(b)
# bus: API -> services
ax.plot([50, 50], [86, 78], color="#555555", lw=1.0)
ax.plot([7.5, 92.75], [78, 78], color="#555555", lw=1.0)
for b in svc:
    arrow(ax, (T(b)[0], 78), T(b))
# inter-service calls
poly(ax, [(67, 58), (67, 53.5), (43.5, 53.5), (43.5, 58)], "回答核实（answer_verify）", fs=7.5, lpos=(55, 52.2))
poly(ax, [(46, 72), (46, 74.8), (55, 74.8), (55, 72)], "追加第 4 阶段方向", fs=7, lpos=(50.5, 76))
poly(ax, [(70, 58), (70, 50), (78, 50), (78, 58)], "校验/修正", fs=7.5, lpos=(74, 48.6))
# bus: services -> support
llm = box(ax, 8, 24, 24, 12, "大模型适配 M13\nagent/llm.get_llm", fc=BLUE, fs=8.5)
tools = box(ax, 40, 24, 24, 12, "外部检索工具 M14\nagent/tools/", fc=BLUE, fs=8.5)
db = box(ax, 72, 24, 24, 12, "数据持久化 M12\nmodels/orm · core/db", fc=GRAY, fs=8.5)
ax.plot([7.5, 92.75], [46, 46], color="#555555", lw=1.0)
for b in svc:
    ax.plot([T(b)[0], T(b)[0]], [58, 46], color="#555555", lw=0.8)
for b in (llm, tools, db):
    arrow(ax, (T(b)[0], 46), T(b))
ax.text(50, 36.5, "按需调用", ha="center", fontsize=7.5, color="#333333",
        bbox=dict(fc="white", ec="none", pad=0.6))
ax.text(50, 12, "各业务服务按需调用 M13（LLM）、M14（检索工具）与 M12（持久化），具体调用关系见表 2-12；\n幻觉修正可经 M14 补充证据，面试流程控制调用 M5 的回答核实与状态机。", ha="center", fontsize=8, color="#555555", linespacing=1.6)
save(fig, "fig2-5-模块调用.png")

# ---------------- 图4-1 会话状态迁移 ----------------
fig, ax = new_ax(10.5, 4.6)
s1 = box(ax, 1, 62, 15, 12, "preparing\n解析∥分析", fs=8.5)
s2 = box(ax, 20, 62, 17, 12, "awaiting_confirm\n等待确认画像", fs=8)
s3 = box(ax, 41, 62, 16, 12, "initializing\n初始化∥核验", fs=8)
s4 = box(ax, 61, 62, 12, 12, "ready\n可开始", fs=8.5)
s5 = box(ax, 77, 62, 12, 12, "queued\n排队中", fc="#FFF3E0", fs=8.5)
s6 = box(ax, 61, 26, 12, 12, "running\n面试进行中", fc=GREEN, fs=8.3)
s7 = box(ax, 77, 26, 12, 12, "finished\n已完成", fc=GREEN, fs=8.5)
s8 = box(ax, 20, 26, 17, 12, "aborted\n已放弃", fc="#FDECEC", fs=8.5)
arrow(ax, R(s1), L(s2), "两任务结束", fs=7.5, ly=4)
arrow(ax, R(s2), L(s3), "PUT /profile", fs=7.5, ly=4)
arrow(ax, R(s3), L(s4), "init done", fs=7.5, ly=4)
arrow(ax, R(s4), L(s5), "start：活动会话已满 10", fs=7, ly=6)
arrow(ax, B(s4), T(s6), "start：额度/排队通过", fs=7.5, lx=-11)
arrow(ax, (80, 62), (70, 38), "轮询后重新 start", fs=7, lx=-9, ly=2, rad=0.15)
arrow(ax, R(s6), L(s7), "", fs=7)
ax.text(75, 24, "收尾完成\n生成报告", ha="center", fontsize=6.8, color="#333333")
arrow(ax, B(s2), T(s8), "用户放弃", fs=7.5, lx=6)
arrow(ax, L(s6), R(s8), "提前终止（不生成报告）", fs=7.5, ly=3)
ax.text(50, 8, "阶段（stage 1～5）在 running 内顺序推进：当前阶段方向全部 done 或用户跳过 → 下一阶段；30 轮强制进入第 5 阶段",
        ha="center", fontsize=8, color="#555555")
save(fig, "fig4-1-状态迁移.png")

# ---------------- 图5-1 E-R 图 ----------------
fig, ax = new_ax(9.5, 3.6)
u = box(ax, 3, 45, 22, 26, "users（用户）\n账号 · 自定义模型配置\n每日免费额度", fc=BLUE, fs=9)
i = box(ax, 39, 40, 26, 36, "interviews（面试）\n状态/阶段 · 5 个任务状态\nD1～D5 · config · report（JSON）\n总分 · Token 用量", fc=PURPLE, fs=8.6)
m = box(ax, 79, 45, 19, 26, "messages（消息）\nseq · 角色 · 内容\n证据/核实/修正", fc=BLUE, fs=8.6)
f = box(ax, 39, 4, 26, 16, "简历原件（文件）\nuploads/{uuid}{ext}\n保留 30 天", fc=GRAY, fs=8.6)
arrow(ax, R(u), L(i), "1 : N", fs=9, ly=4, style="-")
arrow(ax, R(i), L(m), "1 : N", fs=9, ly=4, style="-")
arrow(ax, B(i), T(f), "1 : 0..1（resume_path）", fs=8, lx=13, style="-")
ax.text(50, 92, "删除面试时级联删除消息与简历原件；D1～D5 与报告以 JSON 列随面试记录保存",
        ha="center", fontsize=8.5, color="#555555")
save(fig, "fig5-1-ER图.png")

print("all done")