"""Field check 6: joint channel coverage for the headline removals cohort and candidate expansion stocks.
Written by Claude, December 17, 2026, under the Gate E coverage ruling.
Revision 2 (same evening): Alaska ABC-cell presence counted as advice for Alaska-route stocks; the first run counted Alaska advice only where the eligibility run had selected it.

Metadata only. Reads which RAM series exist for which years (a year counts when its cell is filled,
as in the eligibility run), which years the Alaska specification files carry a TAC cell, and the
field names (never values) of ICES advice records. No measurement value, outcome, closure or score
is read into any output, printed or committed. Outputs: data/field_check/coverage_check.json and
data/field_check/coverage_check.csv.

Rulings implemented (December 17, 2026): the 148-stock headline cohort is preserved and reported
separately from any candidate; absolute biomass is counted separately from relative status; joint
coverage (limit, catch, biomass, advice, with overlapping years) is reported, not only marginal
counts; Alaska and ICES are investigated by the same eligibility standard as RAM (ten or more joint
years of limit and catch).
"""
import csv
import json
import platform
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

from sound_field_check import get_json, download, calculate_md5
from sound_field_check_2 import series_family
from sound_field_check_3 import ALASKA_FILES, ALASKA_COLUMNS, ICES_URL, integer_year
from sound_eligibility import archive_ram, keys_and_panel, read_csv, sha, now, ROOT

OUT = ROOT / 'data/field_check'
GROUPS = {
    'limit': ('TAC',),
    'catch': ('TC', 'TCbest', 'TL', 'Cpair'),
    'abs_biomass': ('TB', 'TBbest', 'SSB'),
    'rel_status': ('SSBdivSSBmsy', 'TBdivTBmsy', 'BdivBmsytouse', 'BdivBmsypref', 'SSBdivSSBmgt', 'TBdivTBmgt', 'BdivBmgttouse', 'BdivBmgtpref'),
    'advice_ram': ('Cadvised',),
}
COMBOS = {
    'limit_catch': ('limit', 'catch'),
    'limit_catch_abs_biomass': ('limit', 'catch', 'abs_biomass'),
    'limit_catch_any_biomass': ('limit', 'catch', 'any_biomass'),
    'limit_catch_advice': ('limit', 'catch', 'advice'),
    'limit_catch_abs_biomass_advice': ('limit', 'catch', 'abs_biomass', 'advice'),
    'limit_catch_any_biomass_advice': ('limit', 'catch', 'any_biomass', 'advice'),
}
THRESHOLDS = (5, 10, 20)
problems = []


def cohort():
    rows = read_csv(ROOT / 'data/channel_selection/eligibility.csv', ('stockid', 'dimension', 'reading', 'route_set', 'eligible_at_10'))
    c = {r['stockid'] for r in rows if r['dimension'] == 'R' and r['reading'] == 'overshoot' and r['route_set'] == 'all' and r['eligible_at_10'] == 'yes'}
    if len(c) != 148:
        raise SystemExit(f'cohort count {len(c)}, expected 148')
    return c


def advice_years():
    out = defaultdict(set)
    for r in read_csv(ROOT / 'data/channel_selection/messenger_series.csv', ('route_set', 'stockid', 'dimension', 'messenger', 'selected', 'years_on_dimension')):
        if r['route_set'] == 'all' and r['dimension'] == 'R' and r['messenger'] == 'advice' and r['selected'] == 'yes':
            out[r['stockid']] |= {int(y) for y in r['years_on_dimension'].split(';') if y.strip()}
    return out


def alaska_tac_years(tmp, km, info):
    out = defaultdict(set)
    abc = defaultdict(set)
    for file, url in ALASKA_FILES.items():
        path = tmp / (file + '.csv')
        download(url, path)
        info['alaska_' + file] = {'url': url, 'md5': calculate_md5(path), 'retrieved': now()}
        lookup = defaultdict(list)
        for s, k in km.items():
            if k['source'] == 'alaska' and k['file'] == file:
                lookup[k['key'], k['area_label']].append(s)
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            if tuple(reader.fieldnames or ()) != tuple(ALASKA_COLUMNS):
                raise SystemExit('alaska header changed')
            for n, r in enumerate(reader, 2):
                for s in lookup[r['SPECIES_GROUP_LABEL'], r['AREA_LABEL']]:
                    y = integer_year(r['YEAR'])
                    if y is None:
                        problems.append({'stock': s, 'field': 'alaska_YEAR', 'row': n})
                        continue
                    if str(r['TOTAL_ALLOWABLE_CATCH'] or '').strip():
                        out[s].add(y)
                    if str(r['ACCEPTABLE_BIOLOGICAL_CATCH'] or '').strip():
                        abc[s].add(y)
    return out, abc


def ices_field_names(info):
    names = Counter()
    for y in (2005, 2015, 2024):
        try:
            recs = get_json(f'{ICES_URL}?year={y}')
        except Exception:
            problems.append({'stock': '', 'field': 'ices_request', 'row': y})
            continue
        for r in recs if isinstance(recs, list) else []:
            if isinstance(r, dict):
                names.update(k for k, v in r.items() if v not in (None, '', []))
    info['ices_years_sampled'] = [2005, 2015, 2024]
    return dict(sorted(names.items()))


def main():
    info = {'run_utc': now(), 'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'code_sha256': sha(Path(__file__))}
    hashes = {}
    c148 = cohort()
    cross, km, panel = keys_and_panel()
    adv = advice_years()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        stocks, vintages, series, units = archive_ram(tmp, hashes, info)
        ak_tac, ak_abc = alaska_tac_years(tmp, km, info)
    ices_fields = ices_field_names(info)
    candidates = (panel | set(km)) - c148
    records = []
    for s in sorted(c148 | candidates):
        if s not in stocks:
            problems.append({'stock': s, 'field': 'not_in_ram', 'row': 0})
            continue
        ys = {g: set() for g in GROUPS}
        for (a, tsid), years in series[s].items():
            fam = series_family(tsid)
            for g, fams in GROUPS.items():
                if fam in fams:
                    ys[g] |= years
        route = km[s]['source'] if s in km else 'ram'
        if route == 'alaska':
            ys['limit_alaska'] = ak_tac.get(s, set())
            ys['limit'] = ys['limit'] | ys['limit_alaska']
        ys['any_biomass'] = ys['abs_biomass'] | ys['rel_status']
        ys['advice'] = ys['advice_ram'] | adv.get(s, set()) | (ak_abc.get(s, set()) if route == 'alaska' else set())
        rec = {'stockid': s, 'group': 'cohort_148' if s in c148 else 'candidate', 'region': stocks[s]['region'], 'external_route': route}
        for g in ('limit', 'catch', 'abs_biomass', 'rel_status', 'any_biomass', 'advice'):
            rec[g + '_years'] = len(ys[g])
        for name, parts in COMBOS.items():
            rec[name + '_years'] = len(set.intersection(*(ys[p] for p in parts)))
        records.append(rec)

    def tally(rows):
        out = {'stocks': len(rows), 'by_region': dict(Counter(r['region'] for r in rows).most_common())}
        for g in ('limit', 'catch', 'abs_biomass', 'rel_status', 'any_biomass', 'advice'):
            out[g + '_any'] = sum(1 for r in rows if r[g + '_years'] > 0)
        for name in COMBOS:
            out[name] = {f'at_least_{k}': sum(1 for r in rows if r[name + '_years'] >= k) for k in THRESHOLDS}
        return out

    cand = [r for r in records if r['group'] == 'candidate']
    summary = {
        'cohort_148': tally([r for r in records if r['group'] == 'cohort_148']),
        'candidates_all': tally(cand),
        'candidates_meeting_cohort_rule': tally([r for r in cand if r['limit_catch_years'] >= 10]),
        'candidates_by_route': {k: tally([r for r in cand if r['external_route'] == k]) for k in ('alaska', 'ices', 'ram')},
        'ices_record_field_names_filled': ices_fields,
        'notes': [
            'A year counts for a group when any assessment of the stock has a filled cell for a series of that group in that year (presence only).',
            'Population and unit compatibility between biomass, catch and production series is not checked here; it is checked when the tracker is built.',
            'Alaska limits come from the AKRO specification files (TAC cell present); ICES limits are not in any held source unless an ICES field listed above carries them.',
            'Candidates are panel or externally keyed stocks outside the 148-stock cohort; meeting the cohort rule (ten or more joint years of limit and catch) makes a stock eligible for a proposed expansion, which requires a separate ruling.',
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(records[0].keys())
    with (OUT / 'coverage_check.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)
    (OUT / 'coverage_check.json').write_text(json.dumps({'run': info, 'input_hashes': hashes, 'summary': summary, 'problems': problems}, indent=2, sort_keys=True, default=str))
    print(json.dumps({'cohort_148_rows': summary['cohort_148']['stocks'], 'candidate_rows': len(cand), 'problems': len(problems)}))


if __name__ == '__main__':
    main()
