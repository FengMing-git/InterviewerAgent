# InterviewerAgent

> 基于 LangChain 的 AI 面试官 Agent：上传简历，接受一场**有据可依**的模拟技术面试。
>
> 软件工程课程实践大作业 · 三人小组

当前进度：P5 完整版本（可进入闭测）。在 P4 报告/回放基础上，P5 已实现：`/settings` 自定义模型配置（AES-256-GCM 加密、HTTPS 校验、不回显 Key）、每日 4 场免费额度（自定义模型不占额度，超限 42902）、全系统 10 个活动会话上限与排队（前端自动轮询恢复）、简历原件 30 天自动清理（保留对话/画像/报告）、应用层滑动窗口限流（42901 与 42902 区分）、停止生成控制（`POST /interviews/{id}/stop`，旧任务结果作废、可立即重试）。隐私告知已补齐 30 天清理与扫描件云端 OCR 披露，AI 生成标识覆盖面试/报告/回放/Markdown。实施与默认产品口径见 `Plan.md` 与 `docs/spec/decisions.md`（DEC-015～017）。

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
uv run pytest -q -k "not ping"   # 跳过在线 LLM ping，离线回归（当前 216 passed, 1 deselected）
uv run pytest backend/tests/live_report.py -s  # 另行验证报告质量（合成数据，真实调用 LLM）
uv run pytest backend/tests/live_p5.py -s      # P5 真实 LLM：自定义配置生效/停止生成/报告
uv run --with playwright python backend/tests/e2e_p5_browser.py  # P5 Chrome 真实浏览器验收
uv run python backend/scripts/p5_experiments.py  # P5 并发/限流/清理/停止实验（隔离库，结束删除）
uv run python backend/scripts/spec_gen.py && uv run python backend/scripts/spec_check.py
```

数据库测试需要 MySQL 可连；连不上时相关用例自动 skip（不 fail）。P5 新增 `interviews.generation_id` 列，应用启动时自动幂等补列（数据库账号需 `ALTER` 权限或管理员按部署文档预先升级）。

## 接口说明

接口前缀 `/api/v1`，除认证接口（`POST /auth/register`、`POST /auth/login`、`GET /auth/registration-status`）与 `GET /health` 外均需 `Authorization: Bearer <JWT>`。

## 许可

见 [LICENSE](LICENSE)。

