"""Apply explicit monthly access decisions without changing source reading history."""
import json
import sys
from pathlib import Path
from prepare_november import flag_deferred_access

root = Path(__file__).resolve().parents[1]
meta = json.loads((root / 'data/release.json').read_text())
decisions = json.loads((root / 'data/identity-exceptions.json').read_text())
decisions = [d for d in decisions if d.get('decision') == 'retain-unverified-access-blocked'
             and d.get('release_month') == meta['release']]
sys.stdout.write(flag_deferred_access(sys.stdin.read(), decisions, meta['version']))
