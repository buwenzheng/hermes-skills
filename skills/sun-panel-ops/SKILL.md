---
name: sun-panel-ops
description: "Manage the NAS sun-panel nav board (cards/groups) via MCP."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [sun-panel, navigation, mcp, nas, docker]
    related_skills: [nas-docker-ops, mihomo-ops]
---

# sun-panel Ops（NAS 导航面板，走 MCP）

## When to Use

阿政说「给导航面板加个卡片 / 改个链接 / 删卡片 / 加分组 / 面板上那个 XX 图标换一下 / 看面板上有哪些卡片 / 面板里启停容器 / NAS 系统状态」时用本 skill。

自维护实例：`ghcr.io/buwenzheng/sun-panel:latest`，监听 `http://192.168.9.100:13002`（NAS `/vol3/1000/Docker/sun-panel`，SQLite，单管理员账号 `meeseeksnav`）。代码在 `~/projects/sun-panel`，`main` 分支，**已与上游冻结**（v1.7.0-beta25-03-20，最后开源版）。

## 走 MCP，不要 SSH

已注册 Hermes MCP server **`sunpanel`**（`http://192.168.9.100:13002/mcp`，Bearer token `${SUN_PANEL_MCP_TOKEN}`，注入自 `~/.hermes/.env`，**别把 token 打印出来**）。工具名 `mcp__sunpanel__<tool>`，以当前会话工具列表为准。

没有 MCP 工具时（配置没加载）：先看 `~/.hermes/config.yaml` 有没有 `mcp_servers.sunpanel`，必要时重启 gateway。

## 工具速查（11 个）

读：
- `panel_list_groups` — 分组 + 每组的卡片数
- `panel_list_items {group_id | group | keyword}` — 卡片列表
- `panel_system_status` — CPU/内存/磁盘
- `docker_list_containers {all}` — 容器列表（含端口）

写：
- `panel_add_item {title, url, group_id|group, ...}` — 加卡片
- `panel_update_item {id, ...}` — 改卡片（只改传入字段）
- `panel_delete_item {id}`
- `panel_create_group {title, icon, sort}`
- `panel_update_group {id, ...}`
- `panel_delete_group {id, force}` — 组里有卡片时要 `force: true`
- `docker_container_action {container, action: start|stop|restart}`

## 常见套路

### 加一张普通链接卡片

```
panel_list_groups {}                                  # 拿 group_id
panel_add_item {title: "xxx", url: "http://192.168.9.100:xxxx", group_id: 3, icon: "mdi:xxx"}
```
- `icon`：`http(s)://` 图片地址 → itemType 2；`前缀:名字`（iconify，如 `mdi:home`）→ itemType 3；`icon_text` 给一个字 → itemType 1。
- `card_type`：1 普通（默认）/ 2 docker 卡片（配 `expand_param.containerName`）/ 3 内置应用（配 `expand_param.systemAppName`，如 `DockerManage`）。
- `open_method`：1 当前页 / 2 新标签（默认）/ 3 iframe 弹窗。
- 新卡片默认 `sort: 9999` 排在最后；要指定顺序就传 `sort`。

### 改卡片

先 `panel_list_items {keyword: "..."}` 拿 id，再 `panel_update_item {id, url: "..."}`。只传要改的字段；`expand_param` 是浅合并。

### 面板上看卡片 / 分组

`panel_list_groups {}` → `panel_list_items {group: "Media"}`（`group` 可传组标题或 only_name）。要按 url/title 搜就 `keyword`。

### 启停容器

```
docker_list_containers {}
docker_container_action {container: "transmission", action: "restart"}
```
容器名或 id 前缀都行；`action` 只有 start/stop/restart。

### 系统状态

`panel_system_status {}` 返回 cpu.usageAvgPct / memory / disks（单位 MB，注意是容器看到的挂载点）。

## 维护 / 部署

- 代码：`~/projects/sun-panel`（`main`，无 upstream remote）；改了之后 `git push` → GitHub Actions `fork-docker` 自动构建 `ghcr.io/buwenzheng/sun-panel:latest`（amd64 only，pnpm@9 已 pin 在 Dockerfile）。
- 前端构建：`npx -y pnpm@9 install && npx -y pnpm@9 run build`；Go 构建：`cd service && go build ./...`（本地要先生成 `assets/bindata.go`：`go-bindata-assetfs -o=assets/bindata.go -pkg=assets assets/...`）。
- 本地试跑：把 `dist/` 当 `web/`、拷一份 NAS 的 `conf/`，`SUN_PANEL_MCP_TOKEN=xxx ./sun-panel`，curl `POST /mcp` 验。
- NAS 部署（compose 在 `/vol3/1000/Docker/sun-panel/docker-compose.yml`）：
  1. `image: ghcr.io/buwenzheng/sun-panel:latest`
  2. `environment:` 加 `SUN_PANEL_MCP_TOKEN=<token>`（token 同时写进 Mac/NAS `~/.hermes/.env`）
  3. `docker compose pull && docker compose up -d`（要 meeseeks 的 sudo）
  4. 验证：`curl -s -o /dev/null -w "%{http_code}" http://192.168.9.100:13002/` = 200；`POST /mcp` initialize 带 Bearer 应返回 200，不带应 401。
- 这个 fork 砍掉了：PRO 授权（不再 ping auth.sun-panel.top）、版本检查（不再联网查新版）、MySQL/Redis/queue、多语言只剩 zh-CN/en-US、前端 ProTag/ProAuthOverlay/ProAuth 应用。

## 坑

- 上游 v1.8/v2.x 是**闭源**的（只有二进制/镜像，源码停在 v1.7.0-beta25-03-20）。**不要**再往上游 rebase/pull，也不要试图套 v2 的数据结构——本实例的 `database.db` 是 v1 schema。
- 手工改 NAS 的 `database.db` 前先停容器；能用 MCP 就先用 MCP。
- `panel_update_item` 的 `icon`/`icon_text` 不传时会保留原图标（读的是 `icon_json`），别被返回里空的 `src` 吓到。
- 删除组需要 `force: true` 才会连带删卡片；最后一个组删不掉（和 UI 一致）。
- `panel_system_status` 的磁盘是**容器内**看到的挂载点（`/os1`… 是映射进来的），宿主机视角看 NAS 监控更准。
