"""Field check 12: coverage of dated scientific advice beside catch limits (metadata only).
Written by Claude, December 18, 2026, under the ruling of that day approving a coverage check before
the comparative permeability hypothesis is frozen.

For each of the 135 stocks in the simulation inputs (field check 11), lists the years in which an
advised catch (RAM series family Cadvised; for Alaska-route stocks also the ABC cell of the Alaska
specification files) and a catch limit (RAM family TAC; Alaska TAC cell) are filled, and counts the
years with both, before 2010 and from 2010 on. Reads only which cells are filled, for these two
whitelisted families only; never a value, a note or any other family. No measurement value, outcome,
closure or score is read into any output, printed or committed.
Outputs: data/field_check/advice_coverage_check.csv and data/field_check/advice_coverage_check.json.
"""
import csv
import json
import platform
import tempfile
from collections import defaultdict
from pathlib import Path

import openpyxl

from sound_field_check_2 import series_family
from sound_field_check_6 import alaska_tac_years
from sound_eligibility import archive_ram, keys_and_panel, sha, now, ROOT

OUT = ROOT / 'data/field_check'
ADVICE, LIMIT = ('Cadvised',), ('TAC',)
SPLIT = 2010
THRESHOLDS = (1, 3, 5)


def main():
    info = {'run_utc': now(), 'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'code_sha256': sha(Path(__file__))}
    hashes = {}
    with (ROOT / 'data/simulation/sim_inputs.csv').open() as f:
        target = {r['stockid']: r['institution'] for r in csv.DictReader(f)}
    if len(target) != 135:
        raise SystemExit(f'expected 135 stocks, found {len(target)}')
    cross, km, panel = keys_and_panel()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        stocks, vintages, series, units = archive_ram(tmp, hashes, info)
        ak_tac, ak_abc = alaska_tac_years(tmp, km, info)
    rows = []
    for s, inst in sorted(target.items()):
        adv, lim = set(), set()
        for (a, tsid), years in series[s].items():
            fam = series_family(tsid)
            if fam in ADVICE:
                adv |= years
            elif fam in LIMIT:
                lim |= years
        if (km[s]['source'] if s in km else 'ram') == 'alaska':
            adv |= ak_abc.get(s, set())
            lim |= ak_tac.get(s, set())
        both = adv & lim
        before, after = {y for y in both if y < SPLIT}, {y for y in both if y >= SPLIT}
        rows.append({'stockid': s, 'institution': inst, 'advice_years_n': len(adv),
                     'first_advice_year': min(adv) if adv else '', 'last_advice_year': max(adv) if adv else '',
                     'advice_and_limit_years_n': len(both), 'before_2010_n': len(before), 'from_2010_n': len(after),
                     'advice_and_limit_years': ';'.join(map(str, sorted(both)))})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'advice_coverage_check.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    by = defaultdict(lambda: defaultdict(int))
    for r in rows:
        b = by[r['institution']]
        b['stocks'] += 1
        b['with_any_advice'] += int(r['advice_years_n'] > 0)
        for k in THRESHOLDS:
            b[f'both_sides_at_least_{k}'] += int(r['before_2010_n'] >= k and r['from_2010_n'] >= k)
        b['stock_years_before_2010'] += r['before_2010_n']
        b['stock_years_from_2010'] += r['from_2010_n']
    summary = {i: dict(v) for i, v in sorted(by.items())}
    (OUT / 'advice_coverage_check.json').write_text(json.dumps({'run': info, 'input_hashes': hashes, 'by_institution': summary,
                                                                'rules': __doc__}, indent=2, sort_keys=True, default=str))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
