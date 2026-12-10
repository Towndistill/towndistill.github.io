#!/usr/bin/env python3
"""Zero-dependency static site generator for TownDistill (towndistill.github.io)."""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "src" / "content"
SITE_URL = "https://towndistill.github.io"

FLAGSHIP_TUTORIALS = [
    {
        "id": "work-3b1898818fb9",
        "slug": "claude-code",
        "file": "claude-code.md",
        "kind": "flagship",
        "badge": "深度十章教程 · 附练习包与 PDF",
        "title": "Claude Code 的工作方法：把需求写成可验收的任务",
        "summary": "10 章完整实战指南：把一句模糊需求拆解为目标、范围、材料与可执行验收，附完整 Node.js 合成练习与 12 页离线 PDF。",
        "source_author": "Anthropic · Claude Code 官方文档 + 本站实测练习",
        "source_kind": "官方文档梳理与原创实测",
        "data_basis": "结合 Claude Code 官方最佳实践编写；练习使用合成数据与本地 Node.js 验证，不连接真实线上库。",
        "takeaway": "把「帮我改好」变成有明确边界和验收命令的任务；看到实际命令输出和边界测试通过，才算交付完成。",
        "downloads": [
            {"label": "练习代码包 ZIP", "href": "downloads/claude-practice.zip"},
            {"label": "12 页离线 PDF", "href": "downloads/claude-guide.pdf"},
        ],
        "sources": [
            {
                "title": "Claude Code Best Practices",
                "url": "https://code.claude.com/docs/en/best-practices",
                "kind": "官方文档",
                "reuse_note": "参照补充代码库隐含条件、给出可执行验收命令的实践建议。",
            },
            {
                "title": "Claude Code Common Workflows · Plan before editing",
                "url": "https://code.claude.com/docs/en/common-workflows",
                "kind": "官方文档",
                "reuse_note": "参照计划模式与改动前审阅工作流。",
            },
        ],
        "related": [
            {"id": "work-884bfe1971c8", "context": "接着看卡帕西教程，学习怎样给 AI 提供材料并核对证据。"},
            {"id": "method-tests-first", "context": "配合 Simon Willison 案例，体会先定测试再交付代码的节奏。"},
        ],
    },
    {
        "id": "work-884bfe1971c8",
        "slug": "karpathy-llms",
        "file": "karpathy-llms.md",
        "kind": "flagship",
        "badge": "深度十章教程 · 附练习包与 PDF",
        "title": "卡帕西怎么使用大模型：把资料、工具与程序连成短循环",
        "summary": "10 章完整实践路线：区分模型已知、材料明写与待核实项，配套合成 CSV 档案、Python 校验脚本与 11 页离线 PDF。",
        "source_author": "Andrej Karpathy · How I use LLMs + 本站实测练习",
        "source_kind": "公开讲座梳理与原创练习",
        "data_basis": "依据原视频公开章节与作者板书整理；练习档案与校验程序均为本站原创合成样例。",
        "takeaway": "把结论拆成「材料事实、基于事实的建议、目前未知项」三层，涉及计数与汇总时交给程序复算。",
        "downloads": [
            {"label": "练习代码包 ZIP", "href": "downloads/karpathy-practice.zip"},
            {"label": "11 页离线 PDF", "href": "downloads/karpathy-guide.pdf"},
        ],
        "sources": [
            {
                "title": "Andrej Karpathy · How I use LLMs",
                "url": "https://www.youtube.com/watch?v=EWvNQjAaOHw",
                "kind": "原始视频",
                "reuse_note": "约 2 小时 11 分钟，按原视频章节核对主题脉络。",
            },
            {
                "title": "作者公开板书笔记",
                "url": "https://drive.google.com/file/d/1DN3LU3MbKI00udxoS-W5ckCHq99V0Uqs/view",
                "kind": "作者板书",
                "reuse_note": "用于交叉核对上下文、搜索、文件与代码工具边界。",
            },
        ],
        "related": [
            {"id": "work-3b1898818fb9", "context": "继续读 Claude Code 教程，把短循环落到具体代码任务。"},
            {"id": "method-research-agents", "context": "看 Anthropic 多智能体研究，判断什么问题适合拆成多路核查。"},
        ],
    },
]


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def render_inline(text: str) -> str:
    """Safely render inline Markdown: code spans, links, bold, italic."""
    placeholders: list[str] = []

    def stash(html_str: str) -> str:
        key = f"\x00PH{len(placeholders)}\x00"
        placeholders.append(html_str)
        return key

    # 1. Inline code
    def repl_code(m: re.Match[str]) -> str:
        return stash(f"<code>{esc(m.group(1))}</code>")

    s = re.sub(r"`([^`\n]+)`", repl_code, text)

    # 2. Links [label](url)
    def repl_link(m: re.Match[str]) -> str:
        label = esc(m.group(1))
        url = m.group(2).strip()
        if not re.match(r"^(https?://|mailto:|#|/)", url):
            return label
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else ""
        return stash(f'<a href="{esc(url)}"{ext}>{label}</a>')

    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl_link, s)

    # 3. Escape remaining raw text
    s = esc(s)

    # 4. Bold and italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)

    # 5. Restore placeholders
    for idx, val in enumerate(placeholders):
        s = s.replace(f"\x00PH{idx}\x00", val)
    return s


def render_markdown(md_text: str, code_prefix: str) -> tuple[str, list[tuple[str, str]]]:
    """Convert clean Markdown to semantic HTML and extract H2 TOC entries."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    toc: list[tuple[str, str]] = []
    i = 0
    n = len(lines)
    code_idx = 0

    def is_table_sep(line: str) -> bool:
        return bool(re.match(r"^\s*\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$", line))

    def split_row(line: str) -> list[str]:
        stripped = line.strip()
        if stripped.startswith("|"):
            stripped = stripped[1:]
        if stripped.endswith("|"):
            stripped = stripped[:-1]
        return [c.strip() for c in stripped.split("|")]

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip() or "text"
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            code_idx += 1
            cid = f"{code_prefix}-code-{code_idx}"
            code_body = esc("\n".join(code_lines))
            out.append(
                f'<div class="code-block">'
                f'<div class="code-block-head"><span>{esc(lang)}</span>'
                f'<button type="button" class="copy-btn" data-copy-target="{cid}">复制代码</button></div>'
                f'<pre><code id="{cid}">{code_body}</code></pre></div>'
            )
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if m_h:
            level = len(m_h.group(1))
            title = m_h.group(2).strip()
            if level == 1:
                level = 2
            if level == 2:
                sec_id = f"sec-{len(toc) + 1}"
                toc.append((sec_id, title))
                out.append(f'<h2 id="{sec_id}">{render_inline(title)}</h2>')
            else:
                out.append(f"<h{level}>{render_inline(title)}</h{level}>")
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^([-*_])\1{2,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Table
        if "|" in stripped and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = split_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_row(lines[i]))
                i += 1
            ths = "".join(f"<th>{render_inline(h)}</th>" for h in headers)
            trs = ""
            for r in rows:
                padded = r + [""] * max(0, len(headers) - len(r))
                tds = "".join(f"<td>{render_inline(c)}</td>" for c in padded[: len(headers)])
                trs += f"<tr>{tds}</tr>"
            out.append(
                f'<div class="table-scroll"><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>'
            )
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            q_html = "<br>".join(render_inline(q) for q in q_lines if q)
            out.append(f"<blockquote><p>{q_html}</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*+]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^[-*+]\s+", lines[i].strip()):
                item_text = re.sub(r"^[-*+]\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append(f'<ol>{"".join(items)}</ol>')
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith(">")
                or re.match(r"^[-*+]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or re.match(r"^([-*_])\1{2,}$", nxt)
                or ("|" in nxt and i + 1 < n and is_table_sep(lines[i + 1]))
            ):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f'<p>{render_inline(" ".join(p_lines))}</p>')

    return "\n".join(out), toc


def page_header(prefix: str, active: str = "") -> str:
    return f"""<a class="skip-link" href="#main">跳到主要内容</a>
<div id="cyber-cursor" class="cyber-cursor" aria-hidden="true"></div>
<div id="cyber-cursor-dot" class="cyber-cursor-dot" aria-hidden="true"></div>
<header class="site-header">
  <div class="container header-inner">
    <a class="brand-link" href="{prefix}index.html">
      <span class="brand-dot" aria-hidden="true"></span>
      <img class="brand-avatar" src="{prefix}assets/avatar-ui.png" alt="小镇蒸馏家头像" width="34" height="34">
      <span class="brand-text">
        <span class="brand-cn">小镇蒸馏家</span>
        <span class="brand-en">TOWNDISTILL</span>
      </span>
    </a>
    <nav class="site-nav" aria-label="主导航">
      <a href="{prefix}index.html#open-source">开源实验室</a>
      <a href="{prefix}index.html#brands" class="hide-xs">三品牌</a>
      <a href="{prefix}index.html#methods"{' aria-current="page"' if active == 'methods' else ''}>方法书架</a>
      <a href="{prefix}index.html#toolkit"{' aria-current="page"' if active == 'toolkit' else ''}>工具箱</a>
      <a class="nav-github" href="https://github.com/Towndistill" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
    </nav>
  </div>
</header>"""


def page_footer(prefix: str, is_home: bool = False) -> str:
    replay_btn = '<button type="button" class="replay-btn" data-replay-opening>重看开场 ↺</button>' if is_home else ""
    return f"""<footer class="site-footer">
  <div class="container">
    <p class="footer-wordmark" aria-hidden="true">TOWNDISTILL</p>
    <div class="footer-inner">
      <div class="footer-brand">
        <img src="{prefix}assets/avatar-ui.png" alt="小镇蒸馏家" width="44" height="44" loading="lazy">
        <div>
          <strong>小镇蒸馏家 · TownDistill</strong>
          <span>Ideas distilled. Tools built.</span>
        </div>
      </div>
      <div class="footer-links">
        {replay_btn}
        <a href="{prefix}index.html#open-source">fbmquant-cli</a>
        <a href="{prefix}index.html#methods">方法书架</a>
        <a href="{prefix}index.html#toolkit">工具与下载</a>
        <a href="https://www.fbmquant.cn" target="_blank" rel="noopener noreferrer">FBMQuant 官网 ↗</a>
        <a href="https://github.com/Towndistill" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
      </div>
      <div class="footer-copy">
        <span>小镇蒸馏家 · FBM楼市量化 · 巨人的答案</span>
        <span>© 2026 TownDistill · 不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代</span>
      </div>
    </div>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>"""


def build() -> None:
    method_guides_raw = json.loads((CONTENT_DIR / "method-guides.json").read_text(encoding="utf-8"))
    templates_raw = json.loads((CONTENT_DIR / "creator-templates.json").read_text(encoding="utf-8"))

    all_guides: list[dict] = []
    for item in FLAGSHIP_TUTORIALS:
        g = dict(item)
        g["md_path"] = CONTENT_DIR / "tutorials" / g["file"]
        g["dl_md"] = f"downloads/guides/{g['file']}"
        all_guides.append(g)

    for item in method_guides_raw:
        slug = item["id"].replace("method-", "")
        g = dict(item)
        g["slug"] = slug
        g["kind"] = "method"
        g["badge"] = item.get("source_kind", "公开方法导读")
        g["downloads"] = []
        g["md_path"] = CONTENT_DIR / "tutorials" / item["file"]
        g["dl_md"] = f"downloads/guides/{item['file']}"
        all_guides.append(g)

    # Lookup map for resolving related IDs cleanly
    id_to_target: dict[str, tuple[str, str]] = {
        "work-325f37162da0": ("index.html#toolkit", "国家统计局蓝金动态图表与口径核对"),
        "work-900c2fde2804": ("templates/rough-cut/", "口播粗剪清单模板"),
    }
    for g in all_guides:
        id_to_target[g["id"]] = (f"guides/{g['slug']}/", g["title"])

    guide_search_texts: dict[str, str] = {}
    sitemap_urls: list[str] = [f"{SITE_URL}/"]

    # 1. Build all 10 standalone guide reader pages
    for g in all_guides:
        md_text = g["md_path"].read_text(encoding="utf-8")
        body_html, toc = render_markdown(md_text, g["slug"])
        guide_search_texts[g["slug"]] = " ".join(
            [
                g["title"],
                g["summary"],
                g.get("source_author", ""),
                g.get("takeaway", ""),
                " ".join(t for _, t in toc),
            ]
        )

        toc_items = "".join(f'<li><a href="#{sid}">{esc(t)}</a></li>' for sid, t in toc)
        dl_buttons = "".join(
            f'<a class="btn btn-gold btn-sm" href="../../{esc(d["href"])}" download>{esc(d["label"])} ↓</a>'
            for d in g.get("downloads", [])
        )
        dl_buttons += f'<a class="btn btn-outline-light btn-sm" href="../../{esc(g["dl_md"])}" download>下载 Markdown ↓</a>'

        sources_html = ""
        if g.get("sources"):
            s_lis = []
            for src in g["sources"]:
                s_lis.append(
                    f'<li><a href="{esc(src["url"])}" target="_blank" rel="noopener noreferrer">{esc(src["title"])} ↗</a>'
                    f' <span class="pill">{esc(src.get("kind", "公开来源"))}</span>'
                    f'<small>{esc(src.get("reuse_note", ""))}</small></li>'
                )
            sources_html = (
                '<section class="sources-box">'
                '<h3>原始出处与核对说明</h3>'
                f'<ul class="source-list">{"".join(s_lis)}</ul>'
                '</section>'
            )

        related_html = ""
        rel_cards = []
        for rel in g.get("related", []):
            target = id_to_target.get(rel["id"])
            if not target:
                continue
            href, rtitle = target
            rel_cards.append(
                f'<a class="related-card" href="../../{esc(href)}">'
                f'<strong>{esc(rtitle)} →</strong>'
                f'<span>{esc(rel.get("context", ""))}</span></a>'
            )
        if rel_cards:
            related_html = (
                '<section class="related-box">'
                '<h3>继续关联阅读</h3>'
                f'<div class="related-grid">{"".join(rel_cards)}</div>'
                '</section>'
            )

        guide_page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{esc(g["title"])} · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="{esc(g["summary"])}">
  <link rel="icon" type="image/png" href="../../assets/favicon.png">
  <link rel="stylesheet" href="../../assets/styles.css">
</head>
<body class="is-subpage">
  {page_header("../../", active="methods")}
  <div class="read-progress" aria-hidden="true"><div class="read-progress-bar"></div></div>

  <header class="reader-hero">
    <div class="container">
      <nav class="breadcrumb" aria-label="面包屑导航">
        <a href="../../index.html">首页</a>
        <span aria-hidden="true">/</span>
        <a href="../../index.html#methods">方法书架</a>
        <span aria-hidden="true">/</span>
        <span>{esc(g["badge"])}</span>
      </nav>
      <h1>{esc(g["title"])}</h1>
      <p class="reader-summary">{esc(g["summary"])}</p>
      <div class="reader-meta-row">
        <span>参考作者：{esc(g.get("source_author", "TownDistill"))}</span>
        <span>材料口径：{esc(g.get("data_basis", ""))}</span>
      </div>
      <div class="reader-actions">
        {dl_buttons}
        <a class="btn btn-outline-light btn-sm" href="../../index.html#methods">← 返回方法书架</a>
      </div>
    </div>
  </header>

  <main id="main" class="container reader-shell">
    <aside class="toc-aside" aria-label="章节目录">
      <p class="toc-title">章节目录（共 {len(toc)} 节）</p>
      <ul class="toc-list">{toc_items}</ul>
    </aside>

    <article class="article-body" data-guide-slug="{esc(g["slug"])}" data-guide-title="{esc(g["title"])}">
      <details class="mobile-toc">
        <summary>展开章节目录（共 {len(toc)} 节）</summary>
        <ul class="toc-list" style="margin-top:10px;">{toc_items}</ul>
      </details>

      <div class="takeaway-box">
        <strong>核心结论 · KEY TAKEAWAY</strong>
        <p>{esc(g.get("takeaway", ""))}</p>
      </div>

      <div class="prose">
        {body_html}
      </div>

      {sources_html}
      {related_html}
    </article>
  </main>

  {page_footer("../../")}
  <script src="../../assets/site.js" defer></script>
</body>
</html>
"""
        out_dir = ROOT / "guides" / g["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(guide_page, encoding="utf-8")
        sitemap_urls.append(f"{SITE_URL}/guides/{g['slug']}/")

    # 2. Build all 3 standalone creator template pages
    templates_list: list[dict] = []
    for t in templates_raw:
        slug = t["id"].replace("template-", "")
        t_item = dict(t)
        t_item["slug"] = slug
        t_item["md_path"] = CONTENT_DIR / "templates" / t["file"]
        t_item["dl_md"] = f"downloads/templates/{t['file']}"
        templates_list.append(t_item)

        raw_md = t_item["md_path"].read_text(encoding="utf-8")
        body_html, _ = render_markdown(raw_md, f"tpl-{slug}")
        companion = id_to_target.get(t_item.get("guide", ""))
        companion_btn = (
            f'<a class="btn btn-outline-light btn-sm" href="../../{esc(companion[0])}">配套教程：{esc(companion[1][:22])} ↗</a>'
            if companion
            else ""
        )

        tpl_page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{esc(t_item["title"])} · 创作模板 · 小镇蒸馏家</title>
  <meta name="description" content="{esc(t_item["summary"])}">
  <link rel="icon" type="image/png" href="../../assets/favicon.png">
  <link rel="stylesheet" href="../../assets/styles.css">
</head>
<body class="is-subpage">
  {page_header("../../", active="toolkit")}
  <header class="reader-hero">
    <div class="container">
      <nav class="breadcrumb" aria-label="面包屑导航">
        <a href="../../index.html">首页</a>
        <span aria-hidden="true">/</span>
        <a href="../../index.html#toolkit">工具箱与模板</a>
        <span aria-hidden="true">/</span>
        <span>{esc(t_item["title"])}</span>
      </nav>
      <h1>{esc(t_item["title"])}</h1>
      <p class="reader-summary">{esc(t_item["summary"])}</p>
      <div class="reader-actions">
        <button type="button" class="btn btn-gold btn-sm" data-copy-raw="raw-template-md">一键复制 Markdown</button>
        <a class="btn btn-outline-light btn-sm" href="../../{esc(t_item["dl_md"])}" download>下载 .md 文件 ↓</a>
        {companion_btn}
      </div>
    </div>
  </header>

  <main id="main" class="container" style="padding:40px 0 72px;max-width:860px;">
    <article class="article-body">
      <div class="prose">
        {body_html}
      </div>
      <div class="code-block" style="margin-top:32px;">
        <div class="code-block-head">
          <span>Markdown 原文（{esc(t_item["file"])}）</span>
          <button type="button" class="copy-btn" data-copy-raw="raw-template-md">复制原文</button>
        </div>
        <pre><code id="raw-template-md">{esc(raw_md)}</code></pre>
      </div>
    </article>
  </main>

  {page_footer("../../")}
  <script src="../../assets/site.js" defer></script>
</body>
</html>
"""
        tdir = ROOT / "templates" / slug
        tdir.mkdir(parents=True, exist_ok=True)
        (tdir / "index.html").write_text(tpl_page, encoding="utf-8")
        sitemap_urls.append(f"{SITE_URL}/templates/{slug}/")

    # 3. Build homepage cards HTML
    flagship_cards = []
    method_cards = []
    for idx, g in enumerate(all_guides, start=1):
        num = f"NO.{idx:02d}"
        extras = "".join(
            f'<a class="mini-dl" href="{esc(d["href"])}" download>{esc(d["label"])} ↓</a>'
            for d in g.get("downloads", [])
        )
        card = f"""<article class="guide-card reveal{' flagship' if g['kind'] == 'flagship' else ''}" data-guide-card data-guide-kind="{esc(g['kind'])}" data-search-text="{esc(guide_search_texts[g['slug']])}">
  <div class="guide-meta">
    <span class="guide-num">{num}</span>
    <span class="pill{' pill-gold' if g['kind'] == 'flagship' else ' pill-cyan'}">{esc(g["badge"])}</span>
  </div>
  <h3><a href="guides/{esc(g['slug'])}/">{esc(g["title"])}</a></h3>
  <p class="guide-summary">{esc(g["summary"])}</p>
  <p class="guide-takeaway">{esc(g.get("takeaway", ""))}</p>
  <div class="guide-foot">
    <a class="guide-read-link" href="guides/{esc(g['slug'])}/">开始阅读 →</a>
    <div class="guide-extras">{extras}<a class="mini-dl" href="{esc(g['dl_md'])}" download>MD ↓</a></div>
  </div>
</article>"""
        if g["kind"] == "flagship":
            flagship_cards.append(card)
        else:
            method_cards.append(card)

    template_cards = []
    for idx, t in enumerate(templates_list, start=1):
        template_cards.append(
            f"""<article class="template-card reveal">
  <span class="pill">TEMPLATE {idx:02d} · Markdown</span>
  <h3><a href="templates/{esc(t['slug'])}/">{esc(t["title"])}</a></h3>
  <p>{esc(t["summary"])}</p>
  <div class="template-actions">
    <a class="btn btn-outline-dark btn-sm" href="templates/{esc(t['slug'])}/">预览与复制 →</a>
    <a class="mini-dl" style="display:inline-flex;align-items:center;" href="{esc(t['dl_md'])}" download>下载 .md ↓</a>
  </div>
</article>"""
        )

    cli_snippet = """# 1. 安装（纯 Python 3.9+ 标准库，国内环境零依赖秒装）
pip install git+https://github.com/Towndistill/fbmquant-cli.git

# 2. 绑定 FBMQuant 免费会员 API Key（官网微信扫码 1 秒领取）
fbmquant login <YOUR_API_KEY>

# 3. 命令行直查楼市量化摘要与单盘档案
fbmquant summary --city xiamen --json
fbmquant new-home --city xiamen --q 环东万宸"""

    mcp_snippet = """{
  "mcpServers": {
    "fbmquant": {
      "command": "fbmquant",
      "args": ["mcp"],
      "env": {
        "FBM_API_KEY": "替换为您的 FBMQuant 会员 API Key"
      }
    }
  }
}"""

    openapi_snippet = """# 扣子 Coze / 豆包智能体 / Dify：直接导入 OpenAPI 3.1 描述文件
https://raw.githubusercontent.com/Towndistill/fbmquant-cli/main/integrations/openapi.json

# 火山方舟 / Kimi / 智谱 GLM / MiniMax / DeepSeek Function Calling：
fbmquant tools-schema"""

    marquee_unit = (
        '<span>不断探索 <i class="sep">✦</i> KEEP EXPLORING <i class="sep">✦</i> '
        '不断学习 <i class="sep">✦</i> KEEP LEARNING <i class="sep">✦</i> '
        '不断创新 <i class="sep">✦</i> KEEP INNOVATING <i class="sep">✦</i> '
        '不断优化 <i class="sep">✦</i> KEEP OPTIMIZING <i class="sep">✦</i> '
        '不断迭代 <i class="sep">✦</i> KEEP ITERATING <i class="sep">✦</i> '
        'AI AGENT <i class="sep">✦</i> MCP SERVER <i class="sep">✦</i></span>'
    )

    index_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>小镇蒸馏家 · TownDistill — Ideas distilled. Tools built.</title>
  <meta name="description" content="小镇蒸馏家（TownDistill）个人官网：AI 与赛博蓝金蒸馏工作室。开源 Agent 工具 fbmquant-cli、FBMQuant 楼市量化与 10 篇可复现 AI 实践教程。">
  <meta property="og:title" content="小镇蒸馏家 · TownDistill">
  <meta property="og:description" content="Ideas distilled. Tools built. 不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代。">
  <meta property="og:image" content="{SITE_URL}/assets/hero-blue.jpg">
  <link rel="icon" type="image/png" href="assets/favicon.png">
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body>
  <!-- 0. Ultra-Fast Cyber Boot Curtain -->
  <div id="boot-loader" class="boot-loader" aria-hidden="true">
    <div class="boot-inner">
      <img class="boot-mark" src="assets/avatar-ui.png" alt="" width="68" height="68">
      <div class="boot-meta">
        <span>DISTILLING SIGNAL</span>
        <span id="boot-pct">000</span>
      </div>
      <div class="boot-track"><div id="boot-bar" class="boot-bar"></div></div>
      <div class="boot-brand">小镇蒸馏家 · TOWNDISTILL</div>
    </div>
  </div>

  {page_header("")}

  <main id="main">
    <!-- 1. Pinned Cinematic Hero + Distillation Flask Scroll Portal -->
    <section id="portal-track" class="portal-track" aria-label="赛博蓝金蒸馏瓶开场">
      <div class="portal-stage">
        <div class="portal-camera" aria-hidden="true">
          <img src="assets/hero-blue.jpg" alt="蒸馏瓶里的海滨小镇主视觉" width="1600" height="800" fetchpriority="high" decoding="async">
        </div>
        <div class="portal-scrim" aria-hidden="true"></div>
        <div class="portal-sheen" aria-hidden="true"></div>

        <div class="portal-rings" aria-hidden="true">
          <span></span><span></span><span></span>
        </div>

        <div class="hero-hud" aria-hidden="true">
          <div class="container hero-hud-inner">
            <span class="hud-pill">● ONLINE · BATCH 2026.12 · 10 GUIDES · MCP v0.2</span>
            <span class="hero-hud-right">TOWNDISTILL.GITHUB.IO // AI &amp; CYBER STUDIO</span>
          </div>
        </div>

        <div class="container hero-stage-copy">
          <div class="hero-copy-wrap">
            <span class="hero-kicker">AI STUDIO // CYBER DISTILLATION LAB</span>
            <h1 class="hero-giant"><span class="accent">小</span>镇蒸馏家</h1>
            <p class="hero-en-sub">Ideas distilled. Tools built.</p>
            <div class="hero-motto-box">
              <p class="hero-motto-cn">不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代</p>
              <p class="hero-motto-en">Keep Exploring · Keep Learning · Keep Innovating · Keep Optimizing · Keep Iterating</p>
            </div>
            <div class="hero-actions">
              <a class="btn btn-gold" href="#open-source">进入开源实验室 ↗</a>
              <a class="btn btn-cyber" href="#methods">方法书架（10 篇）</a>
              <a class="btn btn-outline-light" href="#toolkit">工具箱 &amp; 离线包</a>
            </div>
          </div>
        </div>

        <!-- Mid-Scroll Cyber Reticle diving into the Distillation Flask -->
        <div id="portal-reticle" class="portal-reticle" aria-hidden="true">
          <div class="reticle-core">
            <svg class="reticle-svg" viewBox="0 0 400 400" fill="none">
              <g class="reticle-ring-spin">
                <circle cx="200" cy="200" r="184" stroke="rgba(56,217,255,0.45)" stroke-width="1" stroke-dasharray="6 8"/>
                <circle cx="200" cy="200" r="158" stroke="rgba(232,194,107,0.5)" stroke-width="1.5" stroke-dasharray="48 16 12 16"/>
              </g>
              <line x1="200" y1="6" x2="200" y2="28" stroke="#38d9ff" stroke-width="1.5"/>
              <line x1="200" y1="372" x2="200" y2="394" stroke="#38d9ff" stroke-width="1.5"/>
              <line x1="6" y1="200" x2="28" y2="200" stroke="#e8c26b" stroke-width="1.5"/>
              <line x1="372" y1="200" x2="394" y2="200" stroke="#e8c26b" stroke-width="1.5"/>
            </svg>
            <div class="reticle-readout">
              <span class="reticle-tag">CHAMBER LOCKED // DISTILLATION PORTAL</span>
              <p>把实践，<em>蒸馏成作品</em>。</p>
              <div class="reticle-telemetry">
                <span>CLI · MCP v0.2</span>
                <span>10 AUDITED GUIDES</span>
                <span>ZERO NOISE</span>
              </div>
            </div>
          </div>
        </div>

        <div class="portal-cue" aria-hidden="true">
          <span class="cue-chevrons">⌄</span>
          <span>向下滑动，潜入蒸馏瓶里的小镇</span>
        </div>
        <button type="button" id="skip-portal" class="skip-portal">跳过开场 ↓</button>
      </div>
    </section>

    <!-- Cyber Marquee Divider -->
    <div id="marquee-band" class="marquee-band" aria-label="品牌动态横幅">
      <div class="marquee-track">
        {marquee_unit}{marquee_unit}
      </div>
      <button type="button" id="marquee-toggle" class="marquee-toggle" aria-label="暂停或继续滚动横幅">暂停 Ⅱ</button>
    </div>

    <!-- Section 01: Open Source Lab -->
    <section id="open-source" class="section section-cyber">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">01 // OPEN SOURCE LAB</span>
            <h2>fbmquant-cli v0.2.0</h2>
          </div>
          <p class="section-desc">面向国内外主流 AI Agent 生态打造的官方会员制楼市量化 CLI 与零依赖标准 MCP Server。</p>
        </div>

        <div class="oss-grid reveal">
          <div>
            <div class="oss-meta">
              <span class="pill pill-cyan">MIT LICENSE</span>
              <span class="pill pill-gold">Python 3.9+ 零第三方依赖</span>
              <span class="pill pill-cyan">MCP · OpenAPI 3.1</span>
            </div>
            <h3 class="oss-title">一套客户端，打通国内外 AI 生态</h3>
            <p class="oss-lead">用结构化、可追溯的官方 JSON 数据通道替代脆弱网页抓取；免费注册 FBMQuant 会员即可领取专属 API Key（40 次/天免费额度）。</p>
            <ul class="oss-features">
              <li>内置 3 个标准 MCP 工具：<code>fbmquant_me</code>、<code>fbmquant_market_summary</code>、<code>fbmquant_new_home_lookup</code></li>
              <li>国内环境零依赖秒装，同时提供 OpenAPI 3.1 插件描述与 OpenAI 兼容 <code>tools-schema</code></li>
              <li>严格遵守零匿名抓取原则与数据口径追溯，不提供未授权全库批量镜像</li>
            </ul>
            <div class="eco-chips" aria-label="支持的 AI 平台">
              <span class="eco-chip">豆包 / 扣子 Coze</span>
              <span class="eco-chip">火山方舟 / Trae</span>
              <span class="eco-chip">腾讯 WorkBuddy</span>
              <span class="eco-chip">Kimi</span>
              <span class="eco-chip">智谱 GLM</span>
              <span class="eco-chip">MiniMax</span>
              <span class="eco-chip">DeepSeek</span>
              <span class="eco-chip">Claude / Cursor</span>
              <span class="eco-chip">OpenClaw</span>
            </div>
            <div class="hero-actions">
              <a class="btn btn-gold" href="https://github.com/Towndistill/fbmquant-cli" target="_blank" rel="noopener noreferrer">GitHub 源码仓库 ↗</a>
              <a class="btn btn-cyber" href="https://www.fbmquant.cn/data-access" target="_blank" rel="noopener noreferrer">Agent 接入文档 ↗</a>
            </div>
          </div>

          <div class="code-box" data-tabs>
            <div class="code-tablist" role="tablist" aria-label="fbmquant-cli 接入方式">
              <button type="button" role="tab" id="tab-cli" aria-selected="true" tabindex="0">01. CLI</button>
              <button type="button" role="tab" id="tab-mcp" aria-selected="false" tabindex="-1">02. MCP Server</button>
              <button type="button" role="tab" id="tab-openapi" aria-selected="false" tabindex="-1">03. Coze / Tools</button>
            </div>
            <div class="code-panels">
              <div role="tabpanel" aria-labelledby="tab-cli">
                <div class="code-panel-inner">
                  <div class="code-panel-bar">
                    <span>bash // 30 秒命令行直查</span>
                    <button type="button" class="copy-btn" data-copy-target="snippet-cli">复制</button>
                  </div>
                  <pre><code id="snippet-cli">{esc(cli_snippet)}</code></pre>
                </div>
              </div>
              <div role="tabpanel" aria-labelledby="tab-mcp" hidden="until-found">
                <div class="code-panel-inner">
                  <div class="code-panel-bar">
                    <span>mcp-config.json // WorkBuddy · Trae · Kimi · Cursor · Claude</span>
                    <button type="button" class="copy-btn" data-copy-target="snippet-mcp">复制</button>
                  </div>
                  <pre><code id="snippet-mcp">{esc(mcp_snippet)}</code></pre>
                </div>
              </div>
              <div role="tabpanel" aria-labelledby="tab-openapi" hidden="until-found">
                <div class="code-panel-inner">
                  <div class="code-panel-bar">
                    <span>OpenAPI 3.1 // Coze · 火山方舟 · GLM · DeepSeek</span>
                    <button type="button" class="copy-btn" data-copy-target="snippet-openapi">复制</button>
                  </div>
                  <pre><code id="snippet-openapi">{esc(openapi_snippet)}</code></pre>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Section 02: Three-Brand Matrix -->
    <section id="brands" class="section section-paper">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">02 // BRAND SYSTEM</span>
            <h2>三条主线，各自聚焦</h2>
          </div>
          <p class="section-desc">主站承载方法、开源与实践沉淀；专业数据研究与视频内容系列各自保持清晰边界。</p>
        </div>

        <div class="brand-grid">
          <article class="brand-card reveal">
            <span class="card-index">NO.01</span>
            <div class="brand-card-head">
              <img class="brand-badge-img" src="assets/avatar-glass.jpg" alt="小镇蒸馏家玻璃瓶头像" width="56" height="56" loading="lazy">
              <div>
                <h3>小镇蒸馏家</h3>
                <small>TOWNDISTILL · 主品牌与工具箱</small>
              </div>
            </div>
            <p>围绕 AI 工程工作流、开源客户端与可复现教程，把每一次真实踩坑和验证记录蒸馏成他人也能直接复用的方法。</p>
            <div class="brand-card-foot">
              <span>开源 · 教程 · 模板</span>
              <a href="https://github.com/Towndistill" target="_blank" rel="noopener noreferrer">GitHub 主页 ↗</a>
            </div>
          </article>

          <article class="brand-card reveal">
            <span class="card-index">NO.02</span>
            <div class="brand-card-head">
              <div class="brand-monogram" aria-hidden="true">FBM</div>
              <div>
                <h3>FBMQuant 楼市量化</h3>
                <small>REAL ESTATE DATA · 数据研究</small>
              </div>
            </div>
            <p>聚焦厦门及重点城市房地产市场数据研究、日频网签追踪、单盘量化档案与会员制 Agent 数据接口。</p>
            <div class="brand-card-foot">
              <span>已上线公开站点</span>
              <a href="https://www.fbmquant.cn" target="_blank" rel="noopener noreferrer">访问 fbmquant.cn ↗</a>
            </div>
          </article>

          <article class="brand-card reveal">
            <span class="card-index">NO.03</span>
            <div class="brand-card-head">
              <img class="brand-badge-img" src="assets/giants-logo.jpg" alt="巨人的答案标志" width="56" height="56" loading="lazy">
              <div>
                <h3>巨人的答案</h3>
                <small>VIDEO SERIES · 人物与商业研究</small>
              </div>
            </div>
            <p>拆解穿越周期的商业案例与人物关键抉择，将一手资料、时间线核对与脚本结构制作成深度视频系列。</p>
            <div class="brand-card-foot">
              <span>视频系列筹备中</span>
              <a href="#methods">查看相关制作方法 →</a>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- Section 03: Field Notes / Methods Library (10 Audited Guides) -->
    <section id="methods" class="section section-cyber">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">03 // FIELD NOTES &amp; GUIDES</span>
            <h2>10 篇已核验的实践教程与方法导读</h2>
          </div>
          <p class="section-desc">每篇均标注原始出处、口径边界与可动手练习，点开即进入带章节目录与进度记忆的独立阅读页。</p>
        </div>

        <div id="resume-banner" class="resume-banner" role="region" aria-label="继续阅读">
          <div>
            <span>上次阅读进度：</span>
            <strong data-resume-label></strong>
          </div>
          <a class="btn btn-gold btn-sm" data-resume-link href="#methods">继续上次章节 →</a>
        </div>

        <div class="library-toolbar">
          <div class="filter-pills" role="group" aria-label="筛选教程分类">
            <button type="button" class="filter-pill" data-guide-filter="all" aria-pressed="true">全部（10 篇）</button>
            <button type="button" class="filter-pill" data-guide-filter="flagship" aria-pressed="false">深度十章教程（2）</button>
            <button type="button" class="filter-pill" data-guide-filter="method" aria-pressed="false">公开方法导读（8）</button>
          </div>
          <div class="search-wrap">
            <input id="library-search" class="search-input" type="search" placeholder="搜索教程、作者、关键词（按 / 聚焦）" aria-label="搜索方法书架">
            <button type="button" id="library-search-clear" class="search-clear" aria-label="清空搜索">×</button>
          </div>
        </div>
        <p id="library-search-status" class="search-status" aria-live="polite"></p>

        <div class="flagship-grid">
          {"".join(flagship_cards)}
        </div>

        <div class="guide-grid">
          {"".join(method_cards)}
        </div>

        <div id="library-empty" class="empty-state">
          <p>没有找到匹配的教程或导读。</p>
          <button type="button" id="library-reset" class="btn btn-cyber btn-sm">重置筛选条件</button>
        </div>
      </div>
    </section>

    <!-- Section 04: Toolkit, Interactive NBS Chart & Creator Templates -->
    <section id="toolkit" class="section section-paper">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">04 // DISTILLATION TOOLKIT</span>
            <h2>互动图表、可复现练习与原创模板</h2>
          </div>
          <p class="section-desc">零门槛直接下载：包含国家统计局蓝金动态图表、离线复现代码包、PDF 读本以及 3 份原创创作检查表。</p>
        </div>

        <div class="toolkit-layout reveal">
          <div id="nbs-chart-mount"></div>

          <aside class="downloads-panel">
            <h3>离线练习包与数据下载</h3>
            <p>所有压缩包仅包含合成示例输入、任务提示、验证脚本与参考输出，支持离线复跑。</p>
            <ul class="dl-list">
              <li class="dl-item">
                <div>
                  <strong>Claude Code 练习包 &amp; 12 页 PDF</strong>
                  <small>Node.js 筛选函数验收实验 + 离线版长文</small>
                </div>
                <div class="guide-extras">
                  <a class="mini-dl" href="downloads/claude-practice.zip" download>ZIP ↓</a>
                  <a class="mini-dl" href="downloads/claude-guide.pdf" download>PDF ↓</a>
                </div>
              </li>
              <li class="dl-item">
                <div>
                  <strong>卡帕西 LLM 练习包 &amp; 11 页 PDF</strong>
                  <small>合成 CSV 档案证据核对脚本 + 离线版长文</small>
                </div>
                <div class="guide-extras">
                  <a class="mini-dl" href="downloads/karpathy-practice.zip" download>ZIP ↓</a>
                  <a class="mini-dl" href="downloads/karpathy-guide.pdf" download>PDF ↓</a>
                </div>
              </li>
              <li class="dl-item">
                <div>
                  <strong>蓝金动态图表离线模板包</strong>
                  <small>可修改 data.json 并用 Python 标准库重建</small>
                </div>
                <div class="guide-extras">
                  <a class="mini-dl" href="downloads/fbm-chart-kit.zip" download>ZIP ↓</a>
                  <a class="mini-dl" href="downloads/fbm-data.csv" download>CSV ↓</a>
                </div>
              </li>
              <li class="dl-item">
                <div>
                  <strong>动态图表 1080p 演示视频</strong>
                  <small>12 秒 1920×1080 / 24fps 无声 MP4 样例</small>
                </div>
                <div class="guide-extras">
                  <a class="mini-dl" href="downloads/fbm-chart-demo.mp4" download>MP4 ↓</a>
                  <a class="mini-dl" href="downloads/fbm-data.json" download>JSON ↓</a>
                </div>
              </li>
            </ul>
          </aside>
        </div>

        <div class="template-grid">
          {"".join(template_cards)}
        </div>
      </div>
    </section>
  </main>

  {page_footer("", is_home=True)}
  <script src="assets/chart.js" defer></script>
  <script src="assets/site.js" defer></script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")

    # 4. Sitemap & robots.txt
    urls_xml = "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in sitemap_urls)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls_xml}\n</urlset>\n',
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )

    print(f"Built TownDistill static site: 1 index + {len(all_guides)} guides + {len(templates_list)} templates.")


if __name__ == "__main__":
    build()
