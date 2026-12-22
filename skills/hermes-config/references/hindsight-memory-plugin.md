# Hindsight Memory Plugin 配置参考

## 概述

Hindsight 是 Hermes 的可选记忆插件，提供向量检索、知识图谱、实体解析和多策略检索。用于解决内置 memory 的 2200 字符全量注入限制。

## 架构对比

| | 内置 Memory | Hindsight |
|---|---|---|
| 存储 | SQLite FTS5 全文检索 | PostgreSQL + 向量检索 |
| 注入方式 | 全量注入 prompt（有字符上限） | 按语义检索相关记忆 |
| 字符限制 | 2200 chars（hard limit） | 无限制 |
| 依赖 | 无 | hindsight-embed 包 + PostgreSQL |

## 三种模式

| 模式 | 说明 | 依赖 |
|------|------|------|
| `cloud` | 连接 Hindsight Cloud API | API key（付费） |
| `local_embedded` | 本地 daemon + 内嵌 PostgreSQL | LLM API key（用于记忆提取） |
| `local_external` | 连接自建 Hindsight 实例 | Docker/自建实例 |

## 配置文件位置

| 文件 | 用途 |
|------|------|
| `~/.hermes/<profile>/hindsight/config.json` | Hindsight 主配置 |
| `~/.hermes/<profile>/.env` | `HINDSIGHT_LLM_API_KEY` |
| `~/.hindsight/profiles/<profile>.env` | Hindsight daemon 环境变量 |

## 配置模板（local_embedded 模式）

```json
{
  "mode": "local_embedded",
  "bank_id_template": "{profile}",
  "bank_mission": "Hermes Agent 的长期记忆系统",
  "memory_mode": "hybrid",
  "auto_recall": true,
  "auto_retain": true,
  "retain_every_n_turns": 1,
  "retain_async": true,
  "recall_budget": "mid",
  "recall_max_tokens": 4096,
  "recall_prefetch_method": "recall",
  "recall_types": "observation",
  "llm_provider": "openai_compatible",
  "llm_model": "Qwen/Qwen3-8B",
  "llm_base_url": "https://api.siliconflow.cn/v1"
}
```

## 已知问题与解决方案（2026-06-18 更新）

### 问题 1：`HindsightEmbedded` import 失败 → 已解决

**旧现象**：`ImportError: cannot import name 'HindsightEmbedded' from 'hindsight'`

**解决方案**：重新安装正确的 `hindsight` 包：
```bash
~/.hermes/hermes-agent/venv/bin/pip install hindsight-embed hindsight-api
# 验证
~/.hermes/hermes-agent/venv/bin/python -c "from hindsight import HindsightEmbedded; print('OK')"
```

**根因**：之前的 `hindsight` 包版本不包含 `HindsightEmbedded` 类，重装后解决。

### 问题 2：首次启动下载大量依赖

**现象**：daemon 启动后卡在 "Downloading nvidia-cublas (403.5MiB)"、"Downloading torch (507.5MiB)" 等

**根因**：`uvx hindsight-api` 首次运行会下载整个 hindsight-api 包含 PyTorch + CUDA 依赖

**解决**：预装 hindsight-api 到 venv：
```bash
~/.hermes/hermes-agent/venv/bin/pip install hindsight-api
```

### 问题 3：API key 被 shell 展开破坏

**现象**：daemon 报 `401 Invalid token`，curl 也 401

**根因**：key 含特殊字符时 shell glob 展开导致内容错误

**解决**：用 Python 写 .env：
```python
python3 -c "
key = '***'
with open('/home/hermes/.hermes/.env') as f: content = f.read()
import re
content = re.sub(r'HINDSIGHT_LLM_API_KEY=.*', f'HINDSIGHT_LLM_API_KEY={key}', content)
with open('/home/hermes/.hermes/.env', 'w') as f: f.write(content)
"
```

### 问题 4：`hermes memory setup` 重置 provider

**现象**：跑完 setup 后 `memory.provider` 被清空为 `''`

**解决**：重新设置：
```bash
sed -i 's/provider: .*/provider: hindsight/' ~/.hermes/config.yaml
```

## 国内免费 LLM 推荐（用于记忆提取）

| 平台 | 模型 | 特点 |
|------|------|------|
| 硅基流动 | `Qwen/Qwen3-8B` | 免费，国内直连 |
| 智谱 | `glm-4-flash` | 免费，质量不错 |
| 阿里百炼 | `qwen-turbo` | 注册送额度 |

配置示例（硅基流动）：
```json
{
  "llm_provider": "openai_compatible",
  "llm_model": "Qwen/Qwen3-8B",
  "llm_base_url": "https://api.siliconflow.cn/v1"
}
```

## 完整安装流程（local_embedded 模式）

### 前置：验证 LLM API key
```bash
# 硅基流动（免费）
curl -s "https://api.siliconflow.cn/v1/chat/completions" \
  -H "Authorization: Bearer ***" \
  -H "Content-Type: application/json" \
  -d '{"model":"Qwen/Qwen3-8B","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'

# 智谱（免费）
curl -s "https://open.bigmodel.cn/api/paas/v4/chat/completions" \
  -H "Authorization: Bearer ***" \
  -H "Content-Type: application/json" \
  -d '{"model":"glm-4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
```

### Step 1: 安装 Python 包
```bash
~/.hermes/hermes-agent/venv/bin/pip install hindsight-embed hindsight-api
# 验证
~/.hermes/hermes-agent/venv/bin/python -c "from hindsight import HindsightEmbedded; print('OK')"
```

### Step 2: 创建配置（用 Python 写，避免 shell 展开）
```python
python3 << 'EOF'
import json, os

config = {
    "mode": "local_embedded",
    "bank_id_template": "{profile}",
    "bank_mission": "Hermes Agent 的长期记忆系统",
    "memory_mode": "hybrid",
    "auto_recall": True,
    "auto_retain": True,
    "retain_every_n_turns": 1,
    "retain_async": True,
    "recall_budget": "mid",
    "recall_max_tokens": 4096,
    "recall_prefetch_method": "recall",
    "recall_types": "observation",
    "llm_provider": "openai_compatible",
    "llm_model": "Qwen/Qwen3-8B",
    "llm_base_url": "https://api.siliconflow.cn/v1"
}

os.makedirs(os.path.expanduser("~/.hermes/hindsight"), exist_ok=True)
with open(os.path.expanduser("~/.hermes/hindsight/config.json"), "w") as f:
    json.dump(config, f, indent=2)
print("config.json created")
EOF
```

### Step 3: 更新 config.yaml
```bash
sed -i 's/provider: .*/provider: hindsight/' ~/.hermes/config.yaml
```

### Step 4: 添加 API key（用 Python 写）
```python
python3 << 'EOF'
key = "***"  # 替换为真实 key
with open(os.path.expanduser("~/.hermes/.env"), "a") as f:
    f.write(f"\nHINDSIGHT_LLM_API_KEY={key}\n")

os.makedirs(os.path.expanduser("~/.hindsight/profiles"), exist_ok=True)
with open(os.path.expanduser("~/.hindsight/profiles/default.env"), "w") as f:
    f.write(f"""HINDSIGHT_API_LLM_PROVIDER=openai
HINDSIGHT_API_LLM_API_KEY={key}
HINDSIGHT_API_LLM_MODEL=Qwen/Qwen3-8B
HINDSIGHT_API_LLM_BASE_URL=https://api.siliconflow.cn/v1
HINDSIGHT_API_PORT=9177
HINDSIGHT_API_LOG_LEVEL=info
""")
print("done")
EOF
```

### Step 5: 重启 Gateway
```bash
systemctl --user restart hermes-gateway
# 验证
hermes memory status
# 应显示: Provider: hindsight, Status: available ✓
```

### Step 6: 验证 daemon
```bash
# 检查 daemon 是否运行
ps aux | grep hindsight | grep -v grep

# 检查日志
cat ~/.hindsight/profiles/default.log | tail -10
# 应看到: "Daemon started successfully" 和 "Verifying connection" 成功

# 检查 API 端口
ss -tlnp | grep 9177
```

## 完整安装流程（local_embedded 模式）

```bash
# 1. 安装依赖包
~/.hermes/hermes-agent/venv/bin/pip install hindsight-embed hindsight-api

# 2. 验证 import
~/.hermes/hermes-agent/venv/bin/python -c "from hindsight import HindsightEmbedded; print('OK')"

# 3. 创建配置目录和文件
mkdir -p ~/.hermes/hindsight
# 写入 config.json（用 Python，避免 shell 展开）

# 4. 设置 memory provider
sed -i 's/provider: .*/provider: hindsight/' ~/.hermes/config.yaml

# 5. 添加 API key 到 .env（用 Python 写入）

# 6. 创建 daemon 环境文件
mkdir -p ~/.hindsight/profiles/
# 写入 ~/.hindsight/profiles/default.env

# 7. 重启 gateway
systemctl --user restart hermes-gateway

# 8. 验证
hermes memory status  # 应显示 Provider: hindsight, Status: available ✓
curl -s http://localhost:9177/health  # 应返回 {"status":"healthy"}
```

## 验证命令

```bash
# 检查 memory 状态
hermes memory status

# 检查 Hindsight daemon 日志
cat ~/.hermes/logs/hindsight-embed.log
cat ~/.hindsight/profiles/default.log

# 检查 Hindsight 配置
cat ~/.hermes/hindsight/config.json

# 检查环境变量
grep HINDSIGHT ~/.hermes/.env
grep HINDSIGHT ~/.hindsight/profiles/default.env
```

## 参考链接

- Hindsight 文档：https://hindsight.vectorize.io
- 硅基流动：https://cloud.siliconflow.cn
- 智谱 AI：https://open.bigmodel.cn
