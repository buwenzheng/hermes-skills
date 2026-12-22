# PUBLISHED.md 重复 commit 问题

## 问题描述

`s publish_skill.py` 每次运行会分两次 push：
1. 主内容（skill 文件 + README）→ push
2. PUBLISHED.md 更新 → commit + push

如果脚本被中断或重复运行，每次都会产生新的 `chore: update PUBLISHED.md for <skill>` commit，导致 `PUBLISHED.md` 中同一 skill 出现多条重复条目。

## 根因

脚本在 Step 5 无条件执行 write → commit → push，不判断内容是否真的发生了变化。

## 修复方案

在 `update_published_md()` 函数中，内容写入前先比较新旧内容：

```python
current_content = published_path.read_text() if published_path.exists() else None
content_changed = current_content != new_content

if content_changed:
    published_path.write_text(new_content)
    run(['git', 'add', 'PUBLISHED.md'], ...)
    run(['git', 'commit', '-m', ...], ...)
    push2 = subprocess.run(['git', 'push', 'origin', default_branch], ...)
else:
    print("  ✓ PUBLISHED.md 无需更新（内容相同）")
```

只有内容真正变化时才 write + commit + push，避免重复 commit。

## 清理已有重复

如果 PUBLISHED.md 已有重复行，手动去重：

```bash
cd ~/hermes-work/default/hermes-skills
# 查看重复行
grep -n "qoder-cli" PUBLISHED.md

# 编辑器中去重，只保留每条 skill 的最新一条
# 格式：| skill-name | version | date | commit |
```

## 预防

修复后的脚本不会再产生重复 commit。但脚本运行两次仍会产生两个 commit（第二个会检测到内容相同而跳过 push，commit 也随之跳过）。