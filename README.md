# Hermes Skills

[Hermes Agent](https://github.com/nousresearch/hermes-agent) 自定义技能仓库。

## 现有技能

| Skill | 版本 | 说明 | 分类 |
|-------|------|------|------|
| [automation-hub](./skills/automation-hub) | 1.2.3 | 家庭 NAS 自动化任务管理中心。管理所有定时脚本、签到、监控、汇总类任务。 包含命名规范、任务清单、脚本模板。创建 cron job、定... | devops |
| [chsrc](./skills/chsrc) | 1.0.1 | chsrc 换源工具，通过自动测速为各种编程语言/OS/软件切换到国内最快镜像源 | productivity |
| [cursor-cli](./skills/cursor-cli) | 2.0.0 | Use when the user asks to delegate coding tasks to Cursor CLI, run Cu... | coding-agent |
| [hermes-config](./skills/hermes-config) | 1.6.0 | Use when modifying Hermes Agent configuration, including adding provi... | hermes |
| [music-tag-web-mcp](./skills/music-tag-web-mcp) | 1.0.2 | Use when querying or editing music file metadata (tags, genres, title... | media |
| [qoder-cli](./skills/qoder-cli) | 1.0.1 | Use when the user mentions qodercli, qoder cli, AI coding assistant, ... | coding-agent |
| [skill-audit](./skills/skill-audit) | 1.2.0 | Use when the user asks to audit, scan, or review a local Hermes skill... | productivity |
| [skill-publisher](./skills/skill-publisher) | 2.5.0 | Use when the user asks to publish, push, push skill, 提交, 发布, 推送, 上传, ... | productivity |



## 使用方式

**方式 A（推荐）：external_dirs 直接挂这份仓库的 clone，改完 commit/push，各实例 `git pull` 即同步**

```bash
git clone https://github.com/buwenzheng/hermes-skills.git ~/hermes-skills
```

```yaml
# ~/.hermes/config.yaml（每个 profile 各一份）
skills:
  external_dirs:
    - ~/hermes-skills/skills
```

- external_dirs 里的 skill 对 curator 只读；用户发起的 `skill_manage` 编辑会就地改 clone，改完就是 git diff → commit/push。
- 本地 `~/.hermes/skills` 里的同名副本优先级更高，会遮蔽这里 → 迁移时记得删掉旧副本。
- 细节见 `skills/hermes-config/references/sharing-skills-across-instances.md`。

**方式 B：一次性复制安装（不会跟随仓库更新）**

```bash
hermes skills install buwenzheng/hermes-skills/<skill-name>
# 或使用 tap
hermes skills tap add buwenzheng/hermes-skills
```

## 提交新技能

1. 在 `~/.hermes/skills/<分类>/<技能名>/` 下创建 skill
2. 确保包含有效的 `SKILL.md`（含 frontmatter）和 `README.md`
3. 运行 `skill-audit` 审核通过后，用 `skill-publisher` 发布

## 仓库结构

```
hermes-skills/
├── README.md
├── PUBLISHED.md          # 发布记录
├── .gitignore
└── skills/               # tap 搜索目录
    ├── <skill-name>/
    │   ├── SKILL.md
    │   └── README.md
    └── ...
```

## 安全说明

发布前所有技能都会经过 `skill-audit` 敏感信息扫描，详见 [skill-publisher](./skills/skill-publisher)。
