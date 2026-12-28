---
name: mihomo-ops
description: "Switch NAS mihomo nodes or update its config via MCP."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [mihomo, clash, proxy, mcp, nas]
    related_skills: [nas-docker-ops]
---

# mihomo Ops（NAS 代理核心，走 MCP）

## When to Use

阿政说「换节点 / 切代理 / 测延迟 / 更新订阅 / 刷新订阅 / 看规则 / 看连接 / 切全局或规则模式 / mihomo 状态」时用本 skill。操作 NAS（192.168.9.100）上自维护的 mihomo：`ghcr.io/buwenzheng/mihomo`（fork 自 MetaCubeX/mihomo，`fork` 分支）。

不需要 SSH，不需要 curl：所有操作走已注册的 Hermes MCP server **`mihomo`**（工具名 `mcp__mihomo__<tool>` 或对应前缀；以当前会话工具列表为准）。认证是 external-controller 的 Bearer secret，由 Hermes 配置注入，**不要把 secret 打印到聊天或日志**。

## 常用套路

### 换节点（最常见）

1. `list_proxies {}` 拿所有 group 的 `now`（当前选中）。
2. `list_proxies {group: "<组名>"}` 看成员和最后一次 `delay`（alive = delay>0）。
3. 候选太多时抽查：`test_delay {name: "<成员名>"}`（默认 5s 超时，别一次测几十个）。
4. 切换：`select_proxy {group, name}`（会写 cache.db，重启不丢）。
5. 复核：再 `list_proxies {}` 看 `now` 是否变了；必要时 `list_connections {host_contains}` 看新连接链路。

### 更新订阅（替代旧 clash_update cron）

- 直接：`update_subscription {}` —— 读 `/root/.config/mihomo/subscription.url`（宿主机 `/vol3/1000/Docker/clash-meta/config/subscription.url`）下载、校验 `proxies:`、备份旧 config（保留最近 5 份 `.bak_YYYYmmdd_HHMMSS`）、原子写入并热加载。
- 换订阅地址：先改 `subscription.url` 文件（600），或 `update_subscription {url}` 临时指定，成功后把新 URL 落盘。
- 也可 `update_config {url | path | payload}` 三选一：URL 下载 / 本地绝对路径 / YAML 文本；同样校验→备份→热加载。
- 失败会在不动现状的前提下返回错误（ParseWithBytes 先验证）。失败排查：`get_config {}` 看当前模式/端口；`list_providers {}` 看订阅源；`update_provider {kind: "proxy", name}` 只刷 provider。

### 排障

- `list_connections {host_contains: "域名片段"}` 看实际命中的 `rule`、`rulePayload`、`chains`、上下行字节。
- 列表里找规则：`list_rules {payload_contains: "example.com", proxy: "Proxy"}`（分页 limit/offset）。
- 临时禁/启规则：`toggle_rule {index, disabled}`（index 来自 list_rules，重载后失效）。
- 域名解析：`dns_query {name, type}`。
- 断连接：`close_connection {id}` / `close_all_connections {}`。
- 改模式：`set_mode {mode: "rule"|"global"|"direct"}`；看模式：`get_config {}` 或 `mihomo_status {}`。

## 工具速查（共 19 个）

读：`mihomo_status`、`get_config`、`list_proxies`、`get_proxy`、`test_delay`、`list_rules`、`list_connections`、`get_traffic`、`list_providers`、`dns_query`
写：`select_proxy`、`set_mode`、`toggle_rule`、`close_connection`、`close_all_connections`、`update_provider`、`reload_config`、`update_config`、`update_subscription`

## 注意

- `config.yaml` 由订阅整文件写回（每次更新备份，保留 5 份）；**不要手改 config.yaml**，要改走 `update_config` 的 payload，或改订阅源。
- `reload_config {}` 只热加载当前 `config.yaml`；`update_config` 已经包含解析+热加载。
- MCP 不依赖 config 开关（写死在二进制里），订阅覆盖 `config.yaml` 不影响它。
- 上游同步：`git -C ~/projects/mihomo fetch upstream Meta && git rebase upstream/Meta fork`；镜像构建 CI 见 fork 的 `.github/workflows/fork-docker.yml`。
- NAS 上旧脚本 `~/.hermes/scripts/automation/clash_update.sh`（Hermes cron `clash_update`，id `6a03161aae50`）**已 pause**（`~/.local/bin/hermes cron pause 6a03161aae50`，恢复用 resume）。订阅更新统一走 `update_subscription`，别再手动跑它。
- 镜像自维护仓库：`github.com/buwenzheng/mihomo`（`fork` 分支）和 `github.com/buwenzheng/metacubexd`（`fork` 分支），镜像 `ghcr.io/buwenzheng/mihomo`、`ghcr.io/buwenzheng/metacubexd`。

## 改代码 / 换镜像 / 重启（fork 与构建细节见 `references/fork-and-mcp-build.md`）

- 构建与发布在 fork 的 `.github/workflows/fork-docker.yml`（push `fork` 触发，只编 linux/amd64+arm64，推 ghcr 的 `latest` + `sha-<sha>`，GHCR 包 public）。不要在 mihomo fork 上推 `v*` tag（会触发上游 workflow 并因缺 Docker Hub secrets 报错）。
- **重启 mihomo 会用磁盘上的订阅配置**：订阅写的 `external-controller` 是 `127.0.0.1:9090`（容器内 loopback，Mac 访问 = 000），且订阅会把 `port: 4780` / `socks-port: 4781` 写进去，和 compose 映射的 7890/7891 不一致；老进程只是因为启动时读的是旧配置才看起来正常。**当前已持久修复**：compose 的 `clash-meta` 服务加了 `command: ["-ext-ctl", "0.0.0.0:9090"]`，`update_subscription`/`update_config` 写盘前会把 `port`/`socks-port` 钉回 7890/7891。重建容器后仍要验证：Mac 上 `/version` 200、`/mcp` 可用、`curl -x http://192.168.9.100:7890 http://www.gstatic.com/generate_204` 返回 204。
- 验证 MCP 配置不需要重启 gateway：`hermes mcp test mihomo` 应显示 `✓ Connected` + `✓ Tools discovered: 19`；若显示 `Auth: none` / 401，说明 `mcp_servers.mihomo.headers.Authorization` 没写或变量没进 `.env`。
- 拉新镜像失败（`docker pull ghcr.io/...` EOF）先查 dockerd 代理：NAS 旧 daemon 代理 `192.168.9.110:7890` 对 ghcr TLS 会 EOF，已把 `/usr/trim/etc/dockermgr.conf` 的 `proxy.enabled` 设 false（否则 fnOS 每次重启 docker 都会把 proxies 写回 `/etc/docker/daemon.json`）。
- 容器重建后 `metacubexd`（浏览器侧连 :9090）面板会 200 但连不上后端——先修 controller 绑定。
- MCP 端点 `/mcp` 挂在 controller 上、复用 `secret` Bearer；`POST` only（GET 405）。验证：未鉴权 401 → initialize → notifications/initialized (202) → `tools/list`（19 个）→ `tools/call` `mihomo_status`。
