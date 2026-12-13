"""Archived RAM releases: metadata and measurement presence only. No test.
Written by ChatGPT; reviewed and corrected by Claude, December 12, 2026."""
import csv
import hashlib
import json
import re
import shutil
import tarfile
import tempfile
import time
import zipfile
from collections import defaultdict, Counter
from datetime import datetime, timezone, date
from pathlib import Path, PurePosixPath
import requests
import openpyxl
from sound_field_check import calculate_md5
from sound_field_check_2 import integer_series_year, series_family

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/field_check'
API = 'https://zenodo.org/api/records/14043031'
STATUS = ('SSBdivSSBmsy','TBdivTBmsy','BdivBmsytouse','BdivBmsypref')
ASSESS = ('assessid','stockid','assessyear','assesssource','daterecorded')
STOCK = ('stockid','stocklong','region','areaid')
TS = ('assessid','stockid','tsid','tsyear')
PROBLEMS = []

class Stop(Exception): pass

def now(): return datetime.now(timezone.utc).isoformat()

def problem(code, **metadata):
    PROBLEMS.append(dict(code=code, **metadata))

def stop(code, **metadata):
    problem(code, **metadata)
    raise Stop()

def present(cell):
    # Same predicate as sound_eligibility.py; only presence leaves this function.
    import math
    return cell is not None and not (isinstance(cell,float) and math.isnan(cell)) and not (isinstance(cell,str) and (not cell.strip() or cell.strip() in ('NA','NULL')))

def request(url, context, destination=None):
    # Three retries after the initial request. Never emit response bodies/errors.
    for attempt in range(1,5):
        try:
            with requests.get(url,timeout=(30,180),stream=destination is not None) as response:
                response.raise_for_status()
                if destination is None: return response.json()
                with destination.open('wb') as f:
                    for chunk in response.iter_content(chunk_size=1024*1024): f.write(chunk)
                return
        except Exception:
            problem('request_failed',context=context,attempt=attempt)
            if destination is not None: destination.unlink(missing_ok=True)
            if attempt<4: time.sleep(15*2**(attempt-1))
    raise Stop()

def discover():
    anchor=request(API,'anchor'); concept=anchor.get('conceptrecid')
    if not concept: stop('missing_conceptrecid')
    url=anchor.get('links',{}).get('versions') or f'https://zenodo.org/api/records?q=conceptrecid:{concept}&all_versions=true&sort=version'
    seen=set(); records={}; expected=None
    while url:
        if url in seen: stop('pagination_cycle')
        seen.add(url); page=request(url,'versions')
        hits=page.get('hits',{}); batch=hits.get('hits')
        if not isinstance(batch,list): stop('versions_schema')
        total=hits.get('total'); total=total.get('value') if isinstance(total,dict) else total
        if isinstance(total,int): expected=total
        for r in batch:
            if str(r.get('conceptrecid'))!=str(concept): stop('concept_mismatch',record_id=r.get('id'))
            records[str(r['id'])]=r
        url=page.get('links',{}).get('next')
    if expected is not None and len(records)!=expected: stop('pagination_incomplete',expected=expected,found=len(records))
    if str(anchor['id']) not in records: stop('anchor_missing_from_versions')
    # Earlier RAM Legacy releases are published as separate Zenodo records, not as versions of
    # this concept: find them by title search (record metadata only) and include all their versions.
    url='https://zenodo.org/api/records?q=title:%22RAM%20Legacy%20Stock%20Assessment%20Database%22&all_versions=true&size=25&sort=newest'  # anonymous Zenodo requests allow at most 25 per page
    seen_search=set()
    while url:
        if url in seen_search: stop('search_pagination_cycle')
        seen_search.add(url)
        try: page=request(url,'search')
        except Stop:
            problem('search_failed_continuing_with_versions_only'); break
        batch=page.get('hits',{}).get('hits')
        if not isinstance(batch,list): stop('search_schema')
        for r in batch:
            title=str(r.get('metadata',{}).get('title',''))
            if 'ram legacy' in title.casefold() and 'stock assessment database' in title.casefold() and 'geospatial' not in title.casefold(): records.setdefault(str(r['id']),r)
            else: problem('search_hit_skipped',record_id=r.get('id'))
        url=page.get('links',{}).get('next')
    return concept,records

def checksum(path, declared):
    if not isinstance(declared,str) or ':' not in declared: return None
    algorithm,expected=declared.split(':',1)
    if algorithm=='md5': actual=calculate_md5(path)
    else:
        try:
            with path.open('rb') as f: actual=hashlib.file_digest(f,algorithm).hexdigest()
        except ValueError: return None
    return actual.lower()==expected.lower()

def table_kind(name):
    stem=PurePosixPath(name).stem.casefold()
    if stem in ('assessment','stock'): return stem
    if re.fullmatch(r'timeseries(?:[._-]\d+)?',stem): return 'timeseries'
    return None

def sheet_kind(name): return table_kind(name+'.csv')

def has_fields(kind,header):
    # Documentation workbooks reuse table names as sheet names; a data table carries the fields.
    need={'assessment':ASSESS,'stock':STOCK,'timeseries':(*TS,'tsvalue')}[kind]
    names={x.casefold() for x in header if isinstance(x,str)}
    return all(f.casefold() in names for f in need)

def scalar(x):
    # Normalise to text so the same table read from xlsx and from csv compares equal.
    if x is None: return ''
    if isinstance(x,datetime): return x.date().isoformat() if (x.hour,x.minute,x.second,x.microsecond)==(0,0,0,0) else x.isoformat()
    if isinstance(x,date): return x.isoformat()
    if isinstance(x,float) and x.is_integer(): return str(int(x))
    return str(x).strip()

def projected(iterator, header, fields, presence, context):
    positions={}
    for field in (*fields,*presence):
        matches=[i for i,x in enumerate(header) if isinstance(x,str) and x.casefold()==field.casefold()]
        if len(matches)!=1: stop('missing_or_ambiguous_field',table=context,field=field,row=1)
        positions[field]=matches[0]
    for n,row in enumerate(iterator,2):
        # Read-only workbooks and some CSVs drop trailing empty cells: a missing cell is empty.
        cell=lambda i: row[i] if i<len(row) else None
        yield n,{**{f:scalar(cell(positions[f])) for f in fields},**{f:present(cell(positions[f])) for f in presence}}

class ReleaseData:
    def __init__(self):
        self.assess={}; self.stocks={}; self.families=defaultdict(set); self.years=defaultdict(set); self.ts_stocks=defaultdict(set); self.tables=set()
    def consume(self,kind,iterator,header,context):
        fields,presence={'assessment':(ASSESS,()),'stock':(STOCK,()),'timeseries':(TS,('tsvalue',))}[kind]
        for n,r in projected(iterator,header,fields,presence,context):
            if kind=='stock':
                s=r['stockid']
                if not present(s): stop('missing_stockid',table=context,row=n)
                s=str(s); r['stockid']=s
                if s in self.stocks and self.stocks[s]!=r: problem('conflicting_stock',stockid=s,table=context,row=n); continue
                self.stocks[s]=r
            else:
                a,s=r['assessid'],r['stockid']
                if not present(a) or not present(s): stop('missing_identifier',table=context,row=n)
                a,s=str(a),str(s); r.update(assessid=a,stockid=s)
                if kind=='assessment':
                    if a in self.assess and self.assess[a]!=r: problem('conflicting_assessment',assessid=a,table=context,row=n); continue
                    self.assess[a]=r
                else:
                    t=r['tsid']; family=series_family(t); self.ts_stocks[a].add(s)
                    if not family: problem('missing_tsid',assessid=a,table=context,row=n); continue
                    self.families[a].add(family)
                    if family in STATUS:
                        ys=self.years[a,s,str(t)]
                        y=integer_series_year(r['tsyear'])
                        if y is None: problem('unparsed_year',assessid=a,table=context,row=n)
                        elif r['tsvalue']: ys.add(y)
        self.tables.add(kind)
    def validate(self,record_id):
        if self.tables!={'assessment','stock','timeseries'}: stop('incomplete_tables',record_id=record_id,tables=sorted(self.tables))
        for a,stocks in self.ts_stocks.items():
            if a not in self.assess or stocks!={self.assess[a]['stockid']}: problem('timeseries_identifier_mismatch',record_id=record_id,assessid=a)
        for a,r in self.assess.items():
            if r['stockid'] not in self.stocks: problem('assessment_stock_missing',record_id=record_id,assessid=a)

def workbook(path,context,data,inventory):
    wb=openpyxl.load_workbook(path,read_only=True,data_only=True,keep_links=False)
    try:
        kinds={sheet_kind(n) for n in wb.sheetnames}
        candidate={'assessment','timeseries'}<=kinds
        entry=dict(path=context,format='xlsx',assessment_data=candidate,headers={}); inventory.append(entry)
        for name in wb.sheetnames:
            ws=wb[name]; ws.reset_dimensions(); it=ws.iter_rows(values_only=True); header=next(it,())
            entry['headers'][name]=[scalar(x) for x in header]
            kind=sheet_kind(name)
            if candidate and kind and has_fields(kind,header): data.consume(kind,it,header,context+'::'+name)
            elif candidate and kind: problem('table_name_without_fields',table=context+'::'+name)
    finally: wb.close()

def member(path,name,data,inventory):
    suffix=PurePosixPath(name).suffix.casefold()
    if suffix=='.xlsx': workbook(path,name,data,inventory)
    elif suffix=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:
            it=csv.reader(f); header=next(it,[]); inventory.append(dict(path=name,format='csv',headers=header))
            kind=table_kind(name)
            if kind and has_fields(kind,header): data.consume(kind,it,header,name)
            elif kind: problem('table_name_without_fields',table=name)
    elif suffix in ('.mdb','.accdb','.rdata','.rda','.sql'):
        inventory.append(dict(path=name,format=suffix[1:],parsed=False)); problem('format_unparsed',path=name)

def inspect(path,key,data,entry,tmp):
    entry['members']=[]; entry['formats']=[]
    def process(name,size,stream):
        entry['members'].append(dict(path=name,size=size))
        suffix=PurePosixPath(name).suffix.casefold()
        if suffix not in ('.xlsx','.csv','.mdb','.accdb','.rdata','.rda','.sql'): return
        if suffix in ('.mdb','.accdb','.rdata','.rda','.sql'):
            member(path,name,data,entry['formats']); return
        dest=tmp/('member'+suffix)
        try:
            with dest.open('wb') as f: shutil.copyfileobj(stream,f)
            member(dest,name,data,entry['formats'])
        finally: dest.unlink(missing_ok=True)
    if zipfile.is_zipfile(path) and not key.casefold().endswith('.xlsx'):
        with zipfile.ZipFile(path) as z:
            for m in sorted(z.infolist(),key=lambda x:x.filename):
                if m.is_dir(): entry['members'].append(dict(path=m.filename,size=m.file_size)); continue
                with z.open(m) as f: process(m.filename,m.file_size,f)
    elif tarfile.is_tarfile(path):
        with tarfile.open(path,'r:*') as z:
            for m in z:
                if not m.isfile(): entry['members'].append(dict(path=m.name,size=m.size)); continue
                with z.extractfile(m) as f: process(m.name,m.size,f)
    elif PurePosixPath(key).suffix.casefold() in ('.xlsx','.csv','.mdb','.accdb','.rdata','.rda','.sql'):
        entry['members'].append(dict(path=key,size=path.stat().st_size)); member(path,key,data,entry['formats'])
    else: problem('format_unparsed',path=key); entry['formats'].append(dict(path=key,format=PurePosixPath(key).suffix,parsed=False))

def release(r,tmp):
    md=r['metadata']; rid=str(r['id']); day=md.get('publication_date')
    # Standard and extended editions share a version label, so the edition is part of the release label.
    label=md.get('version'); label=(label+(' extended' if 'extended' in str(md.get('title','')).casefold() else '')) if label else label
    info=dict(record_id=rid,doi=md.get('doi',r.get('doi')),release_label=label,publication_date=day,title=md.get('title'),files=[],retrieval_start=now(),status='incomplete')
    data=ReleaseData(); failed=False
    for f in sorted(r.get('files',[]),key=lambda x:x['key']):
        key=f['key']; entry={k:f.get(k) for k in ('key','size','checksum')}; info['files'].append(entry)
        path=tmp/'archive'; start=len(PROBLEMS)
        try:
            url=f.get('links',{}).get('content') or f.get('links',{}).get('self')
            if not url: stop('missing_download_url',record_id=rid,path=key)
            request(url,f'{rid}/{key}',path); entry['retrieved']=now()
            entry['checksum_ok']=checksum(path,f.get('checksum'))
            if entry['checksum_ok'] is not True: stop('checksum_failed_or_unsupported',record_id=rid,path=key)
            if f.get('size') is not None and path.stat().st_size!=f['size']: stop('size_mismatch',record_id=rid,path=key)
            inspect(path,key,data,entry,tmp)
        except Stop: failed=True
        except Exception: failed=True; problem('archive_read_failed',record_id=rid,path=key)
        finally:
            for p in PROBLEMS[start:]: p.setdefault('record_id',rid)
            path.unlink(missing_ok=True)
    try:
        if not label or not day: stop('missing_release_metadata',record_id=rid)
        date.fromisoformat(day)
        if not failed: data.validate(rid)
    except (Stop,ValueError): failed=True
    if not failed:
        info['status']='parsed'; info['counts']=dict(stocks=len(data.stocks),assessments=len(data.assess),status_families={f:sum(f in data.families[a] for a in data.assess) for f in STATUS}); info['stocks']=[data.stocks[s] for s in sorted(data.stocks)]
    info['retrieval_end']=now()
    return info,None if failed else data

def csvout(path,fields,rows,keys):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n'); w.writeheader(); w.writerows(sorted(rows,key=lambda r:tuple(str(r[k]) for k in keys)))

def jsonout(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,default=str)+'\n',encoding='utf-8',newline='\n')

def main():
    OUT.mkdir(parents=True,exist_ok=True); inventory={'retrieval_start':now(),'releases':[]}; parsed=[]; ar=[]; yr=[]; failed=False
    try:
        concept,records=discover(); inventory['conceptrecid']=concept
        with tempfile.TemporaryDirectory() as d:
            for rid,r in sorted(records.items()):
                info,data=release(r,Path(d)); inventory['releases'].append(info)
                if data is not None: parsed.append((info,data))
                else: failed=True
        labels=[i['release_label'] for i,d in parsed]
        if len(set(labels))!=len(labels): stop('STOP_duplicate_release_labels')
        parsed.sort(key=lambda x:(x[0]['publication_date'],x[0]['record_id']))
        appearances=defaultdict(list); stockids=defaultdict(set)
        for i,d in parsed:
            for a,r in d.assess.items():
                appearances[a].append(dict(release_label=i['release_label'],release_date=i['publication_date'],record_id=i['record_id'])); stockids[a].add(r['stockid'])
        inventory['assessment_availability']={a:dict(first_release_label=rs[0]['release_label'],first_release_date=rs[0]['release_date'],releases=rs) for a,rs in sorted(appearances.items())}
        for a,ss in sorted(stockids.items()):
            if len(ss)>1: problem('assessid_stockid_changed',assessid=a,stockids=sorted(ss))
        for i,d in parsed:
            label=i['release_label']; day=i['publication_date']
            for a,r in d.assess.items():
                ar.append(dict(release_label=label,release_date=day,**r,status_families=';'.join(sorted(d.families[a]&set(STATUS))),first_release='yes' if appearances[a][0]['record_id']==i['record_id'] else 'no'))
            for (a,s,t),ys in d.years.items(): yr.append(dict(release_label=label,assessid=a,stockid=s,tsid=t,years_present=';'.join(map(str,sorted(ys)))))
        baseline=next(((i,d) for i,d in parsed if i['record_id']=='14043031'),None)
        if baseline is None: stop('baseline_unavailable')
        bi,bd=baseline
        for i,d in parsed:
            if i['publication_date']<bi['publication_date']:
                for s in sorted(set(bd.stocks)-set(d.stocks)): problem('stock_absent_earlier_release',stockid=s,record_id=i['record_id'])
        coverage=json.loads((OUT/'ram_legacy_coverage.json').read_text(encoding='utf-8'))
        panel={r['stockid'] for r in coverage['stocks'] if r['status_overlap']['overlapping_assessment_pairs']>=1}
        if len(panel)!=303: stop('panel_count',found=len(panel))
        allids=defaultdict(set); baseids=defaultdict(set)
        for i,d in parsed:
            for a,r in d.assess.items(): allids[r['stockid']].add(a)
        for a,r in bd.assess.items(): baseids[r['stockid']].add(a)
        inventory['panel_counts']={s:dict(all_parsed_releases=len(allids[s]),v4_66=len(baseids[s])) for s in sorted(panel)}
        inventory['panel_totals']=dict(all_parsed_releases=len(set().union(*(allids[s] for s in panel))),v4_66=len(set().union(*(baseids[s] for s in panel))))
    except Stop: failed=True
    except Exception: failed=True; problem('unexpected_failure')
    inventory['retrieval_end']=now(); inventory['complete']=not failed
    inventory['availability_scope']='parsed releases only; unparsed or failed releases may contain earlier vintages'
    jsonout(OUT/'ram_releases.json',inventory)
    csvout(OUT/'ram_release_assessments.csv',('release_label','release_date',*ASSESS,'status_families','first_release'),ar,('release_label','assessid'))
    csvout(OUT/'ram_release_status_years.csv',('release_label','assessid','stockid','tsid','years_present'),yr,('release_label','assessid','tsid'))
    jsonout(OUT/'ram_releases_problems.json',PROBLEMS)
    return int(failed)

if __name__=='__main__': raise SystemExit(main())
