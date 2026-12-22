# NAS 远程配置更新流程

> SSH 到 homecenter (192.168.9.100) 更新 Hermes Agent 配置的标准流程。

## 连接信息

- IP: 192.168.9.100
- 端口: 22
- 用户名: hermes
- 密码: hermes
- SSH 命令: `sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100`

## ⚠️ 安全注意事项

**不要让 NAS 上的 agent 自己改 config 再重启 gateway**——安全拦截后强行 restart 会挂死（draining→KILL）。

正确流程：SSH 手动编辑配置 + 手动 `systemctl --user restart hermes-gateway`。

## 标准更新流程

### 1. 备份现有配置

```bash
sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100 \
  "cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak.$(date +%Y%m%d%H%M%S) && echo 'backup done'"
```

### 2. 生成修改脚本（本地）

用 `execute_code` 生成一个 Python 脚本到 `/tmp/nas_config_update.py`，脚本内容：
- 读取 `~/.hermes/config.yaml`
- 用 PyYAML 修改配置
- 写回文件
- 打印 "done!" 确认

### 3. 上传脚本到 NAS

```bash
sshpass -p 'hermes' scp -o StrictHostKeyChecking=no \
  /tmp/nas_config_update.py hermes@192.168.9.100:/tmp/nas_config_update.py
```

### 4. 执行脚本

```bash
sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100 \
  "python3 /tmp/nas_config_update.py"
```

### 5. 验证关键配置

```bash
sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100 \
  "grep -A3 '^model:' ~/.hermes/config.yaml && grep -A5 'volcengine-coding-plan:' ~/.hermes/config.yaml"
```

### 6. 重启 Gateway

```bash
sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100 \
  "systemctl --user restart hermes-gateway && sleep 2 && systemctl --user status hermes-gateway --no-pager | head -15"
```

### 7. 检查日志无报错

```bash
sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100 \
  "journalctl --user -u hermes-gateway --since '1 min ago' --no-pager | tail -20"
```

### 8. 清理临时文件

```bash
# NAS 上
sshpass -p 'hermes' ssh -o StrictHostKeyChecking=no hermes@192.168.9.100 \
  "rm /tmp/nas_config_update.py"
# 本地
rm /tmp/nas_config_update.py
```

## 常见问题

### Gateway 重启后挂死

**原因**：安全拦截后强行 restart 导致 draining→KILL
**解决**：手动 SSH 执行 `systemctl --user reset-failed hermes-gateway`，然后再 restart

### 飞书连接不上

检查日志中是否有 `feishu connected` 字样。飞书 app ID: `cli_a952164c75381bdf`

### 配置不生效

Gateway 配置变更必须重启 gateway 才生效。仅改文件不会热加载。
