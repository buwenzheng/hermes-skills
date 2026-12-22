# MiniMax Token Plan — M3-era 计费变化

数据采集时间：2026-06-02，来源：platform.minimax.io 官方文档（migration / faq / pricing 页面）。

> ⚠️ **endpoint 区分**：国际版文档站是 `platform.minimax.io` / `www.minimax.io`，国内版是 `api.minimaxi.com` / `www.minimaxi.com`。**国内用户查 Token Plan 余量必须用 `api.minimaxi.com/v1/token_plan/remains`**，用国际版会返回 `invalid api key`。

## 两种 API key 的区别（容易混淆）

| Key 类型 | 来源 | 用途 | 可访问 endpoint |
|---------|------|------|----------------|
| **Open Platform API Key**（`MINIMAX_CN_API_KEY`） | 国内控制台 → API Keys | 按 token 付费 / Pay-as-you-go | `https://api.minimaxi.com/v1/chat/completions`、`/v1/models` |
| **Subscription Key** | Token Plan 订阅 | 包月 credit 配额 | `https://api.minimaxi.com/v1/token_plan/remains` |

**注意**：实测中 `MINIMAX_CN_API_KEY`（Open Platform key）能**意外调通** `token_plan/remains` 端点（返回余额百分比）。但严格按官方设计，这两个 key 是分离的——如果以后这个"通融"被收掉，会突然 401。

**正确查余额的 curl：**

```bash
# CN 用户（你）
curl -s 'https://api.minimaxi.com/v1/token_plan/remains' \
  -H "Authorization: Bearer $MINIMAX_CN_API_KEY" \
  -H "Content-Type: application/json"

# 国际版用户
curl --location 'https://www.minimax.io/v1/token_plan/remains' \
  --header 'Authorization: Bearer <你的 Subscription Key>' \
  --header 'Content-Type: application/json'
```

**返回字段**（只有百分比，没有绝对数字）：
- `current_interval_remaining_percent` — 5 小时窗口剩余 %
- `current_weekly_remaining_percent` — 周窗口剩余 %
- `current_interval_total_count` / `current_weekly_total_count` — 永远是 0（接口限制）

**没接口能查历史用量**——要算实际花了多少，只能看 console 后台「用量明细」。

## 计费模型变化

| 维度 | 旧版（M2.7 及之前） | 新版（M3 之后） |
|------|-------------------|-----------------|
| 计量方式 | **fixed-count**（按请求次数，固定 quota 池） | **credit-based**（按 token 消耗扣 credit） |
| 配额结构 | 按能力分池（文本 / 图像 / 语音 / 音乐各自独立） | **unified quota pool**（统一 credit 池，跨模态共用） |
| 简单 vs 复杂任务 | 消耗**相同** quota | 按实际 token 数扣，复杂任务消耗更多 |
| 配额窗口 | 月度刷新 | 5-hour rolling window + **weekly reset**（周一刷新） |

## 官方理由

"Under the older fixed-count model, a simple question and a complex reasoning task could consume the same amount of quota."（官方 FAQ）

→ 暗示新版对"长上下文 / Agent / 编程类"用户**实际更贵**（这些用户单次 token 消耗大），对"短问答"用户**更便宜或持平**。

## 迁移补偿政策（官方原话）

> "Our commitment: your existing M2.7 entitlements will not shrink, and you can now use M3 seamlessly on the same plan."

| 旧 tier | 新 tier | M2.7 用量 | M3 访问 |
|--------|--------|----------|---------|
| Plus $20 | 保留 | 5-hour 用量 **+8%** | 包含，共享 quota |
| Max $50 | 保留 | 持平 | 包含，共享 quota |
| Starter $10 / Plus-hs $40 | **legacy 保留** | 持平 | 包含，老用户专属 |
| Max-hs / Ultra-hs（已退档） | 自动转新 tier | 按月补 credit 差额 | 包含 |

**重要细节**：
- 退档（Ultra-hs、Max-hs）用户：按月补偿差额 credit（不是一次性），每笔 credit 有 1 年有效期，不滚存
- 取消订阅后再订阅，**老 tier 权益永久丢失**——官方说"we recommend keeping your subscription active to retain these entitlements"
- 跨模态统一 quota：文本 + 图像 + 语音 + 音乐**共享同一个 credit 池**

## 实际定价（Pay-as-you-go 标准档，2026-06-02 采集）

| 模型 | 输入 $/M | 输出 $/M | 缓存读 $/M | 缓存写 $/M |
|------|---------|---------|----------|----------|
| **MiniMax M2.7** | 0.30 | 1.20 | 0.06 | 0.375 |
| **MiniMax M2.7-highspeed** | 0.60 | 2.40 | 0.06 | 0.375 |
| **MiniMax M3** ≤512k | 0.60 | 2.40 | 0.12 | — |
| **MiniMax M3** >512k | 1.20 | 4.80 | 0.24 | — |
| **MiniMax M3 priority** | 0.90 | 3.60 | 0.18 | — |
| **DeepSeek v4-flash** | 0.14 | 0.28 | 0.0028 | — |
| **DeepSeek v4-pro** | 0.435 | 0.87 | 0.003625 | — |
| **MiniMax M2.5 / M2.1** | 0.30 | 1.20 | 0.03 | 0.375 |

**MiMo（小米）官方文档站是 SPA，定价拿不到**——需要登录控制台。已知模型：`mimo-v2-omni`、`mimo-v2-pro`、`mimo-v2.5`、`mimo-v2.5-pro`（及多个 TTS 变体）。

## 跨厂商对比 — 为什么"M3 让用户不爽"

**核心：M3 输出定价翻倍，而 DeepSeek 同时降价，相对优势被吃掉。**

| 输出价格 | 相对 DeepSeek v4-pro（$0.87） | 相对 DeepSeek v4-flash（$0.28） |
|---------|------------------------------|--------------------------------|
| MiniMax M2.7 | 1.4× | 4.3× |
| MiniMax M3 | **2.76×** | **8.6×** |
| DeepSeek v4-pro | 1× | 3.1× |
| DeepSeek v4-flash | 0.32× | 1× |

→ MiniMax M3 在 2026-06 时点对编程/agent 类用户**没有性价比**——M2.7（1.4× 溢价）还有中文/中文编程优势，M3（2.76×）就被 DeepSeek v4-pro 直接替代。

**MiMo 没拿到定价，无法比较**——待补。

## 实际性能对比（M3 vs M2.7，单次提问测试）

测试 prompt：`用一句话解释什么是量子纠缠`（max_tokens=200）

| | M2.7 | M3 |
|---|---|---|
| 耗时 | 1.73s | 6.14s |
| 总 tokens | 249 | 311 |
| 完成 tokens | 200 | 129 |
| 缓存命中 | 32 | 114 |
| 思考模式 | 默认开启 | 默认开启 |

→ M3 比 M2.7 **慢 3.5×**（同样任务）、**总 token 多 25%**。代价是要"更结构化、更详细的回答"（加验证、反例、位值解释）。

## 用户视角的"背刺"点（综合）

1. **M3 涨价 + DeepSeek 降价**——双向挤压，相对优势被吃掉
2. **Agent / 编程类用户**——M3 推理长度普遍比 M2.7 长 2-5 倍，credit 消耗更大
3. **旧的"5 小时 N 次"心智模型失效**——现在不知道一次会扣多少 credit
4. **跨模态合并**——以前是分池用，现在一项用量大可能挤压其他模态
5. **没提前通知**——直接改套餐，不给老用户缓冲

## 验证方法

```bash
# 查当前 Token Plan 余额（CN endpoint）
curl -s 'https://api.minimaxi.com/v1/token_plan/remains' \
  -H "Authorization: Bearer $MINIMAX_CN_API_KEY"

# 列出可用模型（含 M 系列）
curl -s https://api.minimaxi.com/v1/models \
  -H "Authorization: Bearer $MINIMAX_CN_API_KEY"
# 返回：MiniMax-M3, M2.7, M2.7-highspeed, M2.5, M2.5-highspeed, M2.1, M2.1-highspeed, M2
```

## 关键 URL

- Pricing 概述：https://platform.minimax.io/docs/pricing/overview
- Token Plan 迁移指南：https://platform.minimax.io/docs/token-plan/migration
- Token Plan FAQ：https://platform.minimax.io/docs/token-plan/faq
- Token Plan 定价：https://platform.minimax.io/docs/guides/pricing-token-plan
- Pay-as-you-go 定价：https://platform.minimax.io/docs/guides/pricing-paygo
- DeepSeek 定价：https://api-docs.deepseek.com/quick_start/pricing

## 待补

- MiMo（小米）官方定价 — 文档站 SPA 拿不到，需 console 后台
- M3 vs M2.7 在 agent 场景的实际 cost 差异（需要真实 workload benchmark）
- 用户的具体 tier 和月度实际消耗（"之前每周用不完"是定性数据）
