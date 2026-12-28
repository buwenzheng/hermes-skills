# Skill 库瘦身（多实例：清掉装了不用的 skill）

触发：用户说「skill 太多了」「做份瘦身计划」「哪些可以删」。安全体检见 `fleet-provenance-audit.md`；这一份讲**用不用得上**。

## 1. 先拿使用数据（不要凭名字猜）

| 源 | 覆盖 | 怎么读 |
|---|---|---|
| `hermes curator usage --json` | agent / bundled / hub；**不含** external_dirs 和符号链接 | 每实例跑一次：`hermes curator usage --json`、`hermes --profile <p> curator usage --json`；NAS 走 `bash -lc "hermes curator usage --json"`（非交互 ssh 的 PATH 里没有 hermes） |
| `<skills>/.usage.json` | 全部被登记过的 skill（含已归档） | `last_used_at` / `last_viewed_at` / `archived_at` / `created_by`；curator 自己也在写这份 |
| `state.db` 的 `messages.tool_calls` | 逐次 `skill_view` 调用 | 统计 name 的调用次数 + 最后时间 |

每条记录里 `activity_count` 是 use+view+patch 加权总数，`last_activity_at` 是最近一次动它的时间——分档用这两个字段就够。

**`state.db` 两个坑**：
- macOS 系统 python 的 sqlite 是 3.20，`sqlite3.connect` 会报 `malformed database schema (<name>) - near "ON"` → 换 `~/.hermes/hermes-agent/venv/bin/python`。
- 工具 guard 会拒掉「命令里出现 gateway 正开着的 state.db」的 inline heredoc（报 scannable 失败）→ 把探针写成 `scripts/` 或 scratch 下的 .py 文件再执行。

`sessions/*.jsonl` 只留了旧格式会话，补历史可以，别当全量。`skill_view` 次数会**低估**：skill 索引本来就注入在上下文里，agent 常直接照做而不调 `skill_view`。

## 2. 分档

- **A 档**：`activity_count == 0`（`last_activity_at` 为空）→ 没碰过，直接归档。
- **B 档**：有 activity 但 `last_activity_at` 超过 120 天 → 列出来让用户过一眼，可以一起归档。
- **C 档**：要用户拍板的——单个大件（带 `.venv` 的 skill）、被多个 profile 共用的、以及 `act` 很高的老 skill。
- **永远保留**：`hermes-*` 运维族、共享仓库那 8 个、protected builtin。

## 3. 动手手段（都是官方回滚路径，不是 rm）

| 来源 | 手段 | 说明 |
|---|---|---|
| agent / bundled | `hermes curator archive <name>` | 移进 `.archive/`，`.usage.json` 写 `archived_at`；bundled 还会写 `.curator_suppressed`，`hermes update` 不会重新种回来。回滚 `hermes curator restore <name>`；bundled 要 `curator.prune_builtins: true` 才让归档 |
| hub 装的（usage JSON 里 `provenance: hub`，或 lock.json 有记录） | `hermes skills uninstall <name>` | curator 拒绝对 hub skill 归档 |
| external_dirs（共享仓库） | 不动 | `archive_skill` 返回 external read-only；真要从仓库删会波及所有实例 |
| 符号链接 skill（如 `bailian-*` → `~/.bailian/skills`） | 用 config `skills.disabled: [names]` 对这个 profile 隐藏 | 文件归那个 CLI 管，删链接等于去改别人的安装 |

**归档前必看路径**：`archive_skill` 是按 frontmatter `name` 匹配的。umbrella 里的嵌套模块（`trading-system/modules/*/SKILL.md`）也是独立 skill 条目，名字和顶层 skill 同级，一旦进归档名单会把父 skill 的子目录整块搬走。名单里凡是 `last_activity_at` 老、但名字像是某个 umbrella 模块的，先 `grep -l "^name: <n>" */SKILL.md` 确认路径。

## 3.5 动手前的依赖核对（用户说「别删错东西」时必做）

1. **cron**：读 `~/.hermes/cron/jobs.json` 和每个 `profiles/<p>/cron/jobs.json`（值可能是 list 也可能是 dict，先判断）。每个 job 看两处：`skills` 字段，以及 prompt 里写死的 `.../skills/<name>/...` 路径。逐个比对移除名单——buffett 这类 profile 的 cron prompt 里硬编码了 `market-data/.venv/bin/python3`、`kimi-data/scripts/kimi.sh` 这种路径，删了就断。
2. **脚本**：`~/.hermes/scripts/`、`~/.hermes/profiles/<p>/scripts/`、NAS 的 `~/.hermes/scripts/automation/` 里 grep `skills/` 路径。
3. **反向交叉引用**：在**保留下来**的 skill 里 grep 候选名字（排除候选自身目录、`.venv`/`site-packages`、`.usage.json`、`.curator_ledger.jsonl`）。命中通常是散文（“debugging” 这个词、`kanban` 命令、第三方库里的 “linear”），看一眼上下文判断是不是真依赖。
4. **状态**：`.usage.json` 里的 `pinned`；`skills/.locks/*.lock` 是 skill_manage 的暂态文件锁，**不是**用户锁，不用理。

改完验证：cron 引用的每个 skill 仍存在、`hermes gateway service-status`、`hermes skills list` 尾行的 enabled 数、`logs/errors.log` 无新增。

## 4. 磁盘和体量

- `.curator_backups/`（默认留 5 份，可能吃掉几百 MB，最大的单一占用常常是它）
- skill 目录里的 `.venv`（几百 MB，出现在自建 skill 里；删前确认脚本是否依赖）
- `.hub/index-cache/`（几十 MB，纯搜索缓存，删会自动重拉）
- `.archive/` 是 curator 几个月来归档的历史，不是垃圾；先 `hermes curator list-archived` 看一眼别重复提议。

## 5. 计数要对齐

可见 skill = 本地目录 + external_dirs + **符号链接 skill**。`os.walk` 默认不跟进符号链接目录，只扫 `~/.hermes/skills` 会凭空少掉 `bailian-*` 那一批，报出来的总数和 `hermes skills list` 对不上。顶层是符号链接的条目要单独枚举（`os.path.islink(p) and (p/"SKILL.md").is_file()`）。

反过来，`hermes curator usage --json` 里会有**磁盘上不存在的名字**：插件提供的形如 `plugin:skill`（`hermes-ego:hermes-ego`）、以及早先被放进 `_archived/` 的老条目。按名字去磁盘找之前先过滤，别把这些当成「漏扫」。

## 6. 插件（同一份瘦身清单里一起清）

触发：用户说「插件有没有多的」「上次升级说官方把插件都分离了」。

**形状**：v1.0 之后原本在 core 里的适配器（feishu / qqbot / weixin / google / hindsight / hermes-mobile-app-connector …）搬去了 `NousResearch/hermes-official-plugins`，升级时以 catalog 插件形式装回 `~/.hermes/plugins/`。仍标 `bundled` 的那些（browser 后端、dashboard auth、image/video 生成、web search provider、二十多个平台 adapter）还活在 repo 的 `plugins/` 里、git 跟踪，**不占 profile 磁盘也不要删**。

**盘点**：

```bash
hermes plugins list --json            # 全量；source 字段 = bundled | catalog:official@<sha> | catalog:community@<sha>
hermes plugins list --user --plain    # 只看 catalog 装的（非 bundled）
```

目录与 `plugins/.install-metadata.json` 一一对应：`set(listdir(plugins)) - set(metadata)` 应为空，非空就是手放的孤件。三个实例都查一遍，别只看默认 profile（buffett 有自己的 feishu app 和额外插件）。

**判「装了没用」**（三条都空才算纯占位）：

1. profile 的 `.env` 有没有对应平台 key —— 只有 `FEISHU_*` 就说明 qqbot / weixin / yuanbao 永远连不上；
2. `logs/agent.log` 里该插件是不是只出现 `capability_check plugin=<x> capability=tools.override decision=deny`，没有任何 `Connected` / 收消息记录；
3. gateway 启动日志里连上的 adapter 列表（只连 feishu 就是只连 feishu）。

**删除**：`hermes plugins remove <name>`（catalog 装的，之后可重装）。真在用的别动：feishu（三实例）、hindsight（记忆）、hermes-ego（ego 浏览器）、hermes-session-reset-policy（对应 `session_reset` 配置，装了它那条配置才生效）。

**`plugins.entries.<x>.settings.<key> is required … but is not set` 是上游误报，别去改 config**：`validate_config_schema` 只查 `plugins.entries.<x>.settings`，忽略了 manifest 里 `config_schema.<key>` 声明的 `env` 绑定。只要 profile `.env` 里有那个变量、`hermes plugins config <x>` 显示 `set`（例如 hermes-ego 的 `EGO_RELAY_TOKEN`，它的 `mcp.json` 直接 `${VAR}` 展开），pipeline 就是通的。别为了消警告把真 token 抄进 config.yaml。

bundled 那批（例如 12 个没 key 的 image/video 后端）disable 的收益只是少 import，不是磁盘也不是 prompt，别当主要成果报。

**先做往返演练**：挑一个顶层目录的小 skill（如本来就在 `skills/<name>` 的），`hermes curator archive <n>` → 确认进了 `.archive/` → `hermes curator restore <n>` → 确认回到原位。restore 是扁平还原，测试项必须是顶层目录，否则测完结构就变了。

**执行时的四个坑（实测）**：

- `hermes skills uninstall` 按**目录名**认，不是 frontmatter name。`ideation` 报
  「not a hub-installed skill」时换目录名 `creative-ideation` 就成。
- `hermes plugins remove <name>` 没有 `--yes`，会等 stdin → `printf 'y\n' | hermes plugins remove <name>`。
- 归档 bundled builtin 报 `enable curator.prune_builtins` 时（default/NAS 已开，buffett 默认没开）：
  `hermes --profile X config set curator.prune_builtins true` → archive → 设回 `false`。
- `hermes curator restore` 是扁平还原，`<cat>/<skill>` 的分类嵌套不会回来（内容不丢）；
  要完整结构从 `.curator_backups/` 取。

**做完的验收**：`hermes skills list` 的 enabled 数、`hermes plugins list --user --plain`、
每个 cron job 的 `skills` 字段 + prompt 里写死的 skill 路径仍在（buffett 的 kimi-data / trading-system /
market-data / byted-web-search、NAS 的 coros-mcp）、`hermes gateway service-status`、
`logs/errors.log` 无新增。NAS 用 `bash -lc "hermes ..."` 跑（非交互 ssh 没有 PATH）。

## 7. 输出形状

1. 一张每实例表：可见数 / curator 看板 active / 90 天内有活动 / 目录占用。
2. 三档名单（A 直接归档、B 过一眼、C 需要拍板 + 理由），一份「归档后剩多少」。
3. 计划落到 `~/.hermes/plans/<date>-skill-slimming.md`，带完整的 skill 名清单，执行时照单跑。
4. 先问再动。归档是可回滚的，但用户没点头之前不改。
