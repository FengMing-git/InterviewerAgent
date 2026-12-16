# InterviewerAgent

> 基于 LangChain 的 AI 面试官 Agent：上传简历，接受一场**有据可依**的模拟技术面试。
>
> 软件工程课程实践大作业 · 三人小组

当前进度：P4 报告。面试自然收尾或提前结束后，自动进入 `/report?id=…` 查看五维评分、引文和改进计划，可下载 Markdown 或打印为 PDF。首页可重开报告或进入 `/replay?id=…` 回放对话与证据。报告生成失败可重试；材料不足时保留记录，不计算总分。实施计划见 `Plan.md`。

## 本地启动

1. 安装MySQL并在MySQL中创建intervieweragent数据库
2. 从 `backend/.env.example` 复制为 `backend/.env` 并填写配置。本地需要自助注册时设 `REGISTRATION_ENABLED=true`，然后重启后端；默认关闭。

3. 新建`frontend/.env.development`配置Next.js 项目的环境变量，把API 的基础地址设为本地后端服务的路径

```txt
# ── 必填 ───────────────────────────────────────────────────────────────────
# 接口地址：默认指向本地 FastAPI
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000/api/v1
```

4. 运行前端进行开发

```bash
cd frontend
npm install
npm run dev
```

5. 运行后端

```bash
cd backend
uv run python -m app.main
```

6. 前端发布构建（静态导出 out/ 自动拷到 backend/static/，由后端同域托管）

```bash
cd frontend && npm run build
```

7. 开发期浏览器访问 http://localhost:3000；发布期直接访问 http://127.0.0.1:8000

## 网站闭测部署（Linux 云服务器）

参见 [部署文档](docs/部署文档.md)：从 MySQL 建库、前端构建、systemd 常驻到 Caddy HTTPS、闭测账号、上线验收和回滚。前端由 FastAPI 同域托管，闭测时保持 `REGISTRATION_ENABLED=false`，由管理员创建测试账号。

## 测试

```bash
uv run pytest            # 全量（含真实调 LLM 的连通性测试）
uv run pytest -k "not ping"   # 跳过在线 LLM 调用
uv run pytest backend/tests/live_report.py -s  # 另行验证报告质量（合成数据，真实调用 LLM）
```

数据库测试需要 MySQL 可连；连不上时相关用例自动 skip（不 fail）。

## 接口说明

接口前缀 `/api/v1`，除认证接口（`POST /auth/register`、`POST /auth/login`、`GET /auth/registration-status`）与 `GET /health` 外均需 `Authorization: Bearer <JWT>`。

## 许可

见 [LICENSE](LICENSE)。

