# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目简介

BVAnalysis 是一个基于 Flask 的轻量级 web 应用，用于解析 Bilibili 视频 BV 号并 302 重定向到视频直链。Bilibili API 用法参考自 https://github.com/SocialSisterYi/bilibili-API-collect/

提供两个使用入口：
1. **Web 界面** (`/`) — 粘贴链接/BV 号，识别分 P 与合集，按需逐条解析直链并复制（复制按钮三态）。
2. **直接重定向** (`/<BV号>?p=N`) — 老路由，仍保留，直接 302 到 CDN 直链。

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务（监听 0.0.0.0:5000，无 reload/调试模式）
python app.py
```

仓库内没有测试、lint 或构建配置。

## 架构

```
浏览器 ──► app.py ──► function.py ──► wbi.py ──► Bilibili API
            │
            ├── /                → templates/index.html (+ static/)
            ├── /api/parse       → 视频元信息 + 分 P + 合集 (JSON)
            ├── /api/url         → 单个视频直链 (JSON)
            ├── /<BV>            → 302 重定向 (老接口)
            └── /submit          → 老首页表单中转
```

- **`app.py`** — Flask 入口。`extract_bv()` 用 `BV[a-zA-Z0-9]{10}` 正则从任意文本（裸 BV 号、完整 b 站 URL）中抽取 BV，并校验长度=12、字母数字合法。`/api/parse` 调 `function.getVideoView()` 拿一次 `x/web-interface/wbi/view`，把响应里的 `pages`（分 P）和 `ugc_season.sections[].episodes[]`（合集）扁平化后回传。`/api/url` 走老的 `BiliAnalysis()` + `ChangeBiliCDN()`。`normalize_pic()` 把封面 URL 强制升级到 https，避免混合内容。
- **`function.py`** — Bilibili API 封装层。`MyRequest()` 是统一出口，所有参数都先过 `wbi.getURL()` 做 WBI 签名再发起请求。`BiliAnalysis()` 的两步调用很关键：先 `getCid()`（`x/player/pagelist`）拿到分 P 列表，再 `getVideoInfo()`（`x/player/playurl`）拿直链。`p` 参数越界时静默回退到第 1P。`ChangeBiliCDN()` 在 cos / ali / 08c 三个镜像间随机替换 `netloc` 来分摊带宽。`getVideoView()` 是新加的：调 `x/web-interface/wbi/view` 一次性拿到标题、封面、UP 主、分 P、合集（`ugc_season`）。
- **`wbi.py`** — B 站 WBI 签名实现，**直接复制自上游文档，不要自行修改算法**。每次 `getURL()` 都会调 `getWbiKeys()` 拉取最新的 `img_key` / `sub_key`（即每个签名请求都附带一次 `x/web-interface/nav` 调用，没有缓存）。
- **`templates/index.html`** + **`static/style.css`** + **`static/app.js`** — 前端。深色玻璃质感单页。
  - 主输入框 → 调 `/api/parse` → 渲染元信息卡 + 分 P 列表 + 合集列表
  - 每条目独立"解析+复制"按钮，**首次点击才会调 `/api/url` 解析直链**（避免一次给 B 站打几十个请求），解析后 URL 缓存在 `item.dataset.url`，再次点击仅复制
  - 复制按钮三态：未复制 → 刚复制(2.2s 绿色) → 之前复制过(琥珀色)，"之前复制过"用 `localStorage` 持久化，key 为 `bvid:p`
- **`data.json`** — 仅存放 `SESSDATA`（B 站登录 cookie）。`getSessionData()` 失败时返回 `None`，下游照常以未登录态请求；不要让缺失或损坏的 `data.json` 抛异常中断流程。

## 修改时的注意点

- 视频直链请求参数 (`qn=120`、`fnval=CalOR(1,128)`、`platform=html5`、`fourk=1` 等) 是为了拿到可直接 302 重定向的 `durl[0].url`；改 `platform` 或 `fnval` 通常会让响应结构从 `durl` 变成 `dash`，下游索引会崩。
- `function.py` 里很多 API 响应直接按 `data['data'][...]` 取值，没有错误检查 —— 这是有意的最小实现，不要在不必要处加 try/except 把错误吞掉。新加的 `/api/parse` 在边界处统一判 `code != 0` 并回 502。
- 路由参数 `p`（分 P 序号）对外是 1-based，内部 `BiliAnalysis()` 立刻 `p-=1` 转成 0-based 索引。前端 `data-page` 也按 1-based 存。
- 老路由 `/<param>` 与 `/submit` 仍保留以兼容外部链接；新功能放在 `/api/*`，前端只走 `/api/*`。
- 封面图来自 `i0.hdslb.com`，有 Referer 防盗链。`<img>` 上必须保留 `referrerpolicy="no-referrer"`，否则会 403。
