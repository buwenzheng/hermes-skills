# 全库 / 多实例 skill 供应链体检

触发：skill 市场投毒类新闻出来之后用户问「我们受影响吗」，或者要一次性排查所有实例的 skill 来源。

核心判断：Hermes 的 skill 是「指令文档 + 可选脚本」，不会在加载时自动执行，风险路径只有一条——**从社区市场（skills.sh / clawhub / 第三方 GitHub）装过东西**。所以顺序永远是：先查来源（便宜、决定性），再扫内容（补漏）。

## 1. 定范围

每个实例的根目录都要扫，缺一个就不能下结论：

| 实例 | 根目录 |
|---|---|
| Mac default | `~/.hermes/skills` |
| Mac profile `<name>` | `~/.hermes/profiles/<name>/skills` |
| 共享 external_dir | `~/hermes-skills/skills` |
| NAS（ssh） | 同上路径，另外也要扫 `~/.hermes/profiles/*/skills` |

先 `ls ~/.hermes/profiles` 看有没有被遗忘的 profile（空 skills 目录也算扫过）。

## 2. 查来源（先做这一步）

- `<root>/.hub/lock.json` 的 `installed[*]` 有 `source` / `trust_level` / `identifier` / `installed_at`。**只有 source != `official` 的条目需要人工看**。
- `hermes skills list` 的 Source 列：`official` / `builtin` / `local` / `external`。`local` 只说明「没走 hub」（本地生成、curator 合并、或手工搬进来），**不是安全背书**，这些照样要扫内容。
- **lock.json 可能有死记录**：skill 目录已被删，条目还在。报告里点出来（一条残留记录，不构成活跃风险），要清理先问用户，别顺手改。
- `.hub/index-cache/` 里的 `clawhub_catalog_v1.json` / `browse_sh_catalog.json` / `hermes-index.json` 是**搜索缓存**（几十 MB 目录数据），不代表安装过，别当证据误报。
- **区分官方 optional 与自制**：把本地 skill basename 集合跟 `~/.hermes/hermes-agent/skills` 和 `~/.hermes/hermes-agent/optional-skills` 做差集。剩下的通常是 curator 合并出来的 umbrella（`comms-tools`、`productivity-tools`、`debugging`、`ml-tools`…），在报告里一句话说明来源即可，不用报警。
- `.curator_ledger.jsonl` 只记最近会话的改动（很少几个 skill），**不能**用来证明其余 skill 的来源，别拿它当覆盖证据。
- 共享仓库自己写的 skill（tap 指向自家仓库）即使 lock 里 `source` 写着 skills.sh 也不是第三方，看 identifier / 仓库名再下结论。

## 3. 扫内容

```bash
python3 scripts/fleet_scan.py <root>          # 本地每个实例各跑一次
# NAS：scp 脚本过去原样跑；profile 目录单独再跑一次
```

输出：skill 数、文件数、lock 来源分布、非 official 条目、各类命中（带文件+行号，截前 12 条）、脚本里引用的域名集合、最近改动的 skill。

判断要点：
- **域名只看可执行文件**（`.py/.sh/.js`）。文档里上万条 URL 没有信息量；把 scripts 里出现的域名集合列出来逐个过，是整批扫描里信噪比最高的一步。
- 管道执行、解码执行、凭据路径这几类模式的命中绝大多数是官方 README 里的安装命令（包管理 / CLI 安装器），或者是为绕工具 guard 的已知自用写法——**看上下文和所在文件，不要数命中数**。
- 真该警觉的组合：`scripts/` 下的脚本把本地凭据或会话数据打包发到外部 HTTP、以编码形式藏可执行内容、SKILL.md 里出现给 agent 的隐藏指令（叫它不要告诉用户 / 忽略先前指令）。
- 也要看有没有 `hooks/` 目录或可执行入口——skill 正常不挂钩子，出现就要人工读。

## 4. 顺手看其他 AI 工具

真正读 skills.sh 目录的是 Claude Code / Codex / OpenClaw / Cursor 那一系。看一眼 `~/.claude/skills`、`~/.codex/skills`、`~/.openclaw/skills`、`~/.cursor/skills`、`~/.bailian/skills`，并找有无 marketplace 安装记录（含 skills.sh / clawhub 字样的 lock 或 state 文件）。

## 5. 报告形状

1. 第一行给结论：有没有、受不受影响。
2. 一张每实例表：skill 数 / hub 装的 / 第三方来源数。
3. 来源说明：hub 里全是 official/builtin，其余是 bundle + optional-skills + 自己仓库 + 本地生成。
4. 命中处理：哪些是文档安装命令、哪些是自用脚本、为什么无害（列域名或一句「全是官方/公开 API」）。
5. 一两条可操作建议：装前 `hermes skills inspect`、装后 `hermes skills audit`、tap 只留自己的仓库、清理残留 lock 条目（问过再做）。

## 陷阱

- **别把 `.venv` / `site-packages` / `node_modules` 算进扫描**。有的 skill 目录自带 Python venv，几千个第三方库文件会把命中堆到几百条，真正的信号被淹掉。`fleet_scan.py` 已跳过。
- **文档里的安装命令不是 payload**。判断看文件位置：`scripts/` 下的才算可执行路径。
- **index-cache 是数据不是安装**：缓存里有 clawhub 目录说明只是搜过，不代表装过。
- **符号链接 skill 不会被 `os.walk` 展开**：`~/.hermes/skills/bailian-*` 是指向 `~/.bailian/skills/*` 的链接，只扫本地目录会少一批，总数跟 `hermes skills list` 对不上。单独把「顶层是符号链接且带 SKILL.md」的条目列出来，按 CLI 来源（bailian）记一笔，不当第三方市场。
- **lock 死记录 ≠ 活跃风险**：目录删了但 lock 还在，报告里写一行，等用户点头再清（`hermes skills uninstall <name> --profile <p>`）。
