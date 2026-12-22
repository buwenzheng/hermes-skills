# 阿里云百炼 Token Plan 的 prompt cache

## 端点事实

- 只有 OpenAI 兼容入口：`https://token-plan.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions`；同 host 的 `/anthropic/v1/messages` 返回 404。
- 响应 `usage` 带 `prompt_cache_hit_tokens` / `prompt_cache_miss_tokens`（DeepSeek 原生字段，网关会透传）。

## 实测前缀缓存是否生效（三步）

1. 构造 ≥1024 token 的相同前缀（system 里重复长文本即可），`max_tokens` 给小值。
2. 请求两次，读 `usage.prompt_cache_hit_tokens`：首次应命中 0；立刻重发应命中大部分。
3. 隔几分钟重发一次，判断 TTL 是不是短于 Hermes 假设的 5m 档。

已观察（deepseek-v4.1-flash-1214，2037 token 前缀）：首次 hit 0 / miss 2037 → 立刻重发 hit 1984 / miss 53 → 隔 300s 重发仍 hit 1984。结论：该路由支持 prefix cache，TTL 至少 > 5 分钟（DeepSeek 官方的说法是小时~天、不保证）。所以按 5m TTL 做的保温续命，在 Token Plan 路由上大概率是白花请求。

## 计费口径

- Token Plan 走 Credits，输入 / 缓存 / 输出三部分共同决定。文档（`bailian-docs-llm-wiki` 的 `raw/token-plan-user-guide/token-plan-guide/token-plan-usage-quota.md`）只说「缓存命中单价通常低于正常输入」，示例（qwen）折算缓存 ≈ 输入的 1/10、输出 ≈ 6× 输入。没有 deepseek 的 Credits 折算率。
- 按量价目（`models/groups/deepseek.json` 的 `prices`，`type: input_token_cache`）deepseek-v4.1-flash-1017：输入 offpeak/peak 1/2 元每百万，缓存命中 0.02/0.04，输出 4/8 → 缓存 ≈ 输入 1/50。这是按量价，不能直接套到 Token Plan 的 Credits。
- 要精确到 Token Plan 的单价，只能看控制台「用量分析」里的消耗明细。

## 验证时的小坑

- `GET /compatible-mode/v1/models` 报错时提示可能把它重写到 `/tokenplan/enterprise/api/v2/...`；不要据此认定端点不存在，`POST /compatible-mode/v1/chat/completions` 是正常的。
