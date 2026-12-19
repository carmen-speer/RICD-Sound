"""Field check 14: total-biomass coverage for the production curve (metadata only).
Written by Claude, December 18, 2026, under the ruling of that evening (option C: production from a
fitted surplus-production curve, fitted on total biomass wherever an assessment publishes it, with
spawning-biomass-only stocks as a separately labelled proxy tier whose approval waits on its
observation model).

For each stock of the candidate biomass-outcome cohort (the rows of data/simulation/sim_inputs.csv),
reads only which years have a filled cell for the whitelisted families below, their unit labels,
and the registered publication-year dating of each assessment (protocol draft 10, section 5.2:
citation route, otherwise recorded upper bound). It counts:
  - total-biomass years, alone and jointly with catch, and the longest unbroken run of joint years;
  - whether the total-biomass and catch unit labels agree (label text only);
  - how many assessments carry a total-biomass series, and how many of those have a publication year;
  - curve-ready prediction years: the stock's eligible prediction years t (from sim_inputs.csv) at which
    some assessment carrying total biomass was published by t and holds five consecutive total-biomass
    years ending at or before t - 1 with catch filled in the first four (the five-year minimum of
    section 9.3), counted with all dating routes and with the citation route alone; the same count is
    made for spawning biomass for comparison.
No measurement value, outcome, closure, moratorium flag, reference point or score is read into any
output, printed or committed. Only the families in FAMILIES are examined.
Output: data/field_check/total_biomass_check.json
Limitation: RAM only; Stock SMART total-biomass series for the U.S. stocks are not read here.
"""
import csv
import json
import platform
import tempfile
from collections import Counter
from pathlib import Path

import openpyxl

from sound_field_check_2 import series_family
from sound_eligibility import archive_ram, sha, now, ROOT

OUT = ROOT / 'data/field_check'
FAMILIES = {'ssb': ('SSB',), 'tb': ('TB', 'TBbest'), 'catch': ('TC', 'TCbest', 'TL', 'Cpair')}
THRESHOLDS = (5, 10, 20)


def longest_run(years):
    best = run = 0
    prev = None
    for y in sorted(years):
        run = run + 1 if prev is not None and y == prev + 1 else 1
        best = max(best, run)
        prev = y
    return best


def ready_years(elig, assess_years, catch, pub, citation_only):
    """Eligible years t at which a dated assessment published by t has five usable years before t."""
    out = set()
    for a, years in assess_years.items():
        v = pub.get(a)
        if not v or v['publication_year'] is None:
            continue
        if citation_only and v['publication_route'] != 'citation':
            continue
        starts = [y0 for y0 in years if all(y0 + k in years for k in range(5)) and all(y0 + k in catch for k in range(4))]
        if not starts:
            continue
        first_end = min(starts) + 4
        for t in elig:
            if v['publication_year'] <= t and first_end <= t - 1:
                out.add(t)
    return out


def main():
    info = {'run_utc': now(), 'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'code_sha256': sha(Path(__file__))}
    hashes = {}
    inputs = list(csv.DictReader((ROOT / 'data/simulation/sim_inputs.csv').open()))
    if len(inputs) != 135:
        raise SystemExit(f'expected 135 cohort rows in sim_inputs.csv, found {len(inputs)}')
    with tempfile.TemporaryDirectory() as t:
        stocks, vintages, series, units = archive_ram(Path(t), hashes, info)
    records, missing = [], []
    for row in inputs:
        s = row['stockid']
        if s not in stocks:
            missing.append(s)
            continue
        elig = [int(y) for y in row['eligible_years'].split(';') if y]
        ys = {g: set() for g in FAMILIES}
        per_assess = {'ssb': {}, 'tb': {}}
        unit_labels = {g: set() for g in FAMILIES}
        for (a, tsid), years in series[s].items():
            fam = series_family(tsid)
            for g, fams in FAMILIES.items():
                if fam in fams:
                    ys[g] |= years
                    unit_labels[g].add(str(units.get(tsid)))
                    if g in per_assess:
                        per_assess[g].setdefault(a, set()).update(years)
        joint_tb = ys['tb'] & ys['catch']
        tb_assess = per_assess['tb']
        dated_tb = [a for a in tb_assess if vintages.get(a, {}).get('publication_year') is not None]
        rec = {'stockid': s, 'institution': row['institution'], 'region': stocks[s]['region'],
               'outcome_series': row['biomass_series'], 'n_eligible_years': len(elig),
               'tb_years': len(ys['tb']), 'tb_catch_years': len(joint_tb), 'tb_catch_longest_run': longest_run(joint_tb),
               'ssb_years': len(ys['ssb']),
               'tb_units': sorted(unit_labels['tb']), 'catch_units': sorted(unit_labels['catch']),
               'tb_catch_units_agree': bool(unit_labels['tb']) and unit_labels['tb'] == unit_labels['catch'],
               'tb_assessments': len(tb_assess), 'tb_assessments_dated': len(dated_tb)}
        for route, cit in (('all_routes', False), ('citation_only', True)):
            rec[f'tb_ready_years_{route}'] = len(ready_years(elig, tb_assess, ys['catch'], vintages, cit))
            rec[f'ssb_ready_years_{route}'] = len(ready_years(elig, per_assess['ssb'], ys['catch'], vintages, cit))
        records.append(rec)

    def tally(rows):
        out = {'stocks': len(rows), 'by_institution': dict(Counter(r['institution'] for r in rows).most_common())}
        out['tb_catch_years'] = {f'at_least_{n}': sum(1 for r in rows if r['tb_catch_years'] >= n) for n in THRESHOLDS}
        out['tb_catch_longest_run'] = {f'at_least_{n}': sum(1 for r in rows if r['tb_catch_longest_run'] >= n) for n in THRESHOLDS}
        out['tb_catch_units_agree'] = sum(1 for r in rows if r['tb_catch_units_agree'])
        out['with_any_tb_ready_year'] = {k: sum(1 for r in rows if r[f'tb_ready_years_{k}'] > 0) for k in ('all_routes', 'citation_only')}
        out['tb_ready_stock_years'] = {k: sum(r[f'tb_ready_years_{k}'] for r in rows) for k in ('all_routes', 'citation_only')}
        out['ssb_ready_stock_years'] = {k: sum(r[f'ssb_ready_years_{k}'] for r in rows) for k in ('all_routes', 'citation_only')}
        out['eligible_stock_years'] = sum(r['n_eligible_years'] for r in rows)
        return out

    summary = {'cohort_135': tally(records),
               'outcome_series_ssb': tally([r for r in records if r['outcome_series'] == 'ssb']),
               'outcome_series_tb': tally([r for r in records if r['outcome_series'] == 'tb']),
               'not_in_ram': missing,
               'notes': ['A year counts when any assessment of the stock has a filled cell for a series of that family (presence only).',
                         'Unit agreement compares label text only; agreement of labels does not establish agreement of biological scope.',
                         'Ready years use the registered publication-year dating; RAM records no publication dates, so the citation route is reported separately.',
                         'RAM only: Stock SMART total-biomass series for U.S. stocks are not read here.']}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'total_biomass_check.json').write_text(json.dumps({'run': info, 'input_hashes': hashes, 'summary': summary, 'stocks': records}, indent=2, sort_keys=True, default=str))
    print(json.dumps({'rows': len(records), 'not_in_ram': len(missing)}))


if __name__ == '__main__':
    main()
