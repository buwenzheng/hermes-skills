#!/usr/bin/env python3
"""逐条探活 config.yaml 里的 provider 链路：主模型 + 每条 fallback_providers。

为什么需要它：fallback 链里有死号（订阅过期、模型不支持该计费通道）时，主 provider
一次抖动就会被层层重试掩盖，任务最终报的是 fallback 的错，看不出真实原因。
改链、排查 cron 失败、或换 provider 之后，都先跑一遍这个脚本。

用法：
    python3 probe_provider_chain.py                 # 默认读 ~/.hermes/config.yaml
    python3 probe_provider_chain.py --profile buffett
    python3 probe_provider_chain.py --config /path/to/config.yaml
    python3 probe_provider_chain.py --max-tokens 32

安全：只打印 provider/model/HTTP 状态/耗时/错误摘要，永不打印 api_key。
退出码：0 = 主链路可用（fallback 状态只报告不影响退出码）
        1 = 主链路不可用
        2 = 配置读取失败
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml


def _config_path(args) -> Path:
    if args.config:
        return Path(args.config).expanduser()
    home = Path.home() / ".hermes"
    if args.profile and args.profile != "default":
        return home / "profiles" / args.profile / "config.yaml"
    return home / "config.yaml"


def _load_dotenv(path: Path) -> None:
    """读 profile 的 .env，只为解析 ${VAR} 形式的 key，不覆盖已有环境变量。"""
    if not path.exists():
        return
    for line in path.read_text(errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _resolve(value: str | None) -> str | None:
    """config.yaml 里可能是 ${VAR} 而不是字面量。"""
    if value is None:
        return None
    if value.startswith("${") and value.endswith("}"):
        return os.environ.get(value[2:-1])
    return value


def _probe(label: str, provider: str, model: str, cfg: dict, max_tokens: int) -> bool:
    p = (cfg.get("providers") or {}).get(provider)
    if not p:
        print(f"  {label:<9} {provider:<24} {model:<28} SKIP   provider 未在 providers.* 中定义")
        return False
    key = _resolve(p.get("api_key"))
    base = _resolve(p.get("base_url"))
    if not key or not base:
        print(f"  {label:<9} {provider:<24} {model:<28} SKIP   api_key/base_url 未解析出来")
        return False
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": "say ok"}], "max_tokens": max_tokens}
    ).encode()
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=body,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            usage = (json.load(r) or {}).get("usage") or {}
        print(
            f"  {label:<9} {provider:<24} {model:<28} HTTP {r.status}  {time.time() - t0:5.1f}s  "
            f"usage={usage.get('total_tokens', '?')} tok"
        )
        return True
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:180].replace("\n", " ")
        print(f"  {label:<9} {provider:<24} {model:<28} HTTP {e.code}  {time.time() - t0:5.1f}s  {detail}")
    except Exception as e:  # 网络/DNS/超时
        print(f"  {label:<9} {provider:<24} {model:<28} ERR    {type(e).__name__}: {str(e)[:140]}")
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description="探活主模型与 fallback_providers 链路")
    ap.add_argument("--config", help="config.yaml 路径")
    ap.add_argument("--profile", help="profile 名（读 profiles/<name>/config.yaml）")
    ap.add_argument("--max-tokens", type=int, default=16)
    args = ap.parse_args()

    path = _config_path(args)
    if not path.exists():
        print(f"找不到配置文件：{path}")
        return 2
    _load_dotenv(path.parent / ".env")
    cfg = yaml.safe_load(path.read_text()) or {}

    model = cfg.get("model") or {}
    primary = (model.get("provider"), model.get("default"))
    fallbacks = cfg.get("fallback_providers") or []

    print(f"配置文件：{path}")
    print(f"主链路：{primary[0]} / {primary[1]}")
    print(f"fallback 条目数：{len(fallbacks)}" + ("（空 = 主链路失败即任务失败）" if not fallbacks else ""))
    print()
    print(f"  {'角色':<9} {'provider':<24} {'model':<28} 结果")

    ok_primary = False
    if primary[0] and primary[1]:
        ok_primary = _probe("primary", primary[0], primary[1], cfg, args.max_tokens)
    else:
        print("  primary   model.provider / model.default 未配置")

    for i, fb in enumerate(fallbacks, 1):
        provider = (fb or {}).get("provider")
        fmodel = (fb or {}).get("model")
        if not provider or not fmodel:
            print(f"  fb{i:<7} 条目缺少 provider/model：{fb}")
            continue
        _probe(f"fb{i}", provider, fmodel, cfg, args.max_tokens)

    print()
    print("判定：主链路可用" if ok_primary else "判定：主链路不可用 —— 先修主链路，再谈 fallback")
    if not fallbacks:
        print("提示：fallback_providers 为空，任何主链路抖动都会让任务直接失败。")
    return 0 if ok_primary else 1


if __name__ == "__main__":
    sys.exit(main())
