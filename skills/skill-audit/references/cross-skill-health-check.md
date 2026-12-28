# Cross-Skill Health Check (多 Skill 综合质评)

批量扫描仓库内所有 skill，按统一维度评分，发现系统性问题和质量趋势。
适用于定期巡检、发布前统检、或评估整个 skill 仓库的健康度。

## When to Use

- 用户说"给我做一次综合评估"、"看看仓库里所有 skill 的质量"
- 发布新 skill 前想了解现有 skill 的基线水平
- 季度/月度巡检 skill 仓库健康状况

## Methodology

### Step 1: 批量扫描

对仓库内每个 skill 跑一次 `audit_scan.py`（通过 cwd 模式或软链接）：

```bash
# cwd 模式（不传参数 = 扫当前目录）
SKILLS_ROOT="/path/to/skills"
for skill in $(ls "$SKILLS_ROOT"); do
    python3 audit_scan.py 2>/dev/null || true
    echo "---"
done
```

记录每个 skill 的：敏感信息(PASS/FAIL)、禁止文件(PASS/FAIL)、Frontmatter(✓/✗)、README(✓/✗)、正文结构(✓/✗)

### Step 2: 多维评分

按 9 个维度打分（每项 1-2 分，满分 12）：

| 维度 | 分值 | 检查方法 |
|------|------|---------|
| `## INT` / `## 初始化` | 2 | 正文中有初始化的引导步骤 |
| `## When to Use` / `## 何时使用` | 2 | 触发条件描述 |
| `## Common Pitfalls` / `## 避坑` | 2 | 常见错误和踩坑经验 |
| README.md 存在 | 1 | 仓库 README 用于描述性展示 |
| `required_environment_variables` | 1 | 声明了环境变量（如有必要） |
| `related_skills` | 1 | frontmatter 有关联 skill 声明 |
| `tags` / `metadata.hermes.tags` | 1 | 标签分类 |
| references/ 目录有文件 | 1 | 有参考资料、模板或脚本 |
| scripts/ 下有 .py/.sh 文件 | 1 | 有可执行的脚本代码 |

> **注意关于 section 名称的匹配**：用中英文混合匹配。`## 避坑` 是合法 pitfalls 章节，`## Installation` 可作为 INT 章节替代，`## 安装` 也是。不要只搜英文关键词。

### Step 3: 模式分析

扫描完所有 skill 后，识别系统性模式：

- **共性缺失**: 多个 skill 都缺同一个字段（如 category、related_skills）→ 模板问题
- **结构退化**: 发完即弃，再无更新 → 维护频率问题
- **峰值异常**: 某 skill 特别长 OR 特别短 → 检查是否过度膨胀或过于精简
- **版本滞后**: 远程版本远落后于本地 → 忘记发布了

### Step 4: 输出报告

格式化输出，按评分排序，包含评分、重点问题、修复优先级：

```
=== Cross-Skill Health Check ===
仓库: xxx
扫描时间: yyyy-mm-dd

一、全景评分
Skill A    12/12 ████████████   ✅ 标杆
Skill B     8/12 ████████░░░░   ⚠️ 缺 category + related_skills
Skill C     5/12 █████░░░░░░░   ❌ 缺 Int/Trigger/Pitfalls

二、共性问题
- 7/9 skill 缺 category 字段 → README 显示为 uncategorized
- PUBLISHED.md 有 4 条重复记录 → 需去重

三、优先修复建议
🔴 [高] Skill C: 补充 Init 章节（影响新用户上手）
🟡 [中] 批量补 category（7 个 skill，各加一行）
🟢 [低] PUBLISHED.md 去重
```

## Pitfalls

1. **不要只搜英文关键词做章节检测** — `## 避坑` 和 `## 初始化` 都是合法的中文章节名。善用 `any(s in sections)` 配合多语言关键词列表。本次会话中曾因此误报 chsrc 缺失 pitfalls。

2. **audit_scan.py 的路径问题** — 脚本默认在 `~/.hermes/skills/<name>/` 下找 skill。扫 GitHub 仓库里的 skill 时，要用 cwd 模式（cd 到 skill 目录后不传参数跑脚本），或者软链接到 `~/.hermes/skills/` 下。直接用仓库路径传参数会报"目录不存在"。

3. **评分脚本章节匹配要全面覆盖** — 检查 Init 时覆盖 `## 初始化`、`## INT`、`## Installation`、`## 安装`。检查 Pitfalls 时覆盖 `Common Pitfalls`、`常见陷阱`、`避坑`、`Common Errors`、`pitfalls`。检查 Trigger 时覆盖 `When to Use`、`何时使用`、`触发条件`、`触发`。

4. **评分只反映结构完整性，不代表内容质量** — 一个 12/12 的 skill 可能内容老旧，一个 5/12 的实用 skill 可能行数最少但功能聚焦。评分结合行数、提交次数、实际使用频率综合判断。

5. **嵌套 SKILL.md 会被注册成独立 skill** — 父 skill 目录里任何子目录带 SKILL.md（如 `trading-system/modules/*/SKILL.md`）都会出现在 `hermes skills list`（Source 列显示父 skill 名）并占索引名。巡检时发现大量这种条目→ 逐个判断是否真需要独立入口，低频的折叠回 module 文档或归档。

6. **旧快照 / `.bak` / 一次性整改报告要移进 archive** — `full-skill-before-optimization-*.md`、`*.bak-*`、`reports/` 里的一次性整改计划与现行规则混放时，grep 会把过时内容当现行规则读（e.g. 已退役的 WebBridge 步骤）。统一移到 `references/archive/` 或 `reports/archive/`，并同步删掉 SKILL.md 里指向旧路径的引用。

## Reference

- `hermes-skill-standard.md` — skill 结构规范
- 本 skill 的 `SKILL.md` — Step 2 (LLM 深度审核) 的审核维度