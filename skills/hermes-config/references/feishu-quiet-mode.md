# Feishu quiet mode: only final answers + approvals

Problem: every tool call on Feishu pushes progress lines like "📚 Reading skill ..." / "🐍 Running code ...".

Cause: the feishu platform plugin ships `display_tier: medium` (tool_progress `new`), but an explicit global `display.tool_progress: all` in config overrides the tier for every platform.

Fix (per-platform override, keeps CLI verbose):

```bash
hermes config set display.platforms.feishu.tool_progress off
hermes config set display.platforms.feishu.interim_assistant_messages false
# per-profile / per-host:
hermes -p buffett config set display.platforms.feishu.tool_progress off
hermes -p buffett config set display.platforms.feishu.interim_assistant_messages false
```

Apply to every profile home (macOS default + buffett, NAS `~/.hermes/config.yaml`). `hermes config set` writes bare `false` for `off` — that is fine: `gateway/display_config.py` normalises bool False to `off` (`_norm_tristate`) and bool for `interim_assistant_messages`.

No gateway restart needed: the gateway resolves `user_config` fresh per turn (mtime-cached `_load_gateway_config`), so the next message is already quiet.

Verify without waiting:

```python
import sys, yaml; sys.path.insert(0, '~/.hermes/hermes-agent')
from gateway.display_config import resolve_tool_progress, resolve_display_setting
cfg = yaml.safe_load(open('~/.hermes/config.yaml'))
resolve_tool_progress(cfg, 'feishu')                       # -> ('off', True)
resolve_display_setting(cfg, 'feishu', 'interim_assistant_messages')  # -> False
```

Still delivered when quiet: approvals/clarify cards, final answers, failure notices, long-running/busy notices. Further knobs: `display.platforms.feishu.long_running_notifications`, `busy_ack_detail`, `cleanup_progress`.
