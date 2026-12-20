"""Dated-availability inputs for the power simulation (metadata only).
Written by Claude, December 19, 2026, under the ruling of that day (three-step plan for dated biomass,
step 2: rerun power on the dated count).

Protocol draft 10 (section 9.1) lets the predictor use only assessments published by each prediction
year. Field check 14 showed that RAM supplies such a dated five-year biomass history for only part of
the eligible prediction years. This script writes three derived copies of data/simulation/sim_inputs.csv
in which each stock keeps only the eligible years with dated biomass available, under three tiers:
  t1   dated now: RAM assessments published by t (any registered dating route) holding five consecutive
       total- or spawning-biomass years ending by t - 1 with catch in the first four (as field check 14),
       plus, for the U.S. North Pacific stocks, dated Stock SMART assessments (field check 13 metadata:
       assessment year by t and a filled abundance range covering five years ending by t - 1);
  t1c  as t1, with RAM assessments counted only on the citation dating route;
  t2   recoverable upper bound: t1 plus the years covered by dated assessment-document series found by the
       blind structure-only document check of December 19, 2026 (New Zealand plenary from 2006; Canada CSAS
       from 1993; Chile IFOP status reports from 2014; South Africa status reports from 2010; ICCAT throughout;
       none for Argentina or Russia). Biomass content is unconfirmed for Canada, Chile and ICCAT, so t2 is an
       upper bound, never an estimate of what digitising will recover.
Outcome observation (ascertain_to) is unchanged. Stocks with no remaining year are dropped and listed.
No measurement value, outcome, closure or score is read, printed or committed.
Variants t1x and t2x extend outcome observation (ascertain_to) to 2024 for every stock.
Outputs: data/simulation/dated_inputs_{t1,t1c,t2,t1x,t2x}.csv and dated_inputs.json (counts only).
"""
import csv
import json
import tempfile
from pathlib import Path

from sound_field_check_2 import series_family
from sound_eligibility import archive_ram, now, ROOT

SIM = ROOT / 'data/simulation'
FAM = {'bio': ('SSB', 'TB', 'TBbest'), 'catch': ('TC', 'TCbest', 'TL', 'Cpair')}
DOC_FROM = {'NZ-MPI': 2006, 'Canada-DFO-Atlantic': 1993, 'Canada-DFO-Pacific': 1993,
            'Chile-Subpesca': 2014, 'SouthAfrica-DFFE': 2010, 'ICCAT': 0}


def ram_ready(elig, per_assess, catch, vintages, citation_only):
    out = set()
    for a, years in per_assess.items():
        v = vintages.get(a) or {}
        if v.get('publication_year') is None or (citation_only and v.get('publication_route') != 'citation'):
            continue
        starts = [y0 for y0 in years if all(y0 + k in years for k in range(5)) and all(y0 + k in catch for k in range(4))]
        if starts:
            out |= {t for t in elig if v['publication_year'] <= t and min(starts) + 4 <= t - 1}
    return out


def stocksmart_ready(elig, rec):
    out = set()
    for a in rec.get('assessments') or []:
        f, l, ay = a.get('first_filled_year'), a.get('last_filled_year'), a.get('assessment_year')
        if f is None or l is None or ay is None:
            continue
        out |= {t for t in elig if ay <= t and min(l, t - 1) - f >= 4}
    return out


def main():
    rows = list(csv.DictReader((SIM / 'sim_inputs.csv').open()))
    fields = list(rows[0].keys())
    ss = json.loads((ROOT / 'data/field_check/stocksmart_extension_check.json').read_text())['stocks']
    hashes, info = {}, {'run_utc': now()}
    with tempfile.TemporaryDirectory() as t:
        stocks, vintages, series, units = archive_ram(Path(t), hashes, info)
    tiers = {k: [] for k in ('t1', 't1c', 't2')}
    dropped = {k: [] for k in tiers}
    for r in rows:
        s, inst = r['stockid'], r['institution']
        elig = [int(y) for y in r['eligible_years'].split(';') if y]
        per, catch = {}, set()
        for (a, tsid), years in series.get(s, {}).items():
            fam = series_family(tsid)
            if fam in FAM['bio']:
                per.setdefault(a, set()).update(years)
            if fam in FAM['catch']:
                catch |= years
        us = stocksmart_ready(elig, ss[s]) if s in ss else set()
        keep = {'t1': ram_ready(elig, per, catch, vintages, False) | us,
                't1c': ram_ready(elig, per, catch, vintages, True) | us}
        keep['t2'] = keep['t1'] | ({y for y in elig if y >= DOC_FROM[inst]} if inst in DOC_FROM else set())
        for k, ys in keep.items():
            ys = sorted(ys)
            if not ys or ys[0] > int(r['ascertain_to']):
                dropped[k].append(s)
                continue
            nr = dict(r)
            nr.update(first_pred_year=ys[0], ascertain_from=ys[0], last_pred_year=ys[-1], n_eligible_years=len(ys),
                      eligible_years=';'.join(map(str, ys)), gaps_in_eligibility=int(len(ys) != ys[-1] - ys[0] + 1))
            tiers[k].append(nr)
    # Realistic variants (December 19, 2026, from the two blind per-stock document checks of that day):
    # first publication year of a dated document with that stock's biomass estimates; a document published
    # in year A serves prediction years t >= A. Conservative: confirmed assessment years only; stocks with no
    # confirmed document get none beyond t1. t3x keeps Canada at RAM only (its documents could not be reached
    # by fetch); t3cx adds Canada from 1993 (Stock Status Reports and later series; unconfirmed per stock).
    # Both extend outcome observation to 2024.
    REAL = {'NZLINGLIN3-4': 2008, 'NZLINGLIN5-6': 2013, 'NZLINGLIN7WC': 2009, 'NZSNAPNZ8': 2013, 'NZSNAPNZ7': 2022,
            'OROUGHYESCR': 2014, 'OROUGHYNWCR': 2014, 'OROUGHYNZ7A': 2014, 'OROUGHYNZMEC': 2013, 'PAUAPAU5B': 2013,
            'PAUAPAU5D': 2023, 'PRGURNGUR3': 2022, 'PRGURNGUR7': 2022, 'PAUANPAU5A': 2010, 'PAUASPAU5A': 2010,
            'PAUAPAU7': 2021, 'SBWHITACIR': 2016, 'SCMPSCI6A': 2016, 'SCMPBP': 2011, 'SCMPMB': 2015, 'SCMPWHB': 2011,
            'SMOOTHOREOCR': 2012, 'SOUTHHAKECR': 2020, 'SOUTHHAKESA': 2025, 'SOUTHHAKEWCSI': 2023, 'TREVALLYTRE7': 2015,
            'ANCHOSA': 2010, 'SARDSA': 2010, 'CTRACSA': 2010, 'DEEPCHAKESA': 2010, 'KINGKLIPSAWC': 2025, 'PTOOTHFISHPEI': 2025,
            'ALBANATL': 1995, 'ALBASATL': 1995, 'SWORDNATL': 1995, 'SWORDSATL': 1995,
            'BSQLOBSTERCSCH': 2014, 'BSQLOBSTERNCH': 2014, 'RSQLOBSTERCSCH': 2014, 'RSQLOBSTERNCH': 2014,
            'NSHRIMPCSCH': 2014, 'NSHRIMPNCH': 2014, 'CSARDCSCH': 2015, 'PATGRENADIERCH': 2014, 'PTOOTHFISHCH': 2015,
            'PANCHCCH': 2015, 'PANCHCSCH': 2014, 'PCEELCSCH': 2014, 'PCEELSCH': 2014, 'SPHAKECH': 2014, 'SBWHITCH': 2014,
            'SOUTHHAKECH': 2015, 'SSARDCH': 2015, 'YNOSESKACSCH': 2015}
    base = {r['stockid']: r for r in rows}
    t1map = {r['stockid']: set(map(int, r['eligible_years'].split(';'))) for r in tiers['t1']}
    for k, canada in (('t3x', False), ('t3cx', True)):
        out = []
        for s, r in base.items():
            elig = [int(y) for y in r['eligible_years'].split(';') if y]
            first = REAL.get(s)
            if canada and r['institution'].startswith('Canada'):
                first = 1993
            ys = sorted(t1map.get(s, set()) | ({y for y in elig if y >= first} if first else set()))
            at = max(int(r['ascertain_to']), 2024)
            if not ys or ys[0] > at:
                continue
            nr = dict(r)
            nr.update(first_pred_year=ys[0], ascertain_from=ys[0], last_pred_year=ys[-1], n_eligible_years=len(ys),
                      eligible_years=';'.join(map(str, ys)), gaps_in_eligibility=int(len(ys) != ys[-1] - ys[0] + 1), ascertain_to=at)
            out.append(nr)
        tiers[k] = out
        dropped[k] = sorted(set(base) - {x['stockid'] for x in out})
    # Observation-extension variants (December 19, 2026): outcome observation extended to 2024 for every
    # stock, as if newer assessments were added (the extraction deferred on December 18 outside the U.S.).
    for k in ('t1', 't2'):
        tiers[k + 'x'] = [dict(r, ascertain_to=max(int(r['ascertain_to']), 2024)) for r in tiers[k]]
        dropped[k + 'x'] = dropped[k]
    summary = {'run': info, 'input_hashes': hashes, 'rules': __doc__, 'tiers': {}}
    for k, rs in tiers.items():
        with (SIM / f'dated_inputs_{k}.csv').open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rs)
        summary['tiers'][k] = {'stocks': len(rs), 'stock_years': sum(int(x['n_eligible_years']) for x in rs), 'dropped': dropped[k]}
    summary['original'] = {'stocks': len(rows), 'stock_years': sum(int(x['n_eligible_years']) for x in rows)}
    (SIM / 'dated_inputs.json').write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps({k: v['stock_years'] for k, v in summary['tiers'].items()}))


if __name__ == '__main__':
    main()
