# 简历仓库来源原型实验（REQ-044 / DEC-018）

> 复现脚本：`uv run python backend/scripts/repo_source_experiments.py`（离线抽取/正则语料）；
> 加 `--live-match` 跑真实 GitHub API 主页匹配，加 `--live-timing` 跑真实 LLM/GitHub 耗时。
> 真实语料来自 `backend/uploads/`；并发写入实验使用本机 MySQL 测试库 `intervieweragent_test`。

## 0. 语料与基线说明

- `backend/uploads/` 当前只有 1 份 PDF（`361d8d1834fb4ced83cd6e73101dc34f.pdf`，与 `前端开发-谭轶.pdf` 字节相同）和 2 份相同的 TXT（`5088eff...txt`、`94ff818...txt`），**真实独立简历样本仅 2 份**，因此额外构造了 5 份格式样例（PDF 可见文本/链接注解、DOCX 可见文本/超链接/表格超链接）和 13 条地址规则语料做补充；不把合成结果冒充真实样本准确率。
- 真实简历内容：
  - PDF（前端简历）：含 `Git 仓库：https://github.com/LiXin1229`（单段路径 = 个人主页）、`博客：https://blog.csdn.net/...`、`线上预览：http://...`；无仓库地址。
  - TXT（样例简历）：含 `仓库地址 https://github.com/octocat/Hello-World`；无个人主页。

## 1. 文本抽取保真（`extract_text`）

| 样例 | 旧抽取 | 新抽取 | 说明 |
| --- | :-: | :-: | --- |
| real_pdf（真实） | ✅ | ✅ | PDF 文字层本身可见 URL；`LiXin1229` 主页可检出 |
| real_txt（真实） | ✅ | ✅ | 纯文本直接读取 |
| pdf_visible（合成） | ✅ | ✅ | 可见 URL 文本 |
| pdf_annotation（合成） | ❌ | ✅ | 可见文字为「GitHub link」，真实地址只在 PDF 链接注解 `page.get_links().uri` |
| docx_visible（合成） | ✅ | ✅ | 可见 URL 文本 |
| docx_hyperlink（合成） | ❌ | ✅ | 显示文字「GitHub 链接」，目标只在 DOCX hyperlink 关系的 `target_ref` |
| docx_table_hyperlink（合成） | ❌ | ✅ | 表格单元格内 hyperlink，显示文字「仓库」 |

- 格式样例召回：旧 **4/7（57.1%）**，新 **7/7（100%）**；其中链接类（PDF 注解 / DOCX hyperlink）旧 **0/3**，新 **3/3**。
- 真实语料：2 份独立简历全部真实 GitHub 地址均保住（**2/2，100%**），真实语料误报 **0**；旧抽取也能找回这两份是因为 URL 恰好在可见文本里，不能覆盖“显示文字不是 URL”的常见简历。
- 落地改动：`_extract_pdf_with_links` 同时收集页面链接注解 URI；`_extract_docx` 读取 document part 的 external hyperlink relationship 目标；正文中已有的 URL 不重复追加；扫描件 OCR 结果同样补回链接目标。

## 2. GitHub 地址正则抽取

| 语料 | 旧朴素正则 | 新规则 |
| --- | :-: | :-: |
| 13 条规则语料（仓库/主页/归一化/去重/负例） | 4/13（30.8%） | **13/13（100%）** |
| 真实上传简历 | 可识别可见 URL，但未区分仓库与主页 | PDF → 0 仓库 + 1 主页；TXT → 1 仓库 + 0 主页 |

- 新规则覆盖：`http/https`、`www.`、无协议 `github.com/...`、`.git` 后缀、`/tree/...` 子路径、Markdown 链接、CJK/英文尾部标点、`git@github.com:`、大小写去重；过滤 GitHub 保留路径（`/features/copilot` 等）、`gist.github.com`、`notgithub.com`。
- 归一化：仓库统一 `https://github.com/<owner>/<repo>`，主页统一 `https://github.com/<user>`。
- 误报控制：真实语料 0 误报；3 条负例全部拒绝。

## 3. 耗时与并发实验（真实 LLM / GitHub）

环境：本机真实 LLM（`purpose="parse"`，温度 0）+ 真实 GitHub API（配置了 token），Windows 本机单进程；单次观测，受模型响应波动影响，不能当作 P90 指标。

| 阶段 | 实测耗时 |
| --- | --- |
| `extract_text` 真实 TXT / PDF | ~0.000 s / 0.014 s |
| LLM 简历画像解析（TXT） | 4.285 s（另一次 3.091 s） |
| 单仓库分析（Hello-World / Spoon-Knife） | 10.351 s / 10.395 s（顺序合计约 20.75 s） |
| `run_analysis` 并发分析 2 仓库 | 一次 16.305 s（慢仓库输出更长）；另一次新流程中并发分支 9.571 s |
| 新流程：`extract_text` → 解析 ∥ 并发分析 | **9.583 s**（parse 3.091 s；analysis 9.571 s） |
| 对照：先解析再并发分析 | 约 **12.662 s**（parse + 并发分析） |
| 对照：旧结构解析 ∥ 顺序分析 | 约 **20.75 s**（parse 与串行 analysis 重叠后取 max） |

- 结论：两仓库分析并行后，分析分支墙钟时间从“单仓库之和”降到“最慢单仓库”（本次约 20.75 s → 9.6～16.3 s，受单次 LLM 输出长度影响）；“解析 ∥ 并发分析”比“先解析再并发分析”再省掉约一次解析时间（本次约 3 s）。
- 并发写入竞态验证（`add_warning` / `merge_token_usage`）：
  - 测试库 32 个线程并发 `add_warning` + 32 个线程并发 `merge_token_usage`，总耗时 0.782 s；
  - 结果 `warnings=32`（32 条唯一消息，无丢失）、`token_usage={input:320, output:160}`（与 32×(10,5) 期望一致，无丢失）；
  - 已沉淀回归测试 `test_concurrent_warnings_and_token_usage_no_loss`。
- 实现约束：仓库分析线程只读数据库快照并做 GitHub/LLM I/O，不写 DB；警告、token、报告由主线程汇总后写入；跨分支（解析 vs 分析）继续走 `SELECT ... FOR UPDATE` 的 `add_warning` / `merge_token_usage`，当前未观察到丢更新。

## 4. 个人主页 → 用户公开仓库 → 项目匹配（真实 GitHub API）

调用 `GET /users/{username}/repos?per_page=100&sort=updated&type=owner` + 启发式匹配（`match_profile_to_repos`，仓库名/简介/语言/主题与项目名/技术栈/描述做 IDF 加权 token 重合，fork 降权，低于阈值 0.10 不归属项目）：

| 账号 | 公开仓库数 | 简历项目 | Top1 候选（metadata 匹配分） | 人工判定 |
| --- | :-: | --- | --- | --- |
| LiXin1229（真实 PDF） | 12 | 灵犀刷题 | `cogni-prep` 0.143（Top2 `easy-job` 0.045） | 正确（README 内容与简历里的 SSE/流式/思维导图/Markdown 编辑器细节对应） |
| LiXin1229 | 12 | deep-blup3.0 后台管理系统 | 最高分 0.0（无 ≥0.10 候选） | 正确未绑定（公司实习项目不在公开仓库） |
| octocat（TXT 样例） | 8 | Hello-World 示例系统 | `Hello-World` 0.400（Top2 0.045） | 正确 |
| octocat | 8 | 校园二手交易平台 | 0.0（无候选） | 正确未绑定 |

匹配不确定性观测：
- **只取 Top1 无阈值自动绑定**（4 个标注项目，2 个真实对应 + 2 个无对应仓库）：正确 2/4 = 50%，误绑 2/4 = 50%（对 2 个负例项目 100% 误绑，会把不相关仓库当项目仓库）。
- **阈值 0.10 自动绑定**（同一批样本）：2 个正例均 ≥0.10 被绑定，2 个负例均跳过 → 样本内误绑 0/2、正例召回 2/2；但这是 4 个样本上观察到的阈值，样本极小，阈值稳定性和跨账号泛化无法保证。
- **引入 README 文本后的敏感性观测**（原型额外调用 README）：LiXin1229 的 `deep-blup3.0 后台管理系统` 因共享 `element-plus` 技术栈，`easy-chat` 分数从 ~0.06 升到 0.176，若阈值 0.10 自动绑定会误绑 1/3（33%），说明匹配分对文本来源和阈值很敏感。
- **强制用户确认**：候选列表把真实对应仓库放在 Top1 的比例 2/2（候选召回满足确认需要），自动误绑 0；代价是用户需要一次选择/确认；无对应仓库或低分时可跳过，不阻塞画像确认。

**实验结论（供产品决策）**：主页匹配存在可见的误配风险（无阈值自动绑定样本内误绑 50%，加 README 后阈值敏感）。实验建议必须用户确认；但负责人最终产品选择为自动绑定，因此实现采用保守 safeguards：仅绑定达到阈值 0.10 的匹配、每个项目只取最高分一个、最多绑定 `MAX_REPOS=3` 个；匹配数为 0 或超过 3 个时仍进入 `needs_repos` 弹窗，由用户手工匹配/选择。

## 5. 负责人已确认的产品口径（2026-12-23，DEC-018）

1. **主页匹配出的仓库自动绑定**：匹配 1~3 个（每项目最高分）直接写回画像项目 `repo_url` 并触发并发分析；0 个或 >3 个留在 `needs_repos` 弹窗处理。
2. **`needs_repos` 使用弹窗交互**：准备页自动弹出仓库补充/选择弹窗，可关闭后稍后再说；不填仓库仍可确认画像进入面试。
3. **候选仓库超过 3 个让用户自己匹配项目**：弹窗展示“简历项目 → 匹配仓库”下拉选择，提交 `project_matches` 写回项目 `repo_url` 与候选归属，再重新分析。

其余实验可定的部分（抽取补链接、正则规则、并发分析、`needs_repos` 状态、可无仓库确认画像、候选合并去重）已按上述结论落地。
