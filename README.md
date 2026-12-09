# TownDistill · 小镇蒸馏家个人官网 (`towndistill.github.io`)

**Ideas distilled. Tools built.**  
不断探索 · 不断学习 · 不断创新 · 不断优化 · 不断迭代

## 本地构建

本站点采用纯 Python 3 标准库静态生成（零第三方依赖），生成产物直接位于仓库根目录供 GitHub Pages / Cloudflare Pages 托管：

```bash
python3 build.py
python3 -m http.server 8765 --bind 127.0.0.1
```

## 目录说明

- `index.html`：品牌首页、开源主打 `fbmquant-cli`、三品牌矩阵、10 篇方法书架与互动数据工具箱
- `guides/<slug>/index.html`：10 篇已核验实践教程与方法导读的独立阅读页（含章节目录、阅读进度记忆与原始出处）
- `templates/<slug>/index.html`：3 份原创创作检查表模板（支持一键复制 Markdown 与原文件下载）
- `downloads/`：离线练习代码包 ZIP、离线 PDF、蓝金动态图表模板包与数据文件
- `src/content/`：公开教程与模板 Markdown / JSON 源数据
- `build.py`：静态站点生成器
