# Volcengine Coding Plan 模型列表与任务分档

> 截至 2026-06-20，基于官方文档整理。

## 完整模型列表

### 旗舰档

| 模型 ID | 上下文窗口 | 最大输出 | 备注 |
|---------|-----------|---------|------|
| glm-5.2 | 1024k | 128k | 智谱旗舰，1M 上下文，主力模型 |
| doubao-seed-2.0-pro | 256k | — | 旗舰全能通用，复杂推理与长链路任务 |
| deepseek-v4-pro | 1024k | 384k | Agent 能力强，默认开 thinking，尝鲜版可能限流，高抵扣 |
| minimax-m2.7 | 200k | 128k | 能构建复杂 Agent Harness，高抵扣，额度消耗快 |
| kimi-k2.6 | 256k | 32k | 强思考能力，高抵扣，推荐重难点用 |

### 中档

| 模型 ID | 上下文窗口 | 最大输出 | 备注 |
|---------|-----------|---------|------|
| doubao-seed-2.0-code | 256k | — | 编程模型，支持多模态视觉理解，前端出众 |
| minimax-m3 | 512k | 128k | 新一代 M 系列，编码与 Agent 评测顶尖 |
| kimi-k2.7-code | 256k | 32k | Kimi 最新 Coding 模型，支持图片输入 |

### 轻量档

| 模型 ID | 上下文窗口 | 最大输出 | 备注 |
|---------|-----------|---------|------|
| doubao-seed-2.0-lite | 256k | — | 兼顾质量与速度，通用生产级 |
| deepseek-v4-flash | 1024k | 384k | 快捷经济，默认开 thinking，尝鲜版可能限流 |

## 已剔除的模型

- **auto** — 智能调度，不可控
- **Doubao 非 2.0 系列** — Doubao-Seed-Code、Doubao-Seed-1.x 等旧版
- **GLM-5.1 / GLM-4.7** — 即将下线
- **MiniMax-M2.5** — 即将下线
- **Kimi-K2.5** — 即将下线
- **Deepseek-V3.2** — 即将下线

## Auxiliary 任务模型分配

| 任务 | 模型 | 档位 | 理由 |
|------|------|------|------|
| compression | glm-5.2 | 旗舰 | 需要大上下文处理长对话，256k 不够 |
| delegation | glm-5.2 | 旗舰 | 子代理需要强推理 |
| vision | doubao-seed-2.0-code | 中档 | 支持图片输入 + 编码能力 |
| curator | minimax-m3 | 中档 | 需要一定推理，512k 够用 |
| kanban_decomposer | minimax-m3 | 中档 | 任务拆解需要推理 |
| web_extract | doubao-seed-2.0-lite | 轻量 | 网页摘要，轻量够用 |
| title_generation | doubao-seed-2.0-lite | 轻量 | 生成标题，简单任务 |
| session_search | doubao-seed-2.0-lite | 轻量 | 搜索历史会话 |
| approval | doubao-seed-2.0-lite | 轻量 | 命令审批判断 |
| mcp | doubao-seed-2.0-lite | 轻量 | MCP 工具相关 |
| skills_hub | doubao-seed-2.0-lite | 轻量 | 技能市场搜索 |
| triage_specifier | doubao-seed-2.0-lite | 轻量 | 任务分类 |
| profile_describer | doubao-seed-2.0-lite | 轻量 | profile 描述生成 |
| tts_audio_tags | doubao-seed-2.0-lite | 轻量 | TTS 音频标签 |

## 限时活动（2026-06-10 至 2026-06-30）

deepseek-v4-pro、kimi-k2.6、kimi-k2.7-code、glm-5.2 模型抵扣系数享最低 2.5 折优惠。

## 套餐额度规则

- 每 5 小时限额：首次请求时间起算，5 小时周期刷新
- 周限额：每周一 00:00 重置
- 月限额：每订阅月 1 日 00:00 重置
- 额度在所有支持工具间共享
- 不可用于纯 API 调用，只能在 AI 编程工具中使用
