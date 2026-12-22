# Hindsight Trading Data Cleanup

Use this reference when the user asks to reduce Hindsight/Memory pollution from stale trading data.

## Why

For the `buffett` profile, concrete trading data must live in files, not Hindsight:

- `trading-system/modules/stock-pool/POSITIONS.md`
- `trading-system/modules/stock-pool/research/*.md`
- `trading-system/modules/daily-tasks/ALERTS.md`

Hindsight may keep durable workflow rules and investment philosophy, but should not auto-recall specific holdings, costs, share counts, target prices, old plans, or completed task state.

## Storage layout

In this setup, `buffett` Hindsight memories are stored as `bank_id='buffett'` in the shared embedded PostgreSQL instance:

```text
~/.pg0/instances/hindsight-embed-hermes/instance.json
```

The disabled file `~/.hindsight/profiles/buffett.env` is only a template; it does not own a separate live daemon.

## Inspect counts and candidates

```bash
python3 - <<'PY'
import json, os, subprocess
from pathlib import Path
inst=json.loads((Path.home()/'.pg0/instances/hindsight-embed-hermes/instance.json').read_text())
psql=Path.home()/'.pg0/installation/18.1.0/bin/psql'
env=os.environ.copy(); env['PGPASSWORD']=inst['password']
stock=r'(招商银行|招行|中国平安|平安|美的|美的集团|汇川|汇川技术|中国移动|移动|分众|分众传媒|农业银行|农行|工商银行|工行|平高|平高电气|中国核电|核电|牧原|牧原股份)'
trade_terms=r'(持仓|建仓|加仓|止盈|止损|清仓|全清|成本|现价|目标仓位|价格|价位|触发|买入|卖出|买|卖|波段|档位|三档|计划|校准|执行清单|一致性|完成.*校验|权威源)'
sql=f"""
SELECT fact_type, count(*) FROM memory_units WHERE bank_id='buffett' GROUP BY fact_type ORDER BY fact_type;
WITH cand AS (
  SELECT id, fact_type, text FROM memory_units
  WHERE bank_id='buffett' AND text ~ '{stock}' AND text ~ '{trade_terms}'
    AND text NOT ILIKE '%交易数据以文件为唯一权威源%'
)
SELECT fact_type, count(*) FROM cand GROUP BY fact_type ORDER BY fact_type;
"""
res=subprocess.run([str(psql),'-h','127.0.0.1','-p',str(inst['port']),'-U',inst['username'],'-d',inst['database'],'-c',sql],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=60)
print(res.stdout)
if res.stderr: print(res.stderr)
PY
```

## Cleanup pattern

1. Back up rows as JSONL under `~/.hermes/profiles/buffett/backups/`.
2. Delete matching active rows from `memory_units`; foreign keys cascade related rows.
3. Retain one concise policy memory: trading data is file-authoritative.
4. Verify candidate count is zero with the broad query above.

Example deletion script:

```bash
python3 - <<'PY'
import json, os, subprocess, datetime
from pathlib import Path
inst=json.loads((Path.home()/'.pg0/instances/hindsight-embed-hermes/instance.json').read_text())
psql=Path.home()/'.pg0/installation/18.1.0/bin/psql'
env=os.environ.copy(); env['PGPASSWORD']=inst['password']
stock=r'(招商银行|招行|中国平安|平安|美的|美的集团|汇川|汇川技术|中国移动|移动|分众|分众传媒|农业银行|农行|工商银行|工行|平高|平高电气|中国核电|核电|牧原|牧原股份)'
trade_terms=r'(持仓|建仓|加仓|止盈|止损|清仓|全清|成本|现价|目标仓位|价格|价位|触发|买入|卖出|买|卖|波段|档位|三档|计划|校准|执行清单|一致性|完成.*校验|权威源)'
where=f"bank_id='buffett' AND text ~ '{stock}' AND text ~ '{trade_terms}' AND text NOT ILIKE '%交易数据以文件为唯一权威源%'"
ts=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
backup=Path.home()/f".hermes/profiles/buffett/backups/hindsight-buffett-trading-memory-rows-{ts}.jsonl"
backup.parent.mkdir(parents=True, exist_ok=True)
res=subprocess.run([str(psql),'-h','127.0.0.1','-p',str(inst['port']),'-U',inst['username'],'-d',inst['database'],'-At','-c',f"SELECT row_to_json(mu)::text FROM memory_units mu WHERE {where} ORDER BY fact_type, id;"],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=120)
if res.returncode: raise SystemExit(res.stderr)
backup.write_text(res.stdout)
print('backed_up_rows', len([l for l in res.stdout.splitlines() if l.strip()]), backup)
res=subprocess.run([str(psql),'-h','127.0.0.1','-p',str(inst['port']),'-U',inst['username'],'-d',inst['database'],'-v','ON_ERROR_STOP=1','-c',f"""
BEGIN;
CREATE TEMP TABLE cleanup_ids AS SELECT id FROM memory_units WHERE {where};
SELECT count(*) AS deleting FROM cleanup_ids;
DELETE FROM memory_units WHERE id IN (SELECT id FROM cleanup_ids);
COMMIT;
"""],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=120)
print(res.stdout)
if res.stderr: print(res.stderr)
PY
```

## Pitfalls

- `hindsight-admin export-bank` may connect to a different embedded instance and export an empty bank. Prefer direct JSONL backup from the actual `instance.json` used by the live bank.
- Inserting old rows into `invalidated_memory_units` can fail when embedding dimensions differ (example: expected 384, row has 1024). For this cleanup, JSONL backup + `DELETE FROM memory_units` is safer.
- Do not delete framework/philosophy memories merely because they mention stocks. The target is concrete trading data and stale execution state.
