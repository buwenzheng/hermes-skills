# Adding a Model Provider Plugin

## Overview

Hermes supports custom inference providers via a two-file plugin under `plugins/model-providers/<name>/`. This reference documents the pattern end-to-end.

## Provider Plugin Structure

```
plugins/model-providers/<name>/
├── __init__.py      # ProviderProfile registration
└── plugin.yaml      # Plugin metadata
```

## `__init__.py` Pattern

```python
"""<Provider display name> provider — <brief description>."""

from providers import register_provider
from providers.base import ProviderProfile

<name> = ProviderProfile(
    name="<name>",
    aliases=("<alias1>", "<alias2>"),
    api_mode="chat_completions",          # or "anthropic_messages"
    env_vars=("<ENV_VAR_NAME>",),
    base_url="https://<endpoint>/v1",
    auth_type="api_key",
    fallback_models=(
        "model-a",
        "model-b",
        "model-c",
    ),
)

register_provider(<name>)
```

### Key Fields

| Field | Notes |
|---|---|
| `name` | Unique identifier, used as `--provider <name>` |
| `aliases` | Alternative names recognized by the provider resolver |
| `api_mode` | `"chat_completions"` for OpenAI-compatible; `"anthropic_messages"` for Anthropic-style |
| `env_vars` | Environment variable name(s) for the API key |
| `base_url` | Full base URL including `/v1` |
| `auth_type` | Almost always `"api_key"` |
| `fallback_models` | Curated list shown when live model fetch fails. Only agentic models that support tool calling should appear here. |

> **Note:** The field is `fallback_models`, NOT `default_models`. The latter is not a valid `ProviderProfile` parameter and will raise `TypeError: ProviderProfile.__init__() got an unexpected keyword argument 'default_models'`.

### `api_mode` Selection

- **`chat_completions`** — OpenAI-compatible. Use for providers like OpenAI, Azure, OpenRouter, custom endpoints.
- **`anthropic_messages`** — Anthropic messages API format. Use when the provider explicitly uses `messages` endpoint with Anthropic-style body.

## `plugin.yaml` Pattern

```yaml
name: <name>-provider
kind: model-provider
version: 1.0.0
description: <Short description>
author: custom
```

## Installation

Place the directory under `~/.hermes/hermes-agent/plugins/model-providers/<name>/`. No enable step needed — Hermes auto-discovers all directories under `model-providers/`.

## Setting the API Key

Use `hermes config set` to persist the API key in `~/.hermes/.env`:

```bash
hermes config set <ENV_VAR_NAME> <your-api-key>
```

This persists globally, not per-skill. Do NOT put real API keys in config files that get published.

## Verification

```bash
# Test the provider loads without error
hermes chat --provider <name> --model <model> -q "say hi"

# Check it appears in model list
hermes plugins list | grep <name>
```

## Live Model Fetch vs Fallback

When `base_url` is set and the provider is used, Hermes attempts to fetch the model list from `<base_url>/models`. If that fails, it falls back to `fallback_models`. For providers that don't expose a `/models` endpoint, `fallback_models` is the definitive list.

## Common Mistakes

1. **`default_models` instead of `fallback_models`** — raises `TypeError` at load time.
2. **Missing `/v1` in `base_url`** — the OpenAI client appends `/chat/completions`, so the base must end with `/v1`.
3. **Wrong `api_mode`** — e.g. using `chat_completions` for an Anthropic-format API that requires `messages` endpoint.
4. **Putting real API keys in plugin files** — always use `hermes config set`, never hardcode.
5. **Adding a provider to one profile but not its `.env`** — each profile is isolated. If kato-kona (or any secondary profile) uses a provider, its API key must be in `~/.hermes/profiles/<profile>/.env`, not just `~/.hermes/.env`. The gateway for that profile reads its own `.env`.
6. **Mismatched compression model when switching providers** — `auxiliary.compression.provider` and `auxiliary.compression.model` must belong to the same provider. If the new main model (e.g. sensenova/deepseek-v4-flash at 1M context) uses a compression model from the old provider (e.g. MiniMax-M2.7 at 200K context), Hermes auto-lowers the threshold. Fix: set `auxiliary.compression` to the new provider/model so the context windows are consistent.
