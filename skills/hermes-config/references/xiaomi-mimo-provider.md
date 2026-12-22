# 小米 MiMo Provider 配置参考

采集时间：2026-06-04，来源：models_dev_cache.json + 实际测试。

## 端点对照

| Provider 名 | Base URL | 协议 | 适用场景 |
|------------|----------|------|---------|
| `xiaomi` | `https://api.xiaomimimo.com/v1` | OpenAI | Pay-as-you-go（按 token 付费） |
| `xiaomi-token-plan-cn` | `https://token-plan-cn.xiaomimimo.com/v1` | OpenAI | Token Plan 国内订阅 |
| `xiaomi-token-plan-ams` | `https://token-plan-ams.xiaomimimo.com/v1` | OpenAI | Token Plan 欧洲 |
| `xiaomi-token-plan-sgp` | `https://token-plan-sgp.xiaomimimo.com/v1` | OpenAI | Token Plan 新加坡 |
| — | `https://token-plan-cn.xiaomimimo.com/anthropic` | **Anthropic** | Token Plan 国内（Anthropic 协议） |

## 关键发现：`tp-ctr` 前缀 key + Anthropic 协议

2026-06-04 实测发现：
- key 前缀 `tp-ctr` 的 Token Plan key 在 **OpenAI 协议**（`/v1/chat/completions`）和 **Anthropic 协议**（`/anthropic/v1/messages`）上**均返回 401**
- 同一个 key 用户报告在 Claude Code 中工作正常，Claude Code 使用的是 **Anthropic 协议** endpoint：`https://token-plan-cn.xiaomimimo.com/anthropic`
- 尚未确认根因——可能是：
  1. IP 白名单限制（key 绑定了特定 IP）
  2. `tp-ctr` key 类型在不同协议上行为不同
  3. 小米平台侧 key 状态问题

**排查清单**：
```bash
# 1. 确认 .env 中的 key 与控制台一致
grep XIAOMI_API_KEY ~/.hermes/.env

# 2. 测试 Anthropic 协议（Claude Code 的调用方式）
curl -s -X POST "https://token-plan-cn.xiaomimimo.com/anthropic/v1/messages" \
  -H "x-api-key: $XIAOMI_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "Content-Type: application/json" \
  -d '{"model":"mimo-v2.5-pro","max_tokens":5,"messages":[{"role":"user","content":"hi"}]}'

# 3. 测试 OpenAI 协议
curl -s -X POST "https://token-plan-cn.xiaomimimo.com/v1/chat/completions" \
  -H "Authorization: Bearer $XIAOMI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"mimo-v2.5-pro","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'

# 4. 检查 IP 白名单：登录 https://platform.xiaomimimo.com/ → API Keys → 查看 IP 限制
```

## 可用模型（2026-04-22 发布）

| 模型 ID | 上下文 | 输出限制 | 推理 | 多模态 | 开源 |
|---------|--------|---------|------|--------|------|
| `mimo-v2.5-pro` | 1M | 131K | ✅ | ❌ | ✅ |
| `mimo-v2.5` | 1M | 131K | ✅ | ✅ (图/音/视) | ✅ |
| `mimo-v2-pro` | 1M | 131K | ✅ | ❌ | ❌ |
| `mimo-v2-omni` | 262K | 131K | ✅ | ✅ (图/音/视/PDF) | ❌ |
| `mimo-v2-flash` | 262K | 65K | ✅ | ❌ | ✅ |

## Hermes 内置 Provider 名

Hermes `models_dev_cache.json` 内置了 4 个 Xiaomi provider（`xiaomi`、`xiaomi-token-plan-cn`、`xiaomi-token-plan-ams`、`xiaomi-token-plan-sgp`）。使用内置名时，base_url 会自动解析，不需要手动配置。

## 待确认

- [ ] `tp-ctr` key 是否需要特定协议才能工作
- [ ] 小米 Token Plan 是否有 IP 白名单功能
- [ ] `/anthropic` 端点是否支持 mimo-v2.5-pro（Anthropic 协议通常绑定 Anthropic 模型名）
