# 网关状态检查（多 Agent / 多 Profile）

当用户问"查看网关状态"、"另一个智能体是否在运行"、"gateway 状态"时，按以下步骤排查。

## 首选：hermes CLI 命令

```bash
# 1. 查看所有 profile 及其网关状态（首选命令）
hermes profile list
# 输出示例：
#   Profile          Model                        Gateway      Alias
#   default         deepseek-v4.1-flash-1017     running      —
#  ◆buffett         deepseek-v4.1-flash-1017     running      buffett
#
# 注意（Hermes 0.23+ 单网关拓扑）：一个 gateway 服务所有 profile
# （gateway.multiplex_profiles），不再每个 profile 一个 gateway 进程，
# 所以 Gateway 列可能全部显示同一个进程。诊断看 `launchctl print gui/$(id -u)/ai.hermes.gateway`
# 与 ~/.hermes/logs/gateway.log，不要再用 `--profile` 去单独起停。

# 2. 查看特定 profile 的网关详细状态（含 Launchd 服务信息）
hermes gateway status --profile <name>

# 3. 启动/停止/重启特定 profile 的网关
hermes gateway start --profile <name>
hermes gateway stop --profile <name>
hermes gateway restart --profile <name>
```

## 补充：手动排查

当 CLI 命令不够用时：

```bash
# 查看所有 Hermes 进程（含 profile 名）
ps aux | grep -i hermes | grep -v grep

# 读取网关状态文件（可能是旧数据，结合 ps aux 确认）
cat ~/.hermes/gateway_state.json

# 查看监听端口
lsof -i :5000 2>/dev/null | grep LISTEN
```

## 关键文件

| 文件 | 内容 |
|------|------|
| `~/.hermes/gateway_state.json` | 当前网关状态（pid、state、platforms 连接状态） |
| `~/.hermes/profiles/<name>/config.yaml` | 该 profile 的配置 |
| `~/.hermes/profiles/<name>/.env` | 该 profile 的环境变量 |
| `~/.hermes/processes.json` | 已注册的后台进程 |

## 当前环境 Profile 清单

- **default** — 默认 profile，可通过 `hermes gateway start --profile default` 启动
- **buffett** — 当前活跃 profile（◆ 标记）

## gateway_state.json 字段说明

```json
{
  "pid": 51574,                    // 网关进程 PID
  "kind": "hermes-gateway",
  "gateway_state": "stopped",      // running / stopped
  "exit_reason": "...",
  "active_agents": 0,
  "platforms": {
    "feishu": {
      "state": "disconnected",     // connected / disconnected
      "error_code": null,
      "error_message": null
    },
    "discord": {
      "state": "paused",
      "error_message": "failed to reconnect"
    }
  }
}
```

## 注意事项

- `gateway_state.json` 可能是旧数据（上次网关运行后的残留），需要结合 `hermes profile list` 或 `ps aux` 确认
- `hermes gateway status --profile <name>` 会显示 Launchd 服务定义和最后退出状态
- 飞书 disconnected 不一定是故障，可能是网关重启中或 token 过期
- 每个 profile 有独立的 config.yaml、.env 和网关进程
