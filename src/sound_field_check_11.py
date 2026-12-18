"""Field check 11: inputs for the identifiability and power simulation (metadata only).
Written by Claude, December 18, 2026, under the simulation rulings of that night.

For each of the 169 removals-cohort stocks, writes its management institution, its membership of
the four simulated populations, its first and last eligible prediction years, and the year range
over which its outcomes are taken as ascertainable. Reads only which years have a filled limit or
catch cell (presence, as in field checks 6 and 9). No measurement value, outcome, closure or score
is read, printed or committed. Output: data/simulation/sim_inputs.csv (plus a JSON run record).

Prediction-year eligibility (from predictor eligibility and the temporal rules only, never from
outcome ascertainability; ruled December 18, 2026): year t is eligible when a limit is filled for t,
catch is filled for t - 1, and the registered biomass-route reading can be computed by t: five
consecutive years y0 to y0 + 4, ending at or before t - 1, with the stock's biomass series filled in
all five and catch filled in y0 to y0 + 3 (four annual production estimates, enough for a three-year
running mean of coverage and two consecutive confirmations). The biomass series is spawning biomass
where the stock qualifies on it (field check 9), otherwise total biomass. Stocks with no biomass
series get no prediction year on this route (reason no_biomass_series); the advice-proxy route keeps
its own requirements and is not simulated here. Revision 2 (December 18, 2026): replaces the first
run's ten-prior-years burn-in, which applied the cohort rule to individual predictions.
first_pred_year and last_pred_year are the first and last eligible years; eligible_years lists every
eligible year (semicolon-separated), because eligibility can have gaps (revision 3, December 18, 2026),
and the simulation scores only the listed years. Outcome ascertainability is continuous from
ascertain_from to ascertain_to by construction (jurisdiction-level coverage).
Outcome ascertainability (revision 4, December 18, 2026, under the ruled biomass outcome):
the primary outcome is operational biological collapse read from each stock's own biomass series,
so it is ascertainable wherever that series continues: ascertain_from is the stock's first eligible
prediction year and ascertain_to is the last year in which the stock's biomass series (spawning
where it qualifies, otherwise total) has a filled cell, so observation ends stock by stock. The
pop42, pop81, pop152 and pop169 flags are kept for the closure-based divergence test and for
comparison with the first simulation; the headline biomass-outcome cohort is every row (pop169).
"""
import csv
import json
import platform
import tempfile
from pathlib import Path

import openpyxl

from sound_field_check_2 import series_family
from sound_field_check_6 import alaska_tac_years
from sound_eligibility import archive_ram, keys_and_panel, sha, now, ROOT

OUT = ROOT / 'data/simulation'
LIMIT, CATCH = ('TAC',), ('TC', 'TCbest', 'TL', 'Cpair')
SSB, TB = ('SSB',), ('TB', 'TBbest')
ASCERTAIN = {'US-NPFMC': 1994, 'US-NEFMC': 1994, 'Argentina-CFP': 1998, 'NZ-MPI': 2000, 'Chile-Subpesca': 2005}
POP42 = {'US-NPFMC', 'US-NEFMC', 'Argentina-CFP', 'Chile-Subpesca'}
POP81 = POP42 | {'ICCAT', 'NZ-MPI'}
POP152 = POP81 | {'Canada-DFO-Atlantic', 'Canada-DFO-Pacific'}
ASCERTAIN_TO = 2026


def institution(stockid, region):
    if region == 'US Alaska':
        return 'US-NPFMC'
    if region == 'US East Coast':
        return 'US-NEFMC'
    if region == 'Atlantic Ocean':
        return 'ICCAT'
    if region == 'New Zealand':
        return 'NZ-MPI'
    if region == 'Canada East Coast':
        return 'Canada-DFO-Atlantic'
    if region == 'Canada West Coast':
        return 'Canada-DFO-Pacific'
    if region == 'Southern Africa':
        return 'SouthAfrica-DFFE'
    if region == 'Other' and stockid.startswith('WPOLL'):
        return 'Russia-Rosrybolovstvo'
    if region == 'South America':
        return 'Argentina-CFP' if stockid.endswith(('ARG', 'ARGS')) else 'Chile-Subpesca'
    raise SystemExit(f'no institution rule for {stockid} ({region})')


def main():
    info = {'run_utc': now(), 'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'code_sha256': sha(Path(__file__))}
    hashes = {}
    recs = json.loads((ROOT / 'data/field_check/biomass_type_check.json').read_text())['stocks']
    cohort = {r['stockid']: r['region'] for r in recs}
    btype = {r['stockid']: ('ssb' if r['limit_catch_ssb_years'] >= 10 else 'tb' if r['limit_catch_tb_years'] >= 10 else None) for r in recs}
    if len(cohort) != 169:
        raise SystemExit(f'expected 169 cohort stocks, found {len(cohort)}')
    cross, km, panel = keys_and_panel()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        stocks, vintages, series, units = archive_ram(tmp, hashes, info)
        ak_tac, ak_abc = alaska_tac_years(tmp, km, info)
    rows, problems = [], []
    for s, region in sorted(cohort.items()):
        lim, cat, ssb, tb = set(), set(), set(), set()
        for (a, tsid), years in series[s].items():
            fam = series_family(tsid)
            if fam in LIMIT:
                lim |= years
            if fam in CATCH:
                cat |= years
            if fam in SSB:
                ssb |= years
            if fam in TB:
                tb |= years
        bio = ssb if btype[s] == 'ssb' else tb if btype[s] == 'tb' else set()
        if (km[s]['source'] if s in km else 'ram') == 'alaska':
            lim |= ak_tac.get(s, set())
        ready = [y0 + 4 for y0 in sorted(bio) if all(y0 + k in bio for k in range(5)) and all(y0 + k in cat for k in range(4))]
        elig = [y for y in sorted(lim) if (y - 1) in cat and ready and ready[0] <= y - 1]
        inst = institution(s, region)
        if not bio:
            problems.append({'stockid': s, 'institution': inst, 'reason': 'no_biomass_series'})
            continue
        if not elig:
            problems.append({'stockid': s, 'institution': inst, 'reason': 'no_eligible_prediction_year'})
            continue
        first, last = elig[0], elig[-1]
        rows.append({'stockid': s, 'institution': inst,
                     'pop42': int(inst in POP42), 'pop81': int(inst in POP81), 'pop152': int(inst in POP152), 'pop169': 1,
                     'first_pred_year': first, 'last_pred_year': last, 'n_eligible_years': len(elig), 'eligible_years': ';'.join(map(str, elig)),
                     'gaps_in_eligibility': int(len(elig) != last - first + 1),
                     'ascertain_from': first, 'ascertain_to': max(bio), 'biomass_series': btype[s]})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'sim_inputs.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    counts = {p: sum(r[p] for r in rows) for p in ('pop42', 'pop81', 'pop152', 'pop169')}
    counts['stocks_with_gaps'] = sum(r['gaps_in_eligibility'] for r in rows)
    (OUT / 'sim_inputs.json').write_text(json.dumps({'run': info, 'input_hashes': hashes, 'population_counts': counts,
                                                     'problems': problems, 'rules': __doc__}, indent=2, sort_keys=True, default=str))
    print(json.dumps({'rows': len(rows), 'counts': counts, 'problems': len(problems)}))


if __name__ == '__main__':
    main()
