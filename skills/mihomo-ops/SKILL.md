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

1. 看当前状态：`list_proxies {group: "Proxy"}` —— 返回该组 `members`（含 `alive`/`delay`）+ `now`（当前选中）。**别用无参 `list_proxies {}`**：19 个组 × 120+ 成员会灌满上下文；`get_proxy` 也会回整组 `all` 列表。一次调用拿到就够。
2. **成员里的 `alive`/`delay` 多是过期缓存**（整组往往只有 1 个 alive:true），不能据此排除节点，必须现场测。
3. 现场测：`test_delay {name: "<成员名>"}` 抽几个候选（默认 5s 超时，别整组测）；多个候选可在同一轮并行发多个 test_delay。选延迟最低且能通的。
4. 切换：`select_proxy {group, name}`（写 cache.db，重启不丢）；它返回的 `now` + `ok:true` 就是复核，不必再拉整组列表。
5. 验证能上网（需要时）：本机就是 NAS（192.168.9.100），mihomo 本地监听 127.0.0.1:7890（mixed）/ 7891（socks）/ 9090（controller）。
   `curl -sS -m 8 -x http://127.0.0.1:7890 https://www.cloudflare.com/cdn-cgi/trace`
6. 坑：
   - **节点名 ≠ 出口地区**：叫「台湾」的节点出口 IP 在 ipinfo/Cloudflare 上可能是 HK（中转或 IP 库误差）。阿政的态度是「节点能用就行」——只验证通不通；除非他明确要某个地区，别为地理归属反复换节点。
   - 订阅里有个低额度的「🏳️‍🌈 A应急续费使用」节点，容易被留在 `Proxy` 组上。换节点或巡检时先看 `now` 是不是它，是的话换回正常节点并主动告诉阿政。
   - `list_connections` 只列**活跃**连接：短命 curl 抓不到（返回空）不等于规则没命中；要观察链路得在连接存续期间查（长连接或循环 curl）。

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

- 本机（Hermes 宿主）就是 NAS 本机：192.168.9.100 主机名 homecenter，`ss -ltnp` 可见 7890/7891/9090。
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
