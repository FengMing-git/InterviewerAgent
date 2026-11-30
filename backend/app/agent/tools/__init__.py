"""外部服务适配层（Plan §3：agent/tools/；模块 M14）。

本目录只放**普通的外部服务客户端**，不直接用 LangChain ``@tool`` 注册：
  * ``github.py``  —— GitHubClient / parse_repo_url（GitHub REST）
  * ``search.py``  —— TavilySearchClient（Tavily 联网搜索）
  * ``web.py``     —— web_fetch / ensure_public_url（网页抓取 + SSRF 防护）

统一纪律：httpx 同步调用、超时/代理配置、错误映射为 ``AppError``、
可注入 ``httpx.MockTransport`` 做无网络测试（tests/test_tools.py）。

LangChain ``@tool`` 的组装位置：``app/services/research.py``。
那里在构建 ReAct Agent 时以闭包形式包装本目录的客户端，绑定单次核验的
上下文（隐私检索词过滤、证据来源白名单、保存核验结论），并提供给 LLM
看的工具描述。非 Agent 流程（如 ``services/project_analysis.py``）则直接
调用这里的客户端。
"""
