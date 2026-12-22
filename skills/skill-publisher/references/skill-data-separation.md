# Skill 数据目录分离模式

## 问题

Skill 目录中如果包含 `data/` 子目录（错题本、进度数据、用户生成内容等），这些数据会被一起发布到 GitHub 仓库，造成：
- 用户学习数据公开泄露
- 更新/替换 skill 时数据丢失
- GitHub 仓库污染

## 解决：数据目录分离

**数据路径**：`~/.hermes/skill-data/<skill-name>/`
**配置路径**：留在 skill 目录内（`~/.hermes/skills/<category>/<skill-name>/config.json`）

```
~/.hermes/skills/education/study-coach/   ← 可安全发布到 GitHub
├── SKILL.md
├── config.json                          ← 配置（可发布）
├── scripts/
│   ├── save_quiz.py
│   ├── get_progress.py
│   └── ...
└── ← 无 data/ 目录

~/.hermes/skill-data/study-coach/        ← 数据目录（不上 GitHub）
└── <subject>/
    ├── quiz_log.jsonl
    ├── progress.json
    └── blindspots.json
```

## 脚本实现要点

### 1. 数据目录用 `os.path.expanduser` 硬编码路径

```python
HERMES_DATA = os.path.expanduser("~/.hermes/skill-data/study-coach")
```

### 2. 配置路径用 `__file__` 相对定位（留在 skill 目录）

```python
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
```

### 3. 数据文件操作确保目录存在

```python
def subject_path(filename):
    return os.path.join(HERMES_DATA, get_active_subject(), filename)

def append_quiz(record):
    path = subject_path("quiz_log.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)  # 自动创建
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
```

### 4. 初始化时创建数据目录

```python
data_dir = os.path.join(HERMES_DATA, subject)
os.makedirs(data_dir, exist_ok=True)
```

## 适用场景

以下类型的 skill 数据必须分离到 skill 目录外：
- 错题本/学习记录
- 用户操作日志
- 进度追踪文件
- 缓存文件（可重建）
- 会话历史

配置类文件（config.json、credentials 等）可以留在 skill 目录内。

## 验证方法

```bash
# 检查 skill 目录是否有 data/ 子目录（不应有）
ls ~/.hermes/skills/<category>/<skill>/data/  # 应报错：目录不存在

# 检查数据目录是否正常创建
ls ~/.hermes/skill-data/<skill-name>/
```

## 相关 Pitfall

> skill-publisher **Pitfall 6**：Skill 目录中有 `data/`、`cache/`、`.jsonl` 等用户数据文件时，发布前必须确认这些文件不会被复制到 GitHub。PUBLISHED.md 不会列出数据文件，但文件本身会随目录一起 push。