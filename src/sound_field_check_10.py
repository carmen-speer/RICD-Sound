"""Field check 10: which biomass each published limit reference point is defined in (RAM; metadata only).
Written by Claude, December 17, 2026, under the Alaska floor ruling (option A, condition d: a
spawning-biomass threshold is compared only with a spawning-biomass series, and a total-biomass
threshold only with a total-biomass series).

For each of the 136 scoreable removals stocks (ten or more joint years of limit, catch and absolute
biomass, from field check 9), lists the biomass reference-point identifiers (bioid) that RAM fills
for the stock, grouped by family (the part before the unit), and whether a spawning-biomass or
total-biomass limit or MSY reference point exists. Reads only stockid, bioid and whether the value
cell is filled; never the value or the notes. Output: data/field_check/limit_refpoint_basis.json
"""
import json
import platform
import shutil
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

from sound_field_check import API_URL, ARCHIVE_NAME, FALLBACK_URL, get_json, download, calculate_md5
from sound_eligibility import rows, sha, now, ROOT

OUT = ROOT / 'data/field_check'
SSB_LIMIT, TB_LIMIT = ('SSBlim',), ('TBlim',)
SSB_MSY, TB_MSY = ('SSBmsy',), ('TBmsy',)
KEEP = {'SSBlim', 'TBlim', 'SSBmsy', 'TBmsy'}


def scoreable():
    recs = json.loads((OUT / 'biomass_type_check.json').read_text())['stocks']
    out = {r['stockid']: ('ssb' if r['limit_catch_ssb_years'] >= 10 else 'tb_only') for r in recs
           if r['limit_catch_ssb_years'] >= 10 or r['limit_catch_tb_years'] >= 10}
    if len(out) != 136:
        raise SystemExit(f'expected 136 scoreable stocks, found {len(out)}')
    return out


def workbook(tmp, hashes, info):
    try:
        record = get_json(API_URL)
    except Exception:
        record = None
    url = FALLBACK_URL
    if record is not None:
        m = [r for r in record.get('files', []) if r.get('key') == ARCHIVE_NAME]
        if len(m) != 1:
            raise SystemExit('archive name not found')
        url = m[0].get('links', {}).get('content') or m[0].get('links', {}).get('self')
    path = tmp / 'ram.zip'
    download(url, path)
    if calculate_md5(path) != 'ed6d7cd3f7da1fdcbc60015c3d65014b':
        raise SystemExit('archive md5 differs from the registered release')
    hashes['ram_archive'] = sha(path)
    info['ram'] = {'url': url, 'retrieved': now()}
    with zipfile.ZipFile(path) as z:
        mem = [m for m in z.infolist() if not m.is_dir() and m.filename.endswith('(assessment data only).xlsx')]
        if len(mem) != 1:
            raise SystemExit('workbook not found')
        dest = tmp / 'ram.xlsx'
        with z.open(mem[0]) as src, dest.open('wb') as dst:
            shutil.copyfileobj(src, dst)
    return openpyxl.load_workbook(dest, read_only=True, data_only=True, keep_links=False)


def main():
    info = {'run_utc': now(), 'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'code_sha256': sha(Path(__file__))}
    hashes = {}
    target = scoreable()
    filled = defaultdict(set)
    with tempfile.TemporaryDirectory() as t:
        wb = workbook(Path(t), hashes, info)
        try:
            info['sheets'] = list(wb.sheetnames)
            for n, r in rows(wb, 'bioparams', ('stockid', 'bioid'), presence=('biovalue',)):
                if r['stockid'] in target and r['biovalue'] and isinstance(r['bioid'], str):
                    filled[r['stockid']].add(r['bioid'])
        finally:
            wb.close()
    records = []
    for s, kind in sorted(target.items()):
        fams = sorted({b.split('-', 1)[0] for b in filled[s]} & KEEP)  # whitelist: never list other families (December 18, 2026 exposure)
        rec = {'stockid': s, 'biomass_series': kind, 'bioid_families': fams,
               'ssb_limit': any(f in SSB_LIMIT for f in fams), 'tb_limit': any(f in TB_LIMIT for f in fams),
               'ssb_msy': any(f in SSB_MSY for f in fams), 'tb_msy': any(f in TB_MSY for f in fams)}
        rec['matching_limit'] = rec['ssb_limit'] if kind == 'ssb' else rec['tb_limit']
        records.append(rec)

    def tally(rs):
        return {'stocks': len(rs), 'matching_limit': sum(r['matching_limit'] for r in rs),
                'ssb_limit': sum(r['ssb_limit'] for r in rs), 'tb_limit': sum(r['tb_limit'] for r in rs),
                'ssb_msy': sum(r['ssb_msy'] for r in rs), 'tb_msy': sum(r['tb_msy'] for r in rs),
                'no_limit_of_either_kind': sum(not (r['ssb_limit'] or r['tb_limit']) for r in rs)}

    summary = {'all_136': tally(records), 'ssb_series': tally([r for r in records if r['biomass_series'] == 'ssb']),
               'tb_only_series': tally([r for r in records if r['biomass_series'] == 'tb_only']),
               'bioid_family_counts': dict(Counter(f for r in records for f in r['bioid_families']).most_common()),  # whitelisted families only
               'notes': ['Presence only: a bioid counts when its value cell is filled for the stock in any assessment; no value or note is read.',
                         'matching_limit: a limit reference point in the same biomass as the stock\'s scoreable series (spawning where a spawning series qualifies, otherwise total).',
                         'Only the biomass limit and MSY families (SSBlim, TBlim, SSBmsy, TBmsy) are listed; all other parameter families are withheld.']}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'limit_refpoint_basis.json').write_text(json.dumps({'run': info, 'input_hashes': hashes, 'summary': summary, 'stocks': records}, indent=2, sort_keys=True, default=str))
    print(json.dumps({'stocks': len(records), 'matching_limit': summary['all_136']['matching_limit']}))


if __name__ == '__main__':
    main()
