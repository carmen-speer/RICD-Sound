"""Field check 5: ordinary reporting noise in catch and catch-limit series, by region.
Pooled statistics only: no stock-level or year-level value leaves this script.
No outcome data (closures, moratoria, collapse) is read.
Written by Claude, December 14, 2026, reusing the release machinery of field check 4.

Two noise measures, both in the registered distance d = g/(1+g), g = |ln x - ln y|:
  A. across assessments: the same stock, series (tsid, which fixes family and unit) and year,
     reported by two different assessments (each assessment's value taken from the latest
     release that carries it); this matches the Stock SMART check of December 13.
  B. across releases: the same assessment, series and year in two consecutive parsed
     releases (pure curation and correction noise).
  C. across assessments with each pair's constant level shift removed (added December 14, 2026,
     second run): for two assessments of the same stock and series sharing at least three
     non-terminal years, the median log ratio between them (a change of definition, unit basis
     or stock boundary shifts the whole series by a constant factor) is subtracted, and the
     residual year-to-year scatter is the noise. The removals test compares a limit and a catch
     from the same assessment, so only this scatter can enter it.
Primary statistics exclude each series' terminal year (often provisional); a sensitivity
set includes it. Families: Cpair (the catch paired with the limit, the removals reading),
TC and TL (total catch and landings, sensitivity) and TAC (the limit itself: limit-side noise).
"""
import json
import math
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path

import sound_field_check_4 as fc4
from sound_field_check_4 import Stop, problem, stop, now

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/field_check'
FAMILIES = ('Cpair', 'TC', 'TL', 'TAC')
THRESHOLDS = {'10pct': math.log(1.1) / (1 + math.log(1.1)),
              '20pct': math.log(1.2) / (1 + math.log(1.2)),
              '30pct': math.log(1.3) / (1 + math.log(1.3))}
UNIT_FACTORS = (1000.0, 2.20462)
MIN_STOCKS_FOR_OWN_ROW = 3


class NoiseData:
    """Collects values for the four families only; same interface as fc4.ReleaseData."""
    def __init__(self):
        self.values = {}            # (assessid, stockid, tsid, year) -> value
        self.stocks = {}            # stockid -> region
        self.assess = set()
        self.tables = set()

    def consume(self, kind, iterator, header, context):
        if kind == 'stock':
            for n, r in fc4.projected(iterator, header, ('stockid', 'region'), (), context):
                if r['stockid']:
                    self.stocks[r['stockid']] = r['region'] or 'unknown'
        elif kind == 'assessment':
            for n, r in fc4.projected(iterator, header, ('assessid',), (), context):
                if r['assessid']:
                    self.assess.add(r['assessid'])
        else:
            for n, r in fc4.projected(iterator, header, (*fc4.TS, 'tsvalue'), (), context):
                family = fc4.series_family(r['tsid'])
                if family not in FAMILIES:
                    continue
                year = fc4.integer_series_year(r['tsyear'])
                if year is None:
                    continue
                try:
                    v = float(r['tsvalue'])
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(v):
                    continue
                self.values[(r['assessid'], r['stockid'], r['tsid'], year)] = v
        self.tables.add(kind)

    def validate(self, record_id):
        if self.tables != {'assessment', 'stock', 'timeseries'}:
            stop('incomplete_tables', record_id=record_id, tables=sorted(self.tables))


def parse_release(r, tmp):
    """As fc4.release, with NoiseData. Returns (label, date, record_id, data) or None."""
    md = r['metadata']; rid = str(r['id']); day = md.get('publication_date')
    label = md.get('version')
    label = (label + (' extended' if 'extended' in str(md.get('title', '')).casefold() else '')) if label else label
    data = NoiseData(); failed = False
    for f in sorted(r.get('files', []), key=lambda x: x['key']):
        key = f['key']; entry = {}; path = tmp / 'archive'
        try:
            url = f.get('links', {}).get('content') or f.get('links', {}).get('self')
            if not url: stop('missing_download_url', record_id=rid, path=key)
            fc4.request(url, f'{rid}/{key}', path)
            if fc4.checksum(path, f.get('checksum')) is not True:
                stop('checksum_failed_or_unsupported', record_id=rid, path=key)
            fc4.inspect(path, key, data, entry, tmp)
        except Stop:
            failed = True
        except Exception:
            failed = True; problem('archive_read_failed', record_id=rid, path=key)
        finally:
            path.unlink(missing_ok=True)
    try:
        if not label or not day: stop('missing_release_metadata', record_id=rid)
        date.fromisoformat(day)
        if not failed: data.validate(rid)
    except (Stop, ValueError):
        failed = True
    return None if failed else (label, day, rid, data)


def distance(x, y):
    g = abs(math.log(x) - math.log(y))
    return g / (1 + g)


def unit_artifact(x, y):
    ratio = max(x, y) / min(x, y)
    return any(abs(ratio / u - 1) <= 0.02 for u in UNIT_FACTORS)


def quantile(sorted_values, q):
    if not sorted_values: return None
    pos = (len(sorted_values) - 1) * q
    lo = math.floor(pos); hi = math.ceil(pos)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def summarise(comparisons):
    """comparisons: list of (stockid, d, artifact). Pooled statistics only."""
    out = {}
    for name, keep in (('all', lambda a: True), ('unit_artifacts_removed', lambda a: not a)):
        rows = [(s, d) for s, d, a in comparisons if keep(a)]
        ds = sorted(d for s, d in rows)
        per_stock = defaultdict(list)
        for s, d in rows: per_stock[s].append(d)
        stock_p95 = sorted(quantile(sorted(v), 0.95) for v in per_stock.values())
        out[name] = dict(
            comparisons=len(ds), stocks=len(per_stock),
            share_exactly_zero=(sum(d == 0 for d in ds) / len(ds)) if ds else None,
            p50=quantile(ds, .5), p75=quantile(ds, .75), p90=quantile(ds, .9),
            p95=quantile(ds, .95), p99=quantile(ds, .99),
            share_at_or_above={k: (sum(d >= t for d in ds) / len(ds)) if ds else None for k, t in THRESHOLDS.items()},
            median_of_stock_p95=quantile(stock_p95, .5),
            share_of_stocks_with_p95_at_or_above_20pct=(sum(p >= THRESHOLDS['20pct'] for p in stock_p95) / len(stock_p95)) if stock_p95 else None)
    out['unit_artifact_count'] = sum(1 for _, _, a in comparisons if a)
    return out


def by_region(comparisons, region_of, panel):
    """comparisons: list of (stockid, d, artifact). Regions with fewer than 3 stocks are pooled."""
    groups = defaultdict(list)
    for c in comparisons: groups[region_of.get(c[0], 'unknown')].append(c)
    result = {'overall': summarise(comparisons),
              'panel_only': summarise([c for c in comparisons if c[0] in panel]),
              'regions': {}, 'regions_pooled_small': []}
    small = []
    for region, cs in sorted(groups.items()):
        if len({c[0] for c in cs}) >= MIN_STOCKS_FOR_OWN_ROW:
            result['regions'][region] = summarise(cs)
            result['regions'][region]['panel_only'] = summarise([c for c in cs if c[0] in panel])
        else:
            small.extend(cs); result['regions_pooled_small'].append(region)
    if small: result['regions']['other_small_regions_pooled'] = summarise(small)
    return result


def terminal_years(values):
    last = {}
    for (a, s, t, y) in values:
        k = (a, s, t)
        if y > last.get(k, -10**9): last[k] = y
    return last


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'retrieval_start': now(), 'method': __doc__.strip(), 'thresholds_d': THRESHOLDS}
    failed = False
    try:
        concept, records = fc4.discover()
        parsed = []
        with tempfile.TemporaryDirectory() as d:
            for rid, r in sorted(records.items()):
                result = parse_release(r, Path(d))
                if result is None: failed = True; problem('release_not_parsed', record_id=rid)
                else: parsed.append(result)
        if not parsed: stop('no_release_parsed')
        parsed.sort(key=lambda x: (x[1], x[2]))
        report['releases_parsed'] = [dict(release_label=l, release_date=dt, record_id=rid) for l, dt, rid, _ in parsed]

        region_of = {}
        for _, _, _, data in parsed: region_of.update(data.stocks)  # latest release wins
        coverage = json.loads((OUT / 'ram_legacy_coverage.json').read_text(encoding='utf-8'))
        panel = {r['stockid'] for r in coverage['stocks'] if r['status_overlap']['overlapping_assessment_pairs'] >= 1}
        if len(panel) != 303: stop('panel_count', found=len(panel))

        # Measure A: latest value per (assessid, stockid, tsid, year), then across assessments.
        latest = {}
        for _, _, _, data in parsed: latest.update(data.values)
        last = terminal_years(latest)
        cells = defaultdict(list)  # (stockid, tsid, year) -> [(assessid, value, is_terminal)]
        for (a, s, t, y), v in latest.items():
            cells[(s, t, y)].append((a, v, y == last[(a, s, t)]))
        measure_a = {}
        for family in FAMILIES:
            primary, with_terminal = [], []
            for (s, t, y), entries in cells.items():
                if fc4.series_family(t) != family or len(entries) < 2: continue
                for i in range(len(entries)):
                    for j in range(i + 1, len(entries)):
                        (a1, v1, t1), (a2, v2, t2) = entries[i], entries[j]
                        if v1 <= 0 or v2 <= 0: continue
                        c = (s, distance(v1, v2), unit_artifact(v1, v2))
                        with_terminal.append(c)
                        if not (t1 or t2): primary.append(c)
            measure_a[family] = dict(terminal_years_excluded=by_region(primary, region_of, panel),
                                     terminal_years_included=by_region(with_terminal, region_of, panel))
        report['measure_A_across_assessments'] = measure_a

        # Measure C: per pair of assessments, residual scatter after removing the median log ratio.
        series = defaultdict(dict)  # (stockid, tsid, assessid) -> {year: value}, non-terminal, positive
        for (a, s, t, y), v in latest.items():
            if v > 0 and y != last[(a, s, t)]:
                series[(s, t, a)][y] = v
        by_st = defaultdict(list)
        for (s, t, a), ys in series.items(): by_st[(s, t)].append(ys)
        measure_c = {}
        for family in FAMILIES:
            comps = []
            for (s, t), lst in by_st.items():
                if fc4.series_family(t) != family or len(lst) < 2: continue
                for i in range(len(lst)):
                    for j in range(i + 1, len(lst)):
                        shared = sorted(set(lst[i]) & set(lst[j]))
                        if len(shared) < 3: continue
                        logs = sorted(math.log(lst[i][y]) - math.log(lst[j][y]) for y in shared)
                        n = len(logs); shift = logs[n // 2] if n % 2 else (logs[n // 2 - 1] + logs[n // 2]) / 2
                        for y in shared:
                            g = abs(math.log(lst[i][y]) - math.log(lst[j][y]) - shift)
                            comps.append((s, g / (1 + g), False))
            measure_c[family] = by_region(comps, region_of, panel)
        report['measure_C_level_shift_removed'] = measure_c
        del cells

        # Measure B: the same assessment, series and year in consecutive parsed releases.
        measure_b = {}
        for family in FAMILIES:
            comps = []
            for (_, _, _, prev), (_, _, _, cur) in zip(parsed, parsed[1:]):
                for k, v2 in cur.values.items():
                    if fc4.series_family(k[2]) != family: continue
                    v1 = prev.values.get(k)
                    if v1 is None or v1 <= 0 or v2 <= 0: continue
                    comps.append((k[1], distance(v1, v2), unit_artifact(v1, v2)))
            measure_b[family] = by_region(comps, region_of, panel)
        report['measure_B_across_releases'] = measure_b
    except Stop:
        failed = True
    except Exception:
        failed = True; problem('unexpected_failure')
    report['retrieval_end'] = now(); report['complete'] = not failed
    fc4.jsonout(OUT / 'ram_noise_by_region.json', report)
    fc4.jsonout(OUT / 'ram_noise_problems.json', fc4.PROBLEMS)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
