# 多实例共享自用 skill（external_dirs 路线）

适用：同一个自用 skill 要在 Mac default / Mac buffett / NAS 等多个 Hermes 实例上都能用。

## 机制（源码核实，agent/skill_utils.py）

- 配置：`skills: external_dirs: [~/path/to/clone/skills]`。条目支持 `~` 和 `${VAR}` 展开，相对路径按 HERMES_HOME 解析；**目录不存在会被静默跳过**（`logger.debug`），不会报错——配完先确认路径存在。等于本地 skills dir 的条目会被忽略。
- 查找优先级（tier，数值低者胜）：项目 skill > 本地 profile skills dir > `skills.create_dir` > `skills.external_dirs`。
  - 同名时高 tier 遮蔽低 tier：**本地旧副本会把共享版本遮掉**（隐藏 + 只警告一次）。
  - 同一 tier 内两个不同内容的同名 skill → 拒绝对待（ambiguous），不猜；完全相同的副本取路径最浅的。
- 扫描是递归的（`iter_skill_index_files` = rglob），所以 external 目录里可以保留 `skills/<category>/<name>/` 的嵌套结构；`.git` `.github` `.hub` `.archive` `.curator_backups` `.locks` `.venv` `venv` `node_modules` 会被跳过。
- **external 对自动维护只读**：curator / background review 的删除与归档 guard 会检查 `is_external_skill_path` 并拒绝（"externally owned and read-only to autonomous curation"）。
- **用户发起的 `skill_manage` 编辑是就地写**：`_find_skill()` 遍历 `get_all_skills_dirs()`（本地在前，external 在后），所以编辑 external skill 会直接改 clone 里的文件——正好形成 git diff，改完 commit & push 即同步。
- 指向 external 的 mutation 不会在本地复制一份（测试覆盖：in place, without duplicating to local）。

## 推荐形态：仓库单一真相源 + 每台一个 clone

```bash
# 每台机器一次
git clone git@github.com:<user>/hermes-skills.git ~/hermes-skills
# config.yaml（每个 profile 各一份）
# skills:
#   external_dirs:
#     - ~/hermes-skills/skills
```

- Mac 上 `git clone/push` 直连 github 可能长时间无响应：本地 `127.0.0.1:7890` 有代理时逐条命令带 `git -c http.proxy=http://127.0.0.1:7890 clone|push`（不写全局）；push 认证用 `credential.https://github.com.helper = !gh auth git-credential`，不要在 remote URL 里嵌 token。NAS 上的 clone/pull 不需要代理。
- Mac 上 default 和 buffett 共用同一个 clone（同一份路径写进两个 config）。
- 同步：`git pull --ff-only`。NAS 用 no-agent cron 每天拉一次，Mac 手动或并进现有脚本——不用 launchd、不引新服务。
- 改 skill：直接 `skill_manage` 改（落到 clone 里），然后 `git -C ~/hermes-skills commit/push`。
- 私有/实验性 skill 留在 `~/.hermes/skills`，自动遮蔽 external，互不干扰。

## 迁移时必须清掉本地副本

本地副本（`hermes skills install` / tap 装的、或早先复制的）tier 高于 external，不清掉就永远是旧版在跑：

```bash
echo y | hermes skills uninstall <name>   # 会问 Confirm [y/N]，非交互要管道给 y；或直接删 ~/.hermes/skills/**/<name>/
```

只 `rm -rf` 目录不做 uninstall 会留下 `.hub/lock.json` 里的安装记录：`hermes skills list` 仍显示旧 source（`skills.sh` / `url`）而不是 `external`，看着像没生效。每个 profile 有自己的 `.hub/lock.json`，要分别 uninstall（buffett 的 hermes-config 就是从 skills.sh 装的，得在 buffett 上再 uninstall 一次）。

## 为什么不把 hub/tap install 当共享机制

- `~/.hermes/skills/.hub/taps.json` 只是登记仓库路径供 `hermes skills install` 搜索；`.hub/lock.json` 的 `installed` 记录显示安装是**按 URL 复制一份**进本地 skills dir（`source: url` / `official`，带 content_hash）。没有回连，更新只能重新 install → 各实例各自长。
- 逐 skill symlink（如 `~/.hermes/skills/bailian-*`、`ego-browser` 的做法）也能被加载，但目录里真假混在一起、每台每 skill 一条链，且按本地 skill 对待；一次 external_dirs 配置更干净。
- 同步盘（iCloud 等）跨不到 Linux NAS。

## 漂移审计（比对各实例的用户 skill）

只比「用户自己写的」：排除 `.bundled_manifest` 里的名字（bundled）和 `.hub/lock.json.installed` 里的名字（hub/official 上游），剩下的同名 skill 才是自维护的。

```python
# 对每个实例 walk 技能目录，跳过 .archive/.curator_backups/.hub/.locks
# 取 os.path.basename(dirname(SKILL.md)) 为 name，md5(SKILL.md) 为 hash
# 只打印出现在 >=2 个实例的名字；hash 不一致标 DIFF
```

NAS 端用 `sshpass -p … ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password hermes@192.168.9.100`（见 hermes-config 的多 Agent 同步节）跑同样的 find+md5sum。

DIFF 项需要用户裁定以哪台为准再入库——不要自行挑一份当基准覆盖其它实例。


## 合并分叉副本（union merge）

同一 skill 在多实例内容不同时，**不要整目录覆盖**——先按 `####` 小节切块做并集，再回写仓库：

1. **选基准 = 最全的那份**，缺失节从其他实例搬来、按 `#### N.` 续编在文末。**保留基准的编号**：正文里的 `见 #14`、`（见 #25）` 这类交叉引用按基准编号写的，重排就会指错。两边同号不同题的节（如各有 `#### 15.`）不要动基准编号，给搬来的节新号。
2. **按标题去重**：标题相同 = 同一节，保留基准那份；只有标题不同才搬。搬完列出所有 `####` 标题和基准逐一对照，确认没丢节。
3. **替换整节的正则要停在 `^#{2,4} `（或 `^---`）**，不能只写 `(?=^#### )`——如果这节后面跟着 `## 已知 Provider 配置速查`、`## 调试命令速查` 这种 `##` 段落到下一个 `####` 之前，`(?=^#### )` 会把中间整段一起吞掉（表现为文件骤短、段落消失）。每个替换后断言「长度变化合理 + 关键标题还在」。
4. **`re.sub`/`re.subn` 的 replacement 传 lambda，不要传裸字符串**：搬来的节里有反斜杠（Windows 路径、正则、`\s`），裸字符串会被当转义序列处理、甚至报 bad escape。`re.subn(pat, lambda m: block, text)` 并断言 count == 1。
5. **先修坏再合并**：基准文档可能被以前的手工编辑弄坏（表格截断、正文掉进 `## 更新日志`、重复编号、空壳小节）。坏掉的段落改写成正常小节或删掉，别把坏结构一起并进来。
6. **代码/脚本文件按「哪份更晚改」取一份**（mtime + 版本），但**方案文档里写明的硬性检查不要跟着对方删**：例：`audit_scan.py` 的 `REQUIRED_CONTENT_SECTIONS` 在 SKILL.md 里是必填标准，NAS 副本把它删了；合并应保留仓库那份，只并入对方的增量（`'pitfalls'` 关键字）。判断依据是文档写的标准，不是文件时间。
7. **取别台的工作副本**：`sshpass … ssh host 'cd <dir> && tar czf - --exclude=__pycache__ .'` 拿到 tar 流本地解包，比 `scp -r` 稳、能一次排掉 `__pycache__`。注意 `tar` 只要有成员不存在就整体非 0 退出（其余成员已写入）——列一下 `tar tzf` 确认。

```python
# 判定「本地是否还有遮蔽副本」：walk 各实例 skills 目录，basename(dir) 落在仓库 skill 名集合里且含 SKILL.md → 仍被本地遮蔽
# 核对方式不止目录：hermes skills list 的 Source 列（external / local / url / skills.sh）
```

## 当前落地状态（本机三实例）

- 三个实例都已配置：Mac `~/.hermes/config.yaml`、buffett `~/.hermes/profiles/buffett/config.yaml`、NAS `~/.hermes/config.yaml` 的 `skills.external_dirs` 都是 `~/hermes-skills/skills`。
- Mac 与 NAS 各有一份独立的 clone（`~/hermes-skills`）；Mac 的 default 和 buffett 共用同一份。NAS 的 `~/hermes-work/default/hermes-skills` 是 skill-publisher 的工作目录，**不要**和共享 clone 混用（publish 流程会 pull/提交，脏工作区会互相干扰）。
- 同步：NAS 上 `maint_skills_sync`（no-agent cron，`0 7 * * *`，脚本 `~/.hermes/scripts/automation/maint_skills_sync.sh`）每天 `git pull --ff-only`，有更新才推群消息；Mac 手动 `git -C ~/hermes-skills pull --ff-only`。
- 迁移时删掉的本地副本已打包在 `~/.hermes/skill-backups/`（Mac）和 NAS 的 `~/skill-backups/`。
- 检查遮蔽：`hermes skills list` 的 `Source` 列应为 `external`；还是 `local`/`url`/`skills.sh` 就说明本地还有副本在遮挡。`hermes skills uninstall <name>` 会清掉 `.hub/lock.json` 记录（buffett 的 hermes-config 就是从 skills.sh 装的，删目录后仍显示 skills.sh，必须 uninstall）。
- 判新旧顺序：同一 skill 在多实例出现不同内容时，先看 `version`，再看 mtime，再看已发布版本；**不能只看版本号**（automation-hub 仓库是 1.2.1 但表比 NAS 1.2.0 旧，NAS 才是实机 cron 真相）。
- 改名注意：目录名与 frontmatter `name` 不一致会导致跨实例重名（`skills/music-tag-web` 里其实是 `music-tag-web-mcp`），已改齐。

## 脏工作区导致 maint_skills_sync 失败（pull --ff-only abort）

**症状**：cron 输出 `error: Your local changes to the following files would be overwritten by merge:` + 文件列表，`Updating <old>..<new>` 结尾。重试 3 次结果一样——这是本地状态问题，重试无用。

**原因**：`skill_manage` 改 external skill 是就地写 clone（见上文），改完没 commit；GitHub 那侧同一文件也有新提交。

**处理（按序）**：
```bash
cd ~/hermes-skills
git status --short                                   # 哪些文件脏
git log --oneline -3 origin/main
git diff HEAD origin/main -- skills/<x>/SKILL.md     # 先看远端改了哪段，避免冲掉别人的内容
git stash push -m unresolved -- skills/<x>/SKILL.md
git pull --ff-only
git stash pop                                        # 改的是不同小节会自动合并；真冲突再手解
git add skills/<x>/SKILL.md && git commit -m "docs(<x>): ..."
hermes cron run <job_id>                             # 输出 Ran now: succeeded. 才算过
```

**坑**：
- `git commit` 报 `Author identity unknown`：clone 里没配 user.name/email。从仓库历史补齐，只设仓库级不动全局：`git config user.name "$(git log -1 --format='%an')"`、`git config user.email "$(git log -1 --format='%ae')"`。
- **NAS 的 clone 是 pull-only 形态**：remote 走 HTTPS 但没配 credential helper / `.git-credentials`，push 报 `could not read Username for 'https://github.com'`（直连 github 常超时；带 `http_proxy=http://127.0.0.1:7890` 能连上但照样没凭据）。此时 commit 只在本机（`git status -sb` = `ahead 1`），别的实例拿不到——必须主动告诉用户「未推送」，不要声称已同步。
- 根因是「编辑共享 skill 后忘了 commit」：改完 external skill 就 commit（有凭据就 push），别让 clone 脏着过夜，每天 7:00 的 `maint_skills_sync` 会炸。
- 别为消错给同步脚本加自动 `stash/reset`——静默覆盖本地 skill 编辑比一次失败通知危险得多。

## 嵌套 SKILL.md 会被注册成独立 skill

- 扫描是递归的：`<skill>/modules/<x>/SKILL.md`、`<skill>/knowledge/<x>/SKILL.md` 里的 `SKILL.md` 同样是一个 skill 条目（`hermes skills list` 的 Source 列显示父级名，例如 `trading-system` 下挂着 15 个：modules/*、pig-cycle-framework、macro-data-report、market-regime、knowledge/guiguiliu、kimi-webbridge…）。
- 后果：skill 索引被这些名字占满，列表变长；同名时还会触发跨 skill 的歧义。
- 不想注册的子文档就**不要叫 SKILL.md**：改名成普通 `doc.md` 或放进 `references/`；正文里的相对链接不用改。拆子模块前先想清楚要不要占一个独立条目。
