"""Field check 9, part B: spawning versus total biomass coverage for the 169-stock removals cohort.
Written by Claude, December 17, 2026, under the Alaska floor ruling (option A, condition d: a
spawning-biomass threshold is compared only with a spawning-biomass series).

Metadata only. Counts, for each cohort stock, the years in which a spawning-biomass series (SSB)
and a total-biomass series (TB, TBbest) have a filled cell, and the years each has jointly with
the limit and catch channels (filled-cell presence, as in field check 6). No measurement value,
outcome, closure or score is read into any output, printed or committed.
Output: data/field_check/biomass_type_check.json
"""
import csv
import json
import platform
import tempfile
from collections import Counter
from pathlib import Path

import openpyxl

from sound_field_check_2 import series_family
from sound_field_check_6 import alaska_tac_years
from sound_eligibility import archive_ram, keys_and_panel, sha, now, ROOT

OUT = ROOT / 'data/field_check'
FAMILIES = {'ssb': ('SSB',), 'tb': ('TB', 'TBbest'), 'limit': ('TAC',), 'catch': ('TC', 'TCbest', 'TL', 'Cpair')}
THRESHOLDS = (5, 10, 20)


def cohort():
    rows = list(csv.DictReader((OUT / 'coverage_check.csv').open()))
    c148 = {r['stockid'] for r in rows if r['group'] == 'cohort_148'}
    added = {r['stockid'] for r in rows if r['group'] == 'candidate' and int(r['limit_catch_years']) >= 10}
    if len(c148) != 148 or len(added) != 21:
        raise SystemExit(f'cohort sizes differ from the ruling: {len(c148)} and {len(added)}')
    return c148, added


def main():
    info = {'run_utc': now(), 'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'code_sha256': sha(Path(__file__))}
    hashes = {}
    c148, added = cohort()
    cross, km, panel = keys_and_panel()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        stocks, vintages, series, units = archive_ram(tmp, hashes, info)
        ak_tac, ak_abc = alaska_tac_years(tmp, km, info)
    records, missing = [], []
    for s in sorted(c148 | added):
        if s not in stocks:
            missing.append(s)
            continue
        ys = {g: set() for g in FAMILIES}
        for (a, tsid), years in series[s].items():
            fam = series_family(tsid)
            for g, fams in FAMILIES.items():
                if fam in fams:
                    ys[g] |= years
        if (km[s]['source'] if s in km else 'ram') == 'alaska':
            ys['limit'] |= ak_tac.get(s, set())
        lc = ys['limit'] & ys['catch']
        records.append({'stockid': s, 'group': 'cohort_148' if s in c148 else 'added_21', 'region': stocks[s]['region'],
                        'ssb_years': len(ys['ssb']), 'tb_years': len(ys['tb']),
                        'limit_catch_ssb_years': len(lc & ys['ssb']), 'limit_catch_tb_years': len(lc & ys['tb'])})

    def tally(rows):
        out = {'stocks': len(rows), 'by_region': dict(Counter(r['region'] for r in rows).most_common())}
        for k in ('limit_catch_ssb_years', 'limit_catch_tb_years'):
            out[k] = {f'at_least_{n}': sum(1 for r in rows if r[k] >= n) for n in THRESHOLDS}
        out['tb_only_at_10'] = sum(1 for r in rows if r['limit_catch_tb_years'] >= 10 and r['limit_catch_ssb_years'] < 10)
        out['ssb_at_10'] = sum(1 for r in rows if r['limit_catch_ssb_years'] >= 10)
        return out

    summary = {'cohort_169': tally(records), 'cohort_148': tally([r for r in records if r['group'] == 'cohort_148']),
               'added_21': tally([r for r in records if r['group'] == 'added_21']), 'not_in_ram': missing,
               'notes': ['A year counts when any assessment of the stock has a filled cell for a series of that family (presence only).',
                         'Whether each stock\'s limit reference point is defined in spawning or total biomass is not read here; for the US stocks it is read from Stock SMART labels in part A.']}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'biomass_type_check.json').write_text(json.dumps({'run': info, 'input_hashes': hashes, 'summary': summary, 'stocks': records}, indent=2, sort_keys=True, default=str))
    print(json.dumps({'rows': len(records), 'not_in_ram': len(missing)}))


if __name__ == '__main__':
    main()
