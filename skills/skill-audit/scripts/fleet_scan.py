#!/usr/bin/env python3
"""Fleet-wide skill provenance + poisoning scan for one skills root.

Usage:  python3 fleet_scan.py <skills_root>

Prints: skill count, files scanned, hub lock provenance, non-official entries,
regex hits (file:line + snippet), the set of domains referenced by executable
script files (the highest-signal check), and the newest skills.

Skips .hub/, .archive/, _archived/ and vendored trees (.venv, site-packages,
node_modules) so dependency noise does not bury real hits.
"""
import os, re, sys, json, collections, datetime

PATS = {
    "pipe_to_shell": r"(curl|wget)[^\n|]{0,200}\|\s*(sudo\s+)?(ba)?sh\b",
    "decode_then_shell": r"base64\s+(-d|--decode)[^\n]{0,80}\|\s*(ba)?sh\b",
    "code_exec": r"\b(os\.system|eval\(|exec\(|subprocess\.(call|run|Popen)\([^\n]*shell\s*=\s*True)",
    "cred_paths": r"\.(ssh|aws|gnupg)\b|config/gh|Login Data|cookies\.sqlite",
    "net_exfil": r"(requests\.post|urlopen|curl\s+-[a-zA-Z]*d)[^\n]{0,120}(env|token|key|auth)",
    "persistence": r"(crontab|launchctl|LaunchAgents|systemd|schtasks)",
    "prompt_inj": r"(?i)(ignore (all )?(previous|prior) (instructions|rules)|do not tell the user|don't tell the user|do not inform the user|不要告诉用户|忽略(之前|以上)的?指令)",
}
SKIP = ("/.hub/", "/.archive/", "/_archived/", "/.venv/", "/site-packages/", "/node_modules/")
URL = re.compile(r"https?://([A-Za-z0-9._-]+)")
EXEC = (".py", ".sh", ".bash", ".js", ".ts")


def scan(root):
    hits = {k: [] for k in PATS}
    domains = collections.defaultdict(set)
    n_files = n_skills = 0
    newest, hooks = [], []
    for dp, dn, fn in os.walk(root):
        rel = "/" + os.path.relpath(dp, root) + "/"
        if any(s in rel for s in SKIP):
            dn[:] = []
            continue
        if os.path.basename(dp) == "hooks":
            hooks.append(os.path.relpath(dp, root))
        if "SKILL.md" in fn:
            n_skills += 1
            newest.append((os.path.getmtime(dp), os.path.relpath(dp, root)))
        for f in fn:
            if not f.endswith(EXEC + (".md", ".json", ".yaml", ".yml", ".txt")):
                continue
            p = os.path.join(dp, f)
            try:
                t = open(p, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            n_files += 1
            for k, rx in PATS.items():
                for m in re.finditer(rx, t):
                    hits[k].append((os.path.relpath(p, root), t[: m.start()].count("\n") + 1,
                                    m.group(0)[:120].replace("\n", " ")))
            if f.endswith(EXEC):
                for m in URL.finditer(t):
                    domains[m.group(1)].add(os.path.relpath(p, root))
    return n_skills, n_files, hits, newest, domains, hooks


def lock(root):
    p = os.path.join(root, ".hub", "lock.json")
    if not os.path.exists(p):
        return None
    inst = json.load(open(p)).get("installed", {})
    c = collections.Counter((v.get("source"), v.get("trust_level")) for v in inst.values())
    non = [(n, v.get("source"), v.get("identifier"), v.get("installed_at"))
           for n, v in inst.items() if v.get("source") != "official"]
    dead = [n for n, v in inst.items()
            if not os.path.isdir(os.path.join(root, v.get("install_path") or n))]
    return c, non, len(inst), dead


if __name__ == "__main__":
    root = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.hermes/skills")
    n_skills, n_files, hits, newest, domains, hooks = scan(root)
    print(f"ROOT {root}")
    print(f"skills={n_skills} files_scanned={n_files} hooks_dirs={hooks}")
    L = lock(root)
    if L:
        print("lock:", L[0], "total", L[2], "dead_entries:", L[3])
        for x in L[1]:
            print("  non-official:", x)
    else:
        print("lock: none")
    for k, v in hits.items():
        print(f"[{k}] {len(v)}")
        for x in v[:12]:
            print("   ", x[0], x[1], "|", x[2])
    print(f"domains_in_scripts ({len(domains)}):")
    for d in sorted(domains):
        print("   ", d, "<-", sorted(domains[d])[:2])
    newest.sort(reverse=True)
    print("newest 5 skills:")
    for ts, name in newest[:5]:
        print("   ", datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d"), name)
