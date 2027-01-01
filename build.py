#!/usr/bin/env python3
"""Zero-dependency static site generator for TownDistill (towndistill.github.io)."""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "src" / "content"
SITE_URL = "https://towndistill.github.io"
SITE_DESC = "小镇蒸馏家（TownDistill）：把 AI 实践蒸馏成工具、方法和作品。开源项目、学习笔记与每日 AI 精选。"

FLAGSHIP_TUTORIALS = [
    {
        "id": "work-3b1898818fb9",
        "slug": "claude-code",
        "file": "claude-code.md",
        "kind": "flagship",
        "title": "Claude Code 的工作方法：把需求写成可验收的任务",
        "summary": "10 章完整实战指南：把一句模糊需求拆解为目标、范围、材料与可执行验收，附完整 Node.js 合成练习与 12 页离线 PDF。",
        "source_author": "Anthropic · Claude Code 官方文档 + 本站实测练习",
        "takeaway": "把「帮我改好」变成有明确边界和验收命令的任务；看到实际命令输出和边界测试通过，才算交付完成。",
        "downloads": [
            {"label": "练习包", "href": "downloads/claude-practice.zip"},
            {"label": "PDF", "href": "downloads/claude-guide.pdf"},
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
        "title": "卡帕西怎么使用大模型：把资料、工具与程序连成短循环",
        "summary": "10 章完整实践路线：区分模型已知、材料明写与待核实项，配套合成 CSV 档案、Python 校验脚本与 11 页离线 PDF。",
        "source_author": "Andrej Karpathy · How I use LLMs + 本站实测练习",
        "takeaway": "把结论拆成「材料事实、基于事实的建议、目前未知项」三层，涉及计数与汇总时交给程序复算。",
        "downloads": [
            {"label": "练习包", "href": "downloads/karpathy-practice.zip"},
            {"label": "PDF", "href": "downloads/karpathy-guide.pdf"},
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

    def repl_code(m: re.Match[str]) -> str:
        return stash(f"<code>{esc(m.group(1))}</code>")

    s = re.sub(r"`([^`\n]+)`", repl_code, text)

    def repl_link(m: re.Match[str]) -> str:
        label = esc(m.group(1))
        url = m.group(2).strip()
        if not re.match(r"^(https?://|mailto:|#|/)", url):
            return label
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else ""
        return stash(f'<a href="{esc(url)}"{ext}>{label}</a>')

    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl_link, s)
    s = esc(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)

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

        if re.match(r"^([-*_])\1{2,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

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

        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            q_html = "<br>".join(render_inline(q) for q in q_lines if q)
            out.append(f"<blockquote><p>{q_html}</p></blockquote>")
            continue

        if re.match(r"^[-*+]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^[-*+]\s+", lines[i].strip()):
                item_text = re.sub(r"^[-*+]\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append(f'<ol>{"".join(items)}</ol>')
            continue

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
      <a href="{prefix}index.html#works"{' aria-current="page"' if active == 'works' else ''}>作品</a>
      <a href="{prefix}releases/" class="hide-xs"{' aria-current="page"' if active == 'releases' else ''}>发布</a>
      <a href="{prefix}signal/"{' aria-current="page"' if active == 'signal' else ''}>精选</a>
      <a href="{prefix}notes/"{' aria-current="page"' if active == 'notes' else ''}>笔记</a>
      <a href="{prefix}lab/" class="hide-xs"{' aria-current="page"' if active == 'lab' else ''}>工具箱</a>
      <a href="{prefix}about/" class="hide-xs"{' aria-current="page"' if active == 'about' else ''}>关于</a>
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
        <a href="{prefix}index.html#works">作品</a>
        <a href="{prefix}releases/">发布档案</a>
        <a href="{prefix}signal/">精选</a>
        <a href="{prefix}notes/">笔记</a>
        <a href="{prefix}lab/">工具箱</a>
        <a href="{prefix}about/">关于</a>
        <a href="https://fbmquant.com/agents" target="_blank" rel="noopener noreferrer">FBMQuant Global ↗</a>
        <a href="https://www.fbmquant.cn" target="_blank" rel="noopener noreferrer">FBMQuant 中文 ↗</a>
        <a href="https://github.com/Towndistill" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
      </div>
      <div class="footer-copy">
        <span>小镇蒸馏家 · FBMQuant · 巨人的答案</span>
        <span>© 2026 TownDistill · 不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代</span>
      </div>
    </div>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>"""


def head_common(prefix: str, extra: str = "") -> str:
    return (
        f'  <link rel="icon" type="image/png" href="{prefix}assets/favicon.png">\n'
        f'  <link rel="alternate" type="application/atom+xml" title="小镇蒸馏家 · TownDistill" href="{prefix}feed.xml">\n'
        f'  <link rel="expect" href="#main" blocking="render">\n'
        f'{extra}'
        f'  <link rel="stylesheet" href="{prefix}assets/styles.css">'
    )


def picture(
    stem: str,
    alt: str,
    manifest: dict,
    prefix: str = "",
    pic_cls: str = "",
    eager: bool = False,
    sizes: str = "(max-width:720px) 100vw, 50vw",
    vt_name: str = "",
    parallax: bool = False,
) -> str:
    classes = [c for c in (pic_cls, "parallax" if parallax else "") if c]
    pic_attr = f' class="{" ".join(classes)}"' if classes else ""
    load_attr = 'fetchpriority="high" decoding="async"' if eager else 'loading="lazy" decoding="async"'
    vt_attr = f' style="view-transition-name:{esc(vt_name)};"' if vt_name else ""

    if stem == "hero":
        m = manifest.get("hero", {"w1600": 1600, "h1600": 800})
        srcset = f"{prefix}assets/img/hero-900.webp 900w, {prefix}assets/img/hero-1600.webp 1600w"
        return (
            f'<picture{pic_attr}>'
            f'<source type="image/webp" srcset="{srcset}" sizes="{esc(sizes)}">'
            f'<img src="{prefix}assets/hero-blue.jpg" alt="{esc(alt)}" '
            f'width="{m["w1600"]}" height="{m["h1600"]}" {load_attr}{vt_attr}>'
            f"</picture>"
        )

    use_stem = stem if stem in manifest else "explore-notes"
    m = manifest.get(use_stem, {"w1200": 1200, "h1200": 675})
    srcset = f"{prefix}assets/img/{use_stem}-600.webp 600w, {prefix}assets/img/{use_stem}-1200.webp 1200w"
    return (
        f'<picture{pic_attr}>'
        f'<source type="image/webp" srcset="{srcset}" sizes="{esc(sizes)}">'
        f'<img src="{prefix}assets/img/{use_stem}-1200.webp" alt="{esc(alt)}" '
        f'width="{m["w1200"]}" height="{m["h1200"]}" {load_attr}{vt_attr}>'
        f"</picture>"
    )


def render_note_card(
    g: dict,
    prefix: str,
    manifest: dict,
    include_downloads: bool = False,
    search_attr: str = "",
    cover_sizes: str = "(max-width:720px) 100vw, 480px",
) -> str:
    label = "长篇教程" if g["kind"] == "flagship" else "方法导读"
    badge_cls = "pill-gold" if g["kind"] == "flagship" else "pill-cyan"
    author = g.get("source_author", "TownDistill")
    slug = g["slug"]
    cover_stem = f"note-{slug}"
    cover_html = picture(
        cover_stem,
        g["title"],
        manifest,
        prefix=prefix,
        sizes=cover_sizes,
        vt_name=f"cover-{slug}",
    )
    extras_html = ""
    if include_downloads:
        dl_links = "".join(
            f'<a class="mini-dl" href="{prefix}{esc(d["href"])}" download>{esc(d["label"])} ↓</a>'
            for d in g.get("downloads", [])
        )
        dl_links += f'<a class="mini-dl" href="{prefix}{esc(g["dl_md"])}" download>MD ↓</a>'
        extras_html = f'<div class="guide-extras">{dl_links}</div>'
    search_attrs = (
        f' data-guide-card data-guide-kind="{esc(g["kind"])}" data-search-text="{esc(search_attr)}"'
        if search_attr
        else ""
    )
    return f"""<article class="guide-card reveal{' flagship' if g['kind'] == 'flagship' else ''}"{search_attrs}>
  <a class="guide-cover media" href="{prefix}guides/{esc(slug)}/" tabindex="-1" aria-hidden="true">
    {cover_html}
  </a>
  <div class="guide-meta">
    <span class="pill {badge_cls}">{label}</span>
    <span>{esc(author)}</span>
  </div>
  <h3><a href="{prefix}guides/{esc(slug)}/">{esc(g["title"])}</a></h3>
  <p class="guide-summary">{esc(g["summary"])}</p>
  <div class="guide-foot">
    <a class="guide-read-link" href="{prefix}guides/{esc(slug)}/">阅读 →</a>
    {extras_html}
  </div>
</article>"""


def render_signal_row(item: dict, picks_map: dict[str, str], with_filter_attr: bool = False) -> str:
    link = item.get("link", "")
    note = picks_map.get(link, "").strip()
    has_pick = link in picks_map
    pick_badge = '<span class="signal-pick">推荐</span>' if has_pick else ""
    note_html = f'<p class="signal-note">{esc(note)}</p>' if note else ""
    filter_attr = f' data-signal-row data-source="{esc(item["source"])}"' if with_filter_attr else ""
    return f"""<li class="signal-row"{filter_attr}>
  <span class="signal-source">{esc(item["source"])}</span>
  <div class="signal-main">
    <a class="signal-title" href="{esc(link)}" target="_blank" rel="noopener noreferrer">{pick_badge}{esc(item["title"])}</a>
    {note_html}
  </div>
  <span class="signal-date">{esc(item["date"])}</span>
</li>"""


def render_work_card(w: dict, manifest: dict) -> str:
    if w.get("terminal"):
        btns = "".join(
            f'<a class="btn {"btn-gold" if lk.get("primary") else "btn-cyber"} btn-sm" href="{esc(lk["href"])}" target="_blank" rel="noopener noreferrer">{esc(lk["label"])}</a>'
            for lk in w.get("links", [])
        )
        compat = f'<p class="work-compat">{esc(w["compat"])}</p>' if w.get("compat") else ""
        cover_html = picture(
            w["image"],
            w["title"],
            manifest,
            prefix="",
            sizes="(max-width:720px) 100vw, 560px",
            parallax=True,
        )
        tabs = w.get("code_tabs") or []
        wid = esc(w["id"])
        tab_btns = "".join(
            f'<button type="button" role="tab" id="tab-{wid}-{i}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{"0" if i == 0 else "-1"}">{esc(t["label"])}</button>'
            for i, t in enumerate(tabs)
        )
        tab_panels = "".join(
            f"""<div role="tabpanel" aria-labelledby="tab-{wid}-{i}"{"" if i == 0 else ' hidden="until-found"'}>
                  <div class="code-panel-inner">
                    <div class="term-copy-wrap">
                      <button type="button" class="copy-btn" data-copy-target="snippet-{wid}-{i}">复制</button>
                    </div>
                    <pre><code id="snippet-{wid}-{i}">{esc(t["code"])}</code></pre>
                  </div>
                </div>"""
            for i, t in enumerate(tabs)
        )
        return f"""<article class="work-card big reveal">
            <div>
              <div class="work-card-media work-card-big-media media">
                {cover_html}
              </div>
              <span class="work-eyebrow">{esc(w["eyebrow"])}</span>
              <h3>{esc(w["title"])}</h3>
              <p class="work-desc">{esc(w["desc"])}</p>
              {compat}
              <div class="hero-actions" style="margin-bottom:22px;">
                {btns}
              </div>
            </div>

            <div class="term-window" data-tabs>
              <div class="term-chrome">
                <div class="term-chrome-left">
                  <div class="term-dots" aria-hidden="true"><span></span><span></span><span></span></div>
                  <div class="term-tablist" role="tablist" aria-label="{esc(w['title'])} 接入示例">
                    {tab_btns}
                  </div>
                </div>
              </div>
              <div class="code-panels">
                {tab_panels}
              </div>
            </div>
          </article>"""

    cover_html = picture(
        w["image"],
        w["title"],
        manifest,
        prefix="",
        sizes="(max-width:720px) 100vw, 520px",
        parallax=True,
    )
    logo_html = (
        f'<img class="work-logo" src="{esc(w["logo"])}" alt="{esc(w.get("logo_alt", w["title"]))}" width="64" height="64" loading="lazy">'
        if w.get("logo")
        else ""
    )
    links = w.get("links") or [{"label": "查看 →", "href": "#works"}]
    foot_links = "".join(
        f'<a href="{esc(lk["href"])}"{" target=\"_blank\" rel=\"noopener noreferrer\"" if lk["href"].startswith("http") else ""}>{esc(lk["label"])}</a>'
        for lk in links
    )
    status_cls = ' class="work-foot-muted"' if w.get("status") == "即将上线" else ""
    return f"""<article class="work-card small reveal">
            <div class="work-card-media media">
              {cover_html}
            </div>
            <div class="work-small-head">
              {logo_html}
              <div>
                <span class="work-eyebrow">{esc(w["eyebrow"])}</span>
                <h3>{esc(w["title"])}</h3>
              </div>
            </div>
            <p class="work-desc">{esc(w["desc"])}</p>
            <div class="work-foot">
              <span{status_cls}>{esc(w.get("status", "公开站点"))}</span>
              <div class="work-foot-links">{foot_links}</div>
            </div>
          </article>"""


def build_home(
    all_guides: list[dict],
    signal_items: list[dict],
    picks_map: dict[str, str],
    works_list: list[dict],
    sections_list: list[dict],
    manifest: dict,
) -> None:
    cli_snippet = """$ pip install git+https://github.com/Towndistill/fbmquant-cli.git
$ fbmquant login <YOUR_API_KEY>
$ fbmquant summary --city xiamen"""

    mcp_snippet = """{
  "mcpServers": {
    "fbmquant": {
      "command": "fbmquant",
      "args": ["mcp"],
      "env": {
        "FBM_API_KEY": "<YOUR_API_KEY>"
      }
    }
  }
}"""

    marquee_unit = (
        '<span>不断探索 <i class="sep">✦</i> KEEP EXPLORING <i class="sep">✦</i> '
        '不断学习 <i class="sep">✦</i> KEEP LEARNING <i class="sep">✦</i> '
        '不断创新 <i class="sep">✦</i> KEEP INNOVATING <i class="sep">✦</i> '
        '不断优化 <i class="sep">✦</i> KEEP OPTIMIZING <i class="sep">✦</i> '
        '不断迭代 <i class="sep">✦</i> KEEP ITERATING <i class="sep">✦</i></span>'
    )

    latest_signal = signal_items[:6]
    signal_block = (
        f'<ul class="signal-list reveal">{"".join(render_signal_row(it, picks_map) for it in latest_signal)}</ul>'
        if latest_signal
        else ""
    )

    explore_cards = "".join(
        f"""<a class="explore-card reveal" href="{esc(sec["href"])}">
            <div class="media">
              {picture(sec["image"], sec["title_cn"], manifest, prefix="", sizes="(max-width:720px) 100vw, 300px")}
            </div>
            <span class="explore-tag">{esc(sec["title_en"])}</span>
            <h3>{esc(sec["title_cn"])}</h3>
            <p>{esc(sec["intro"])}</p>
            <span class="explore-go">进入目录 →</span>
          </a>"""
        for sec in sections_list
    )

    works_cards = "".join(render_work_card(w, manifest) for w in works_list)

    note_slides = "".join(
        f'<div class="note-slide" data-carousel-slide data-slide-title="{esc(g["title"])}" '
        f'role="group" aria-roledescription="slide" aria-label="{idx} of {len(all_guides)}">'
        f'{render_note_card(g, prefix="", manifest=manifest, include_downloads=False, cover_sizes="(max-width:720px) 84vw, 380px")}'
        f'</div>'
        for idx, g in enumerate(all_guides, start=1)
    )

    hero_picture = picture("hero", "蒸馏瓶里的海滨小镇主视觉", manifest, prefix="", eager=True, sizes="100vw")

    index_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>小镇蒸馏家 · TownDistill — Ideas distilled. Tools built.</title>
  <meta name="description" content="{SITE_DESC}">
  <meta property="og:title" content="小镇蒸馏家 · TownDistill">
  <meta property="og:description" content="{SITE_DESC}">
  <meta property="og:image" content="{SITE_URL}/assets/hero-blue.jpg">
{head_common("")}
</head>
<body>
  <div id="boot-loader" class="boot-loader" aria-hidden="true">
    <div class="boot-inner">
      <img class="boot-mark" src="assets/avatar-ui.png" alt="" width="68" height="68">
      <div class="boot-meta">
        <span>LOADING</span>
        <span id="boot-pct">000</span>
      </div>
      <div class="boot-track"><div id="boot-bar" class="boot-bar"></div></div>
      <div class="boot-brand">小镇蒸馏家 · TOWNDISTILL</div>
    </div>
  </div>

  {page_header("")}

  <main id="main">
    <!-- 1. Hero Portal -->
    <section id="portal-track" class="portal-track" aria-label="小镇蒸馏家开场">
      <div class="portal-stage">
        <div class="portal-camera" aria-hidden="true">
          {hero_picture}
        </div>
        <div class="portal-scrim" aria-hidden="true"></div>
        <div class="portal-sheen" aria-hidden="true"></div>

        <div class="portal-rings" aria-hidden="true">
          <span></span><span></span><span></span>
        </div>

        <div class="container hero-stage-copy">
          <div class="hero-copy-wrap">
            <span class="hero-kicker">AI 实践 · 数据 · 内容创作</span>
            <h1 class="hero-giant"><span class="accent">小</span>镇蒸馏家</h1>
            <p class="hero-en-sub">Ideas distilled. Tools built.</p>
            <div class="hero-motto-box">
              <p class="hero-motto-cn">不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代</p>
              <p class="hero-motto-en">Keep Exploring · Keep Learning · Keep Innovating · Keep Optimizing · Keep Iterating</p>
            </div>
            <p class="hero-lead">把每一次 AI 实践，蒸馏成能复用的工具、方法和作品。</p>
            <div class="hero-actions">
              <a class="btn btn-gold" href="#works">看看作品 ↓</a>
              <a class="btn btn-cyber" href="notes/">读读笔记</a>
            </div>
          </div>
        </div>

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
              <span class="reticle-tag">TOWNDISTILL</span>
              <p>把实践，<em>蒸馏成作品</em>。</p>
            </div>
          </div>
        </div>

        <div class="portal-cue" aria-hidden="true">
          <span class="cue-chevrons">⌄</span>
          <span>向下滑动，走进蒸馏瓶里的小镇</span>
        </div>
        <button type="button" id="skip-portal" class="skip-portal">跳过开场 ↓</button>
      </div>
    </section>

    <!-- 2. Marquee -->
    <div id="marquee-band" class="marquee-band" aria-label="品牌格言">
      <div class="marquee-track">
        {marquee_unit}{marquee_unit}
      </div>
      <button type="button" id="marquee-toggle" class="marquee-toggle" aria-label="暂停或继续滚动横幅">暂停 Ⅱ</button>
    </div>

    <!-- 3. Explore Directory Band -->
    <section id="explore" class="section section-paper">
      <div class="container">
        <div class="chapter-intro">
          <div>
            <span class="section-num">EXPLORE · 目录导览</span>
            <h2 class="chapter-title">四个入口，走进小镇蒸馏家</h2>
          </div>
          <p class="section-desc">从工具作品、每日精选、学习笔记到开箱即用模板，每一站都能直接用起来。</p>
        </div>

        <div class="explore-grid">
          {explore_cards}
        </div>
      </div>
    </section>

    <!-- 4. Works Bento -->
    <section id="works" class="section section-cyber">
      <div class="container">
        <div class="chapter-intro">
          <div>
            <span class="section-num">01 · WORKS · 章节一</span>
            <h2 class="chapter-title">把实践写成工具与公开数据</h2>
          </div>
          <p class="section-desc">开源工具、楼市量化研究和商业人物视频，三条线各自生长。</p>
        </div>

        <div class="works-bento">
          {works_cards}
        </div>
      </div>
    </section>

    <!-- 5. Signal Feed -->
    <section id="signal" class="section section-paper">
      <div class="container">
        <div class="chapter-intro">
          <div>
            <span class="section-num">02 · SIGNAL · 章节二</span>
            <h2 class="chapter-title">今天值得读的 AI 精选</h2>
          </div>
          <p class="section-desc">每天自动收集 AI 领域一手信源的新文章，只留干货与原站直达。</p>
        </div>

        {signal_block}

        <div class="section-foot-link">
          <a class="btn btn-outline-dark btn-sm" href="signal/">查看全部 →</a>
        </div>
      </div>
    </section>

    <!-- 6. Notes Horizontal Snap Carousel -->
    <section id="notes" class="section section-cyber">
      <div class="container">
        <section class="notes-carousel" data-carousel aria-roledescription="carousel" aria-label="学习笔记精选">
          <div class="chapter-intro">
            <div>
              <span class="section-num">03 · NOTES · 章节三</span>
              <h2 class="chapter-title">全部 10 篇一手学习笔记</h2>
            </div>
            <div class="carousel-header-actions">
              <button type="button" class="carousel-btn" data-carousel-prev aria-label="上一组笔记">←</button>
              <button type="button" class="carousel-btn" data-carousel-next aria-label="下一组笔记">→</button>
              <a class="btn btn-cyber btn-sm" href="notes/">进入目录 →</a>
            </div>
          </div>

          <p class="visually-hidden" data-carousel-status role="status" aria-live="polite"></p>

          <div class="notes-track" data-carousel-track tabindex="0">
            {note_slides}
          </div>
        </section>
      </div>
    </section>

    <!-- 6. About Teaser -->
    <section class="section section-paper">
      <div class="container about-teaser reveal">
        <div>
          <h2>关于小镇蒸馏家</h2>
          <p>这里记录我用 AI 做数据、做工具、做内容的过程。好方法不该只停在收藏夹里。</p>
        </div>
        <div class="hero-actions">
          <a class="btn btn-outline-dark" href="about/">更多关于我 →</a>
          <a class="btn btn-gold" href="https://github.com/Towndistill" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        </div>
      </div>
    </section>
  </main>

  {page_footer("", is_home=True)}
  <script src="assets/site.js" defer></script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")


def build_notes(all_guides: list[dict], guide_search_texts: dict[str, str], manifest: dict) -> None:
    flagship_cards = []
    method_cards = []
    for g in all_guides:
        card = render_note_card(
            g,
            prefix="../",
            manifest=manifest,
            include_downloads=True,
            search_attr=guide_search_texts[g["slug"]],
        )
        if g["kind"] == "flagship":
            flagship_cards.append(card)
        else:
            method_cards.append(card)

    hero_cover = picture("explore-notes", "学习笔记目录封面", manifest, prefix="../", eager=True, sizes="(max-width:720px) 100vw, 460px")

    notes_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>学习笔记 · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="读一手资料，自己动手试过，再写下来。共 10 篇长篇教程与方法导读。">
{head_common("../")}
</head>
<body class="is-subpage">
  {page_header("../", active="notes")}

  <header class="reader-hero">
    <div class="container hero-split">
      <div>
        <nav class="breadcrumb" aria-label="面包屑导航">
          <a href="../index.html">首页</a>
          <span aria-hidden="true">/</span>
          <span>笔记</span>
        </nav>
        <h1>学习笔记</h1>
        <p class="reader-summary">读一手资料，自己动手试过，再写下来。共 10 篇长篇教程与方法导读。</p>
        <div class="hero-toc-chips" aria-label="本页目录">
          <span class="hero-toc-label">本页目录</span>
          <a class="toc-chip" href="#flagship">长篇教程（2）↓</a>
          <a class="toc-chip" href="#methods">方法导读（8）↓</a>
        </div>
      </div>
      <div class="hero-split-cover media">
        {hero_cover}
      </div>
    </div>
  </header>

  <main id="main" class="section section-cyber">
    <div class="container">
      <div id="resume-banner" class="resume-banner" role="region" aria-label="继续阅读">
        <div>
          <span>上次阅读进度：</span>
          <strong data-resume-label></strong>
        </div>
        <a class="btn btn-gold btn-sm" data-resume-link href="#">继续上次章节 →</a>
      </div>

      <div class="library-toolbar">
        <div class="filter-pills" role="group" aria-label="筛选笔记分类">
          <button type="button" class="filter-pill" data-guide-filter="all" aria-pressed="true">全部（10）</button>
          <button type="button" class="filter-pill" data-guide-filter="flagship" aria-pressed="false">长篇教程（2）</button>
          <button type="button" class="filter-pill" data-guide-filter="method" aria-pressed="false">方法导读（8）</button>
        </div>
        <div class="search-wrap">
          <input id="library-search" class="search-input" type="search" placeholder="搜索笔记、作者、关键词（按 / 聚焦）" aria-label="搜索学习笔记">
          <button type="button" id="library-search-clear" class="search-clear" aria-label="清空搜索">×</button>
        </div>
      </div>
      <p id="library-search-status" class="search-status" aria-live="polite"></p>

      <div id="flagship" class="flagship-grid">
        {"".join(flagship_cards)}
      </div>

      <div id="methods" class="guide-grid">
        {"".join(method_cards)}
      </div>

      <div id="library-empty" class="empty-state">
        <p>没有找到匹配的笔记。</p>
        <button type="button" id="library-reset" class="btn btn-cyber btn-sm">重置筛选条件</button>
      </div>
    </div>
  </main>

  {page_footer("../")}
  <script src="../assets/site.js" defer></script>
</body>
</html>
"""
    out = ROOT / "notes"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(notes_html, encoding="utf-8")


def build_lab(templates_list: list[dict], manifest: dict) -> None:
    template_cards = []
    for t in templates_list:
        template_cards.append(
            f"""<article class="template-card reveal">
  <span class="pill">模板 · Markdown</span>
  <h3><a href="../templates/{esc(t['slug'])}/">{esc(t["title"])}</a></h3>
  <p>{esc(t["summary"])}</p>
  <div class="template-actions">
    <a class="btn btn-outline-dark btn-sm" href="../templates/{esc(t['slug'])}/">预览 →</a>
    <a class="mini-dl" style="display:inline-flex;align-items:center;" href="../{esc(t['dl_md'])}" download>下载 .md ↓</a>
  </div>
</article>"""
        )

    stats = [
        {"label": "新建商品房销售面积", "num": "88,101", "unit": "万㎡", "change": "↓ 8.7%", "pct": "91.3%"},
        {"label": "新建商品房销售额", "num": "83,937", "unit": "亿元", "change": "↓ 12.6%", "pct": "87.4%"},
        {"label": "房地产开发投资", "num": "82,788", "unit": "亿元", "change": "↓ 17.2%", "pct": "82.8%"},
    ]
    stat_tiles = "".join(
        f"""<div class="stat-tile reveal">
  <span class="stat-label">{esc(s["label"])}</span>
  <div class="stat-value-row">
    <strong class="stat-num">{esc(s["num"])}</strong>
    <span class="stat-unit">{esc(s["unit"])}</span>
  </div>
  <span class="stat-badge">{esc(s["change"])}</span>
  <div class="stat-bar-track" aria-hidden="true"><i class="stat-bar-fill" style="width:{s['pct']}"></i></div>
</div>"""
        for s in stats
    )

    hero_cover = picture("explore-lab", "工具箱封面", manifest, prefix="../", eager=True, sizes="(max-width:720px) 100vw, 460px")
    lab_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>工具箱 · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="拿去就能用的模板、练习包和数据小样。">
{head_common("../")}
</head>
<body class="is-subpage">
  {page_header("../", active="lab")}

  <header class="reader-hero">
    <div class="container hero-split">
      <div>
        <nav class="breadcrumb" aria-label="面包屑导航">
          <a href="../index.html">首页</a>
          <span aria-hidden="true">/</span>
          <span>工具箱</span>
        </nav>
        <h1>工具箱</h1>
        <p class="reader-summary">拿去就能用的模板、练习包和数据小样。</p>
        <div class="hero-toc-chips" aria-label="本页目录">
          <span class="hero-toc-label">本页目录</span>
          <a class="toc-chip" href="#templates">创作模板（3）↓</a>
          <a class="toc-chip" href="#kits">练习包与 PDF ↓</a>
          <a class="toc-chip" href="#sample">全国数据小样 ↓</a>
        </div>
      </div>
      <div class="hero-split-cover media">
        {hero_cover}
      </div>
    </div>
  </header>

  <main id="main">
    <section id="templates" class="section section-paper">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">TEMPLATES</span>
            <h2>创作模板</h2>
          </div>
          <p class="section-desc">整理自日常工作流的三份检查清单，打开即可复制或下载原文件。</p>
        </div>
        <div class="template-grid">
          {"".join(template_cards)}
        </div>
      </div>
    </section>

    <section id="kits" class="section section-cyber">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">PRACTICE KITS</span>
            <h2>练习包与离线读本</h2>
          </div>
          <p class="section-desc">配套教程的离线材料，解压即可在本地跑通。</p>
        </div>

        <aside class="downloads-panel reveal" style="color:var(--ink);">
          <ul class="dl-list">
            <li class="dl-item">
              <div>
                <strong>Claude Code 练习包</strong>
                <small>配套代码与 12 页 PDF</small>
              </div>
              <div class="guide-extras">
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/claude-practice.zip" download>ZIP ↓</a>
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/claude-guide.pdf" download>PDF ↓</a>
              </div>
            </li>
            <li class="dl-item">
              <div>
                <strong>卡帕西 LLM 练习包</strong>
                <small>配套数据与 11 页 PDF</small>
              </div>
              <div class="guide-extras">
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/karpathy-practice.zip" download>ZIP ↓</a>
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/karpathy-guide.pdf" download>PDF ↓</a>
              </div>
            </li>
            <li class="dl-item">
              <div>
                <strong>蓝金图表模板</strong>
                <small>改一份数据，生成自己的动态图表</small>
              </div>
              <div class="guide-extras">
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/fbm-chart-kit.zip" download>ZIP ↓</a>
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/fbm-data.csv" download>CSV ↓</a>
              </div>
            </li>
            <li class="dl-item">
              <div>
                <strong>图表演示视频</strong>
                <small>12 秒 1080p 样片</small>
              </div>
              <div class="guide-extras">
                <a class="mini-dl" style="color:var(--navy-900);border-color:var(--line-strong);background:var(--surface);" href="../downloads/fbm-chart-demo.mp4" download>MP4 ↓</a>
              </div>
            </li>
          </ul>
        </aside>
      </div>
    </section>

    <section id="sample" class="section section-paper">
      <div class="container">
        <div class="section-head reveal">
          <div>
            <span class="section-num">DATA SAMPLE</span>
            <h2>数据小样 · 2025 全国房地产</h2>
          </div>
          <p class="section-desc">上方图表模板使用的公开数据样本，三项年度核心指标一目了然。</p>
        </div>

        <div class="stat-tiles">
          {stat_tiles}
        </div>
        <p class="stat-footnote">数据来源：<a href="https://www.stats.gov.cn/sj/zxfb/202601/t20260119_1962324.html" target="_blank" rel="noopener noreferrer">国家统计局（2026-01-19 发布）↗</a></p>
      </div>
    </section>
  </main>

  {page_footer("../")}
  <script src="../assets/site.js" defer></script>
</body>
</html>
"""
    out = ROOT / "lab"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(lab_html, encoding="utf-8")


def build_signal(signal_items: list[dict], picks_map: dict[str, str], feeds: list[dict], manifest: dict) -> None:
    capped = signal_items[:80]
    sources_seen: list[str] = []
    for it in capped:
        src = it.get("source", "")
        if src and src not in sources_seen:
            sources_seen.append(src)

    filter_pills = '<button type="button" class="filter-pill" data-signal-filter="all" aria-pressed="true">全部来源</button>'
    filter_pills += "".join(
        f'<button type="button" class="filter-pill" data-signal-filter="{esc(s)}" aria-pressed="false">{esc(s)}</button>'
        for s in sources_seen
    )

    by_date: dict[str, list[dict]] = defaultdict(list)
    for it in capped:
        by_date[it.get("date", "未知日期")].append(it)

    groups_html = []
    for d in sorted(by_date.keys(), reverse=True):
        rows = "".join(render_signal_row(it, picks_map, with_filter_attr=True) for it in by_date[d])
        groups_html.append(
            f'<div class="signal-group" data-signal-group>'
            f'<h3 class="signal-group-date">{esc(d)}</h3>'
            f'<ul class="signal-list">{rows}</ul>'
            f'</div>'
        )

    body_content = (
        "".join(groups_html)
        if groups_html
        else '<p style="color:var(--ink-muted);">暂无已收录条目，每日定时任务会自动抓取更新。</p>'
    )
    feed_names = " · ".join(esc(f["name"]) for f in feeds)

    hero_cover = picture("explore-signal", "AI 精选信源封面", manifest, prefix="../", eager=True, sizes="(max-width:720px) 100vw, 460px")
    signal_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>精选 · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="每天自动收集 AI 领域一手信源的新文章。只放标题和原文链接，请去原站阅读。">
{head_common("../")}
</head>
<body class="is-subpage">
  {page_header("../", active="signal")}

  <header class="reader-hero">
    <div class="container hero-split">
      <div>
        <nav class="breadcrumb" aria-label="面包屑导航">
          <a href="../index.html">首页</a>
          <span aria-hidden="true">/</span>
          <span>精选</span>
        </nav>
        <h1>精选</h1>
        <p class="reader-summary">每天自动收集 AI 领域一手信源的新文章。只放标题和原文链接，请去原站阅读。</p>
        <div class="hero-toc-chips" aria-label="本页目录">
          <span class="hero-toc-label">本页目录</span>
          <a class="toc-chip" href="#latest">按日期归档（{len(capped)} 条）↓</a>
          <a class="toc-chip" href="#sources">跟踪信源（{len(feeds)} 个）↓</a>
        </div>
      </div>
      <div class="hero-split-cover media">
        {hero_cover}
      </div>
    </div>
  </header>

  <main id="main" class="section section-paper">
    <div id="latest" class="container">
      <div class="library-toolbar">
        <div class="filter-pills" role="group" aria-label="按信源筛选">
          {filter_pills}
        </div>
      </div>

      {body_content}

      <p id="sources" class="stat-footnote" style="margin-top:32px;">持续跟踪的一手信源：{feed_names}</p>
    </div>
  </main>

  {page_footer("../")}
  <script src="../assets/site.js" defer></script>
</body>
</html>
"""
    out = ROOT / "signal"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(signal_html, encoding="utf-8")


def build_about() -> None:
    about_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>关于 · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="小镇蒸馏家（TownDistill）是一个 AI 实践者的工作室。">
{head_common("../")}
</head>
<body class="is-subpage">
  {page_header("../", active="about")}

  <header class="reader-hero">
    <div class="container">
      <nav class="breadcrumb" aria-label="面包屑导航">
        <a href="../index.html">首页</a>
        <span aria-hidden="true">/</span>
        <span>关于</span>
      </nav>
      <h1>关于小镇蒸馏家</h1>
    </div>
  </header>

  <main id="main" class="section section-paper">
    <div class="container" style="max-width:880px;">
      <article class="article-body">
        <div class="about-hero">
          <img class="about-avatar" src="../assets/avatar-glass.jpg" alt="小镇蒸馏家头像" width="160" height="160">
          <div class="prose">
            <p>小镇蒸馏家（TownDistill）是一个 AI 实践者的工作室。</p>
            <p>我关心三件事：用 AI 做真实可用的工具，用数据把楼市讲清楚，用视频讲好商业人物的故事。</p>
            <p>这个网站是我的公开笔记本：作品、学习笔记和每日精选都会持续更新。</p>
          </div>
        </div>

        <div class="hero-motto-box" style="background:var(--paper);border-left-color:var(--gold-500);">
          <p class="hero-motto-cn" style="color:var(--navy-900);">不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代</p>
          <p class="hero-motto-en" style="color:var(--gold-600);">Keep Exploring · Keep Learning · Keep Innovating · Keep Optimizing · Keep Iterating</p>
        </div>

        <section class="related-box">
          <h3>在这里找到我</h3>
          <div class="related-grid">
            <a class="related-card" href="https://github.com/Towndistill" target="_blank" rel="noopener noreferrer">
              <strong>GitHub 主页 ↗</strong>
              <span>github.com/Towndistill</span>
            </a>
            <a class="related-card" href="https://fbmquant.com/agents" target="_blank" rel="noopener noreferrer">
              <strong>FBMQuant Global MCP ↗</strong>
              <span>fbmquant.com · 美/新/英 195 市场</span>
            </a>
            <a class="related-card" href="https://github.com/Towndistill/fbmquant-global-mcp" target="_blank" rel="noopener noreferrer">
              <strong>fbmquant-global-mcp 仓库 ↗</strong>
              <span>Hosted Remote MCP &amp; stdio 桥接</span>
            </a>
            <a class="related-card" href="https://www.fbmquant.cn" target="_blank" rel="noopener noreferrer">
              <strong>FBMQuant 楼市量化（中文）↗</strong>
              <span>www.fbmquant.cn</span>
            </a>
            <a class="related-card" href="https://github.com/Towndistill/fbmquant-cli" target="_blank" rel="noopener noreferrer">
              <strong>fbmquant-cli 仓库 ↗</strong>
              <span>中国楼市 CLI &amp; MCP 客户端</span>
            </a>
          </div>
        </section>
      </article>
    </div>
  </main>

  {page_footer("../")}
  <script src="../assets/site.js" defer></script>
</body>
</html>
"""
    out = ROOT / "about"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(about_html, encoding="utf-8")


def build_guides(all_guides: list[dict], id_to_target: dict[str, tuple[str, str]], manifest: dict) -> list[str]:
    urls: list[str] = []
    for g in all_guides:
        md_text = g["md_path"].read_text(encoding="utf-8")
        body_html, toc = render_markdown(md_text, g["slug"])
        badge_label = "长篇教程" if g["kind"] == "flagship" else "方法导读"
        short_title = g["title"].split("：")[0]

        toc_items = "".join(f'<li><a href="#{sid}">{esc(t)}</a></li>' for sid, t in toc)
        dl_buttons = "".join(
            f'<a class="btn btn-gold btn-sm" href="../../{esc(d["href"])}" download>{esc(d["label"])} ↓</a>'
            for d in g.get("downloads", [])
        )
        dl_buttons += f'<a class="btn btn-outline-light btn-sm" href="../../{esc(g["dl_md"])}" download>下载 Markdown ↓</a>'

        sources_html = ""
        if g.get("sources"):
            s_lis = [
                f'<li><a href="{esc(src["url"])}" target="_blank" rel="noopener noreferrer">{esc(src["title"])} ↗</a>'
                f' <span class="pill">{esc(src.get("kind", "公开来源"))}</span>'
                f'<small>{esc(src.get("reuse_note", ""))}</small></li>'
                for src in g["sources"]
            ]
            sources_html = (
                '<section class="sources-box">'
                '<h3>原文出处</h3>'
                f'<ul class="source-list">{"".join(s_lis)}</ul>'
                '</section>'
            )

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
        related_html = (
            '<section class="related-box">'
            '<h3>接着读</h3>'
            f'<div class="related-grid">{"".join(rel_cards)}</div>'
            '</section>'
            if rel_cards
            else ""
        )

        cover_stem = f"note-{g['slug']}"
        use_stem = cover_stem if cover_stem in manifest else "explore-notes"
        cover_html = picture(
            use_stem,
            g["title"],
            manifest,
            prefix="../../",
            eager=True,
            sizes="(max-width:720px) 100vw, 480px",
            vt_name=f"cover-{g['slug']}",
        )
        preload_tag = f'  <link rel="preload" as="image" href="../../assets/img/{use_stem}-1200.webp" fetchpriority="high">\n'

        guide_page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{esc(g["title"])} · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="{esc(g["summary"])}">
{head_common("../../", extra=preload_tag)}
</head>
<body class="is-subpage">
  {page_header("../../", active="notes")}
  <div class="read-progress" aria-hidden="true"><div class="read-progress-bar"></div></div>

  <header class="reader-hero">
    <div class="container hero-split">
      <div>
        <nav class="breadcrumb" aria-label="面包屑导航">
          <a href="../../index.html">首页</a>
          <span aria-hidden="true">/</span>
          <a href="../../notes/">笔记</a>
          <span aria-hidden="true">/</span>
          <span>{esc(short_title)}</span>
        </nav>
        <span class="pill pill-cyan" style="margin-bottom:12px;">{badge_label}</span>
        <h1>{esc(g["title"])}</h1>
        <p class="reader-summary">{esc(g["summary"])}</p>
        <div class="reader-meta-row">
          <span>来源：{esc(g.get("source_author", "TownDistill"))}</span>
        </div>
        <div class="reader-actions">
          {dl_buttons}
          <a class="btn btn-outline-light btn-sm" href="../../notes/">← 全部笔记</a>
        </div>
      </div>
      <div class="hero-split-cover media">
        {cover_html}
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
        <strong>一句话总结</strong>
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
        urls.append(f"{SITE_URL}/guides/{g['slug']}/")
    return urls


def build_templates(templates_list: list[dict], id_to_target: dict[str, tuple[str, str]]) -> list[str]:
    urls: list[str] = []
    for t in templates_list:
        raw_md = t["md_path"].read_text(encoding="utf-8")
        body_html, _ = render_markdown(raw_md, f"tpl-{t['slug']}")
        companion = id_to_target.get(t.get("guide", ""))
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
  <title>{esc(t["title"])} · 模板 · 小镇蒸馏家</title>
  <meta name="description" content="{esc(t["summary"])}">
{head_common("../../")}
</head>
<body class="is-subpage">
  {page_header("../../", active="lab")}
  <header class="reader-hero">
    <div class="container">
      <nav class="breadcrumb" aria-label="面包屑导航">
        <a href="../../index.html">首页</a>
        <span aria-hidden="true">/</span>
        <a href="../../lab/">工具箱</a>
        <span aria-hidden="true">/</span>
        <span>{esc(t["title"])}</span>
      </nav>
      <h1>{esc(t["title"])}</h1>
      <p class="reader-summary">{esc(t["summary"])}</p>
      <div class="reader-actions">
        <button type="button" class="btn btn-gold btn-sm" data-copy-raw="raw-template-md">一键复制 Markdown</button>
        <a class="btn btn-outline-light btn-sm" href="../../{esc(t["dl_md"])}" download>下载 .md 文件 ↓</a>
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
          <span>Markdown 原文（{esc(t["file"])}）</span>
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
        tdir = ROOT / "templates" / t["slug"]
        tdir.mkdir(parents=True, exist_ok=True)
        (tdir / "index.html").write_text(tpl_page, encoding="utf-8")
        urls.append(f"{SITE_URL}/templates/{t['slug']}/")
    return urls


def build_releases(releases_list: list[dict], manifest: dict) -> None:
    platform_labels = {
        "douyin": "抖音",
        "wechat_channels": "视频号",
        "wechat_mp": "公众号",
        "bilibili": "B站",
        "xiaohongshu": "小红书",
        "youtube": "YouTube",
        "x": "X",
    }
    channels_info = [
        ("wechat_channels", "视频号", "已开启", "楼市数据复盘与深度解读短视频"),
        ("douyin", "抖音", "已开启", "高频图表解读与城市成交观察"),
        ("wechat_mp", "公众号", "已开启", "FBMQuant 深度长文研报与图文归档"),
        ("bilibili", "B站", "筹备中", "长视频完整拆解与方法论合集"),
        ("xiaohongshu", "小红书", "筹备中", "图文精简卡片与城市要点清单"),
        ("youtube", "YouTube", "筹备中", "全球楼市量化与跨国案例视频"),
        ("x", "X", "筹备中", "英文版图表快讯与开源更新"),
    ]

    seen_platforms: list[str] = []
    release_cards: list[str] = []
    for item in releases_list:
        slug = item.get("slug") or item.get("id", "")
        links = item.get("links") or []
        plats = [lk.get("platform", "") for lk in links if lk.get("platform")]
        for pl in plats:
            if pl not in seen_platforms:
                seen_platforms.append(pl)
        dp = item.get("dataPeriod") or {}
        period_str = f"{dp.get('from', '')} ~ {dp.get('to', '')}".strip(" ~")
        pub_date = (item.get("publishedAt") or "")[:10]
        report_no = item.get("reportNo") or ""
        no_badge = f'<span class="pill pill-gold">第 {esc(report_no)} 期</span>' if report_no else '<span class="pill pill-cyan">公开归档</span>'
        meta_parts = [p for p in (f"数据期 {period_str}" if period_str else "", f"发布 {pub_date}" if pub_date else "") if p]
        meta_str = " · ".join(meta_parts)
        link_btns = "".join(
            f'<a class="release-plat-link" href="{esc(lk["url"])}" target="_blank" rel="noopener noreferrer">'
            f'{esc(lk.get("label") or platform_labels.get(lk.get("platform", ""), lk.get("platform", "")))} ↗</a>'
            for lk in links
            if lk.get("url")
        )
        cta_btn = (
            f'<a class="btn btn-gold btn-sm" href="{esc(item["ctaUrl"])}" target="_blank" rel="noopener noreferrer">'
            f'{esc(item.get("ctaLabel") or "查看 FBMQuant 实时数据 ↗")}</a>'
            if item.get("ctaUrl")
            else ""
        )
        release_cards.append(
            f"""<article id="{esc(slug)}" class="release-card reveal" data-release-card data-platforms="{esc(','.join(plats))}">
  <div class="release-head">
    {no_badge}
    <span class="release-meta">{esc(meta_str)}</span>
  </div>
  <h3>{esc(item.get("title", ""))}</h3>
  <p class="release-summary">{esc(item.get("summary", ""))}</p>
  <div class="release-foot">
    <div class="release-links">{link_btns}</div>
    {cta_btn}
  </div>
</article>"""
        )

    if release_cards:
        filter_btns = '<button type="button" class="filter-pill" data-release-filter="all" aria-pressed="true">全部平台</button>'
        filter_btns += "".join(
            f'<button type="button" class="filter-pill" data-release-filter="{esc(pl)}" aria-pressed="false">{esc(platform_labels.get(pl, pl))}</button>'
            for pl in seen_platforms
        )
        archive_body = (
            f'<div class="library-toolbar"><div class="filter-pills" role="group" aria-label="按发布平台筛选">{filter_btns}</div></div>'
            f'<div class="release-grid">{"".join(release_cards)}</div>'
        )
    else:
        archive_body = """<div class="release-empty reveal">
  <span class="pill pill-gold">持续归档中</span>
  <h3>首批公开研报与视频链接即将上架</h3>
  <p>每期内容在视频号、抖音或公众号正式发布后，都会连同白箱结论摘要与数据回溯入口一并收录到这里，方便检索、复盘与跨平台跳转。</p>
  <div class="hero-actions" style="margin-top:20px;">
    <a class="btn btn-gold btn-sm" href="https://www.fbmquant.cn/?utm_source=towndistill&amp;utm_medium=releases&amp;utm_campaign=archive_home" target="_blank" rel="noopener noreferrer">访问 FBMQuant 中文站 ↗</a>
    <a class="btn btn-cyber btn-sm" href="https://fbmquant.com/?utm_source=towndistill&amp;utm_medium=releases&amp;utm_campaign=archive_home" target="_blank" rel="noopener noreferrer">访问 FBMQuant 全球站 ↗</a>
    <a class="btn btn-outline-light btn-sm" href="../notes/">先读学习笔记 →</a>
  </div>
</div>"""

    channel_cards = "".join(
        f"""<div class="channel-card reveal">
  <div class="channel-top">
    <strong>{esc(name)}</strong>
    <span class="pill {'pill-cyan' if st == '已开启' else ''}">{esc(st)}</span>
  </div>
  <p>{esc(desc)}</p>
</div>"""
        for _, name, st, desc in channels_info
    )

    hero_cover = picture("explore-works", "发布档案封面", manifest, prefix="../", eager=True, sizes="(max-width:720px) 100vw, 460px")
    releases_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>发布档案 · 研报与视频 · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="追踪小镇蒸馏家与 FBMQuant 每一期公开研报与视频的多平台发布链接及实时数据入口。">
{head_common("../")}
</head>
<body class="is-subpage">
  {page_header("../", active="releases")}

  <header class="reader-hero">
    <div class="container hero-split">
      <div>
        <nav class="breadcrumb" aria-label="面包屑导航">
          <a href="../index.html">首页</a>
          <span aria-hidden="true">/</span>
          <span>发布档案</span>
        </nav>
        <h1>发布档案 · 研报与视频</h1>
        <p class="reader-summary">每一期已公开发布的研报解读与视频链接都归档在这里，方便按平台回溯与直达实时数据。</p>
        <div class="hero-toc-chips" aria-label="本页目录">
          <span class="hero-toc-label">本页目录</span>
          <a class="toc-chip" href="#archive">已发布归档（{len(releases_list)}）↓</a>
          <a class="toc-chip" href="#channels">分发频道矩阵 ↓</a>
        </div>
      </div>
      <div class="hero-split-cover media">
        {hero_cover}
      </div>
    </div>
  </header>

  <main id="main">
    <section id="archive" class="section section-cyber">
      <div class="container">
        <div class="chapter-intro">
          <div>
            <span class="section-num">RELEASES · 公开归档</span>
            <h2 class="chapter-title">研报与视频发布追踪</h2>
          </div>
          <p class="section-desc">保留每期公开作品的各平台直达链接与数据查询入口，支持长期回溯与引用。</p>
        </div>
        {archive_body}
      </div>
    </section>

    <section id="channels" class="section section-paper">
      <div class="container">
        <div class="chapter-intro">
          <div>
            <span class="section-num">CHANNELS · 分发阵地</span>
            <h2 class="chapter-title">多平台内容分发矩阵</h2>
          </div>
          <p class="section-desc">同一份数据研究，按不同平台的阅读与观看习惯分别呈现，并统一回流到官网与数据站。</p>
        </div>
        <div class="channel-grid">
          {channel_cards}
        </div>
      </div>
    </section>
  </main>

  {page_footer("../")}
  <script src="../assets/site.js" defer></script>
</body>
</html>
"""
    out = ROOT / "releases"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(releases_html, encoding="utf-8")


def build_feed(all_guides: list[dict], releases_list: list[dict] | None = None) -> None:
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    release_entries = "".join(
        f"""  <entry>
    <id>{SITE_URL}/releases/#{esc(r.get("slug") or r.get("id", ""))}</id>
    <title>{esc(r.get("title", ""))}</title>
    <link href="{SITE_URL}/releases/#{esc(r.get("slug") or r.get("id", ""))}"/>
    <updated>{esc(r.get("publishedAt") or updated)}</updated>
    <summary>{esc(r.get("summary", ""))}</summary>
  </entry>
"""
        for r in (releases_list or [])
    )
    entries = release_entries + "".join(
        f"""  <entry>
    <id>{SITE_URL}/guides/{esc(g["slug"])}/</id>
    <title>{esc(g["title"])}</title>
    <link href="{SITE_URL}/guides/{esc(g["slug"])}/"/>
    <updated>{updated}</updated>
    <summary>{esc(g["summary"])}</summary>
  </entry>
"""
        for g in all_guides
    )
    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>小镇蒸馏家 · TownDistill</title>
  <subtitle>{esc(SITE_DESC)}</subtitle>
  <link href="{SITE_URL}/feed.xml" rel="self"/>
  <link href="{SITE_URL}/"/>
  <id>{SITE_URL}/</id>
  <updated>{updated}</updated>
{entries}</feed>
"""
    (ROOT / "feed.xml").write_text(xml, encoding="utf-8")


def build_404() -> None:
    html_404 = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>页面未找到 · 小镇蒸馏家 TownDistill</title>
  <meta name="description" content="页面不存在或已移动，请返回小镇蒸馏家首页或目录。">
{head_common("/")}
</head>
<body class="is-subpage">
  {page_header("/")}
  <main id="main" class="section section-cyber" style="min-height:60vh;display:flex;align-items:center;">
    <div class="container" style="text-align:center;max-width:620px;">
      <span class="section-num">404 · NOT FOUND</span>
      <h1 class="chapter-title" style="margin:12px 0 18px;">这个页面去了别的小镇</h1>
      <p style="color:var(--ink-light-muted);margin:0 0 28px;">链接可能已经更新或输入有误，你可以从下面几个常用入口重新出发。</p>
      <div class="hero-actions" style="justify-content:center;">
        <a class="btn btn-gold" href="/index.html">回到首页 →</a>
        <a class="btn btn-cyber" href="/notes/">全部笔记</a>
        <a class="btn btn-outline-light" href="/signal/">AI 精选</a>
        <a class="btn btn-outline-light" href="/lab/">工具箱</a>
      </div>
    </div>
  </main>
  {page_footer("/")}
  <script src="/assets/site.js" defer></script>
</body>
</html>
"""
    (ROOT / "404.html").write_text(html_404, encoding="utf-8")


def build() -> None:
    manifest_path = ROOT / "assets" / "img" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    works_list = json.loads((CONTENT_DIR / "works.json").read_text(encoding="utf-8"))
    sections_list = json.loads((CONTENT_DIR / "sections.json").read_text(encoding="utf-8"))
    method_guides_raw = json.loads((CONTENT_DIR / "method-guides.json").read_text(encoding="utf-8"))
    templates_raw = json.loads((CONTENT_DIR / "creator-templates.json").read_text(encoding="utf-8"))
    feeds = json.loads((CONTENT_DIR / "signal-feeds.json").read_text(encoding="utf-8"))

    signal_path = CONTENT_DIR / "signal.json"
    signal_items = json.loads(signal_path.read_text(encoding="utf-8")) if signal_path.exists() else []
    picks_path = CONTENT_DIR / "signal-picks.json"
    picks_raw = json.loads(picks_path.read_text(encoding="utf-8")) if picks_path.exists() else []
    picks_map = {p["link"]: p.get("note", "") for p in picks_raw if isinstance(p, dict) and p.get("link")}
    releases_path = CONTENT_DIR / "releases.json"
    releases_list = json.loads(releases_path.read_text(encoding="utf-8")) if releases_path.exists() else []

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
        g["downloads"] = []
        g["md_path"] = CONTENT_DIR / "tutorials" / item["file"]
        g["dl_md"] = f"downloads/guides/{item['file']}"
        all_guides.append(g)

    templates_list: list[dict] = []
    for t in templates_raw:
        slug = t["id"].replace("template-", "")
        t_item = dict(t)
        t_item["slug"] = slug
        t_item["md_path"] = CONTENT_DIR / "templates" / t["file"]
        t_item["dl_md"] = f"downloads/templates/{t['file']}"
        templates_list.append(t_item)

    id_to_target: dict[str, tuple[str, str]] = {
        "work-325f37162da0": ("lab/", "2025 全国房地产数据小样与图表模板"),
        "work-900c2fde2804": ("templates/rough-cut/", "口播粗剪清单模板"),
    }
    for g in all_guides:
        id_to_target[g["id"]] = (f"guides/{g['slug']}/", g["title"])

    guide_search_texts: dict[str, str] = {}
    for g in all_guides:
        md_text = g["md_path"].read_text(encoding="utf-8")
        _, toc = render_markdown(md_text, g["slug"])
        guide_search_texts[g["slug"]] = " ".join([
            g["title"],
            g["summary"],
            g.get("source_author", ""),
            g.get("takeaway", ""),
            " ".join(t for _, t in toc),
        ])

    build_home(all_guides, signal_items, picks_map, works_list, sections_list, manifest)
    build_notes(all_guides, guide_search_texts, manifest)
    build_lab(templates_list, manifest)
    build_signal(signal_items, picks_map, feeds, manifest)
    build_releases(releases_list, manifest)
    build_about()
    guide_urls = build_guides(all_guides, id_to_target, manifest)
    template_urls = build_templates(templates_list, id_to_target)
    build_feed(all_guides, releases_list)
    build_404()

    sitemap_urls = [
        f"{SITE_URL}/",
        f"{SITE_URL}/releases/",
        f"{SITE_URL}/notes/",
        f"{SITE_URL}/lab/",
        f"{SITE_URL}/signal/",
        f"{SITE_URL}/about/",
    ] + guide_urls + template_urls

    urls_xml = "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in sitemap_urls)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls_xml}\n</urlset>\n',
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )

    print(
        f"Built TownDistill v4: home + releases({len(releases_list)}) + notes + lab + signal({len(signal_items)}) + about "
        f"+ {len(guide_urls)} guides + {len(template_urls)} templates + feed.xml + 404.html."
    )


if __name__ == "__main__":
    build()
