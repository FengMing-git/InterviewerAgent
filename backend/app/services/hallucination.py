"""轻量校验：问题只引用本轮证据，仓库标识须能在所引证据中找到。

标识只覆盖仓库细节：文件路径、类名 / 函数名、带点的包名或文件名、snake_case
命名。TypeScript、MySQL 等通用技术词属于公共知识，不算仓库标识，原理追问
可以只凭通用知识提问（见 _TECH_TERMS）。
"""

import re

from app.config import QUESTION_MAX_CHARS

# `__init__.py`、`snake_case` 里的下划线会被「成对定界符」规则误伤成 Markdown；
# 前端又按纯文本渲染，漏判 `__强调__` 的代价很小，所以 `_` 不算定界符。
_MARKDOWN = re.compile(
    r"[\x60*~]{2}|\x60|!?\[[^\]]+\](?:\(|\[|:)|<[^>]+>|"
    r"(?m:^[ \t]*(?:#{1,6}\s|[>*+-]\s|\d+[.)]\s|---+\s*$|\|))"
)
_UNFAIR = re.compile(
    r"性别|男女|男性|女性|男生|女生|女士|先生|地域|籍贯|户籍|老家|哪里人|哪儿人|哪里来的|"
    r"来自哪(?:里|儿|个省|座城市)|婚姻|婚育|结婚|生育|怀孕|备孕|孩子|单身|已婚|未婚|"
    r"\b(?:gender|marital status|pregnan\w*|hometown)\b", re.IGNORECASE,
)
_IDENTIFIER = re.compile(
    r"(?:\.{1,2}/)?[A-Za-z0-9_.-]+(?:[/\\][A-Za-z0-9_.-]+)+|"
    r"[A-Za-z_][\w-]*(?:\.[A-Za-z_][\w-]*)+|"
    r"\b[A-Za-z_]\w*(?=\s*\()|"
    r"[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+|"
    r"[a-z]+[A-Z][A-Za-z0-9]*|[a-z][a-z0-9]*_[a-z0-9_]+", re.ASCII,
)

# 常见通用技术词（语言 / 框架 / 库 / 中间件 / 协议 / 平台 / 内置函数）。
# CamelCase 的产品名（TypeScript、MySQL）和 Node.js 这类带点写法会被
# _IDENTIFIER 提取，但它们不是仓库细节，不要求出现在证据里。
# 比较前统一小写并去掉点（Node.js / Next.js / e.g. 等写法归一）。
_TECH_TERMS = frozenset(
    name.lower().replace(".", "")
    for name in """
    Android Angular Express FastAPI Flask Django Spring SpringBoot Svelte Nuxt Koa Gin
    Rails Laravel Actix Axum Webpack Rollup Babel Jest Chai Cypress
    PyTorch TensorFlow NumPy SciPy Matplotlib HuggingFace LangChain Pydantic SQLAlchemy
    Celery Gunicorn Uvicorn MyPy PyTest MyBatis Netty Dubbo JUnit Mockito Logback Log4j
    MySQL PostgreSQL MongoDB SQLite ClickHouse Kafka RabbitMQ RocketMQ ActiveMQ ZooKeeper
    WebSocket WebRTC GraphQL gRPC NodeJS Node.js NextJS Next.js Deno VSCode
    GitHub GitLab Gitee StackOverflow ChatGPT OpenAI DeepSeek
    TypeScript JavaScript CoffeeScript macOS iOS iPhone x86_64 e.g i.e
    print len range list dict set str int float bool sum map filter sorted zip enumerate
    open input main printf malloc free fork join sleep log
    """.split()
)


def check(text: str, ids: list[str], evidence: dict[str, str], *, require_evidence: bool = True) -> list[str]:
    errors = []
    if not text.strip() or len(text) > QUESTION_MAX_CHARS:
        errors.append(f"问题须为 1～{QUESTION_MAX_CHARS} 字")
    if _MARKDOWN.search(text):
        errors.append("不能包含 Markdown")
    if _UNFAIR.search(text):
        errors.append("不能涉及性别、地域或婚育")
    if (require_evidence and not ids) or any(i not in evidence for i in ids):
        errors.append("只能引用本轮提供的证据，且至少引用一条")
    for name in set(_IDENTIFIER.findall(text)):
        # 证据侧边界只排斥字母 / 数字 / 下划线：句号、斜杠等标点不算标识的
        # 一部分，这样 main.py 能在 src/app/main.py 里、AppClient 能在
        # Uses AppClient. 里找到。
        if name.lower().replace(".", "") not in _TECH_TERMS and not any(
            re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", evidence[i])
            for i in ids if i in evidence
        ):
            errors.append(f"所引证据未出现标识：{name}")
    return sorted(errors)


def fallback(stage: int, topic: str, evidence: dict[str, str]) -> tuple[str, list[str]]:
    generic = {
        1: "请做一个简短的自我介绍，谈谈你的技术背景和项目经历。",
        2: "请介绍项目中你负责的一项功能，以及你如何实现和验证它。",
        3: "请选一种项目中使用的技术，说明其工作原理和选型取舍。",
        4: "这项陈述仍需要澄清。请说明当时的情况，或提供公开依据。",
        5: "本场面试进入收尾。你有什么想向面试官了解的吗？如果没有，可以直接说明。",
    }[stage]
    ids = list(evidence)[:1]
    if ids and stage in (2, 3, 4):
        # 第 4 阶段的 topic 是被质疑的陈述原文，模板要说清「澄清什么」。
        ask = "请补充说明当时的情况，或提供公开依据" if stage == 4 else "请说明你的思路，并给出具体依据"
        text = f"关于「{topic[:180]}」，{ask}。"
        if not check(text, ids, evidence):
            return text, ids
    return generic, ids
