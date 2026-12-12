"""Metadata-only eligibility, December 12 specification revision 4.
Written by ChatGPT; reviewed and corrected by Claude, December 12, 2026.
"""
import csv
import hashlib
import json
import math
import platform
import re
import shutil
import tempfile
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, date, timezone
from pathlib import Path
from itertools import product
import openpyxl
from sound_field_check import API_URL, ARCHIVE_NAME, FALLBACK_URL, get_json, download, calculate_md5
from sound_field_check_2 import series_family, integer_series_year
from sound_field_check_3 import ALASKA_FILES, ALASKA_COLUMNS, ICES_URL, ICES_YEARS, ICES_LABEL_FIELDS, applicable_year, integer_year

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/channel_selection'
HASHES = {
 'reports/stock_crosswalk_frozen.csv':'17de9a0ce6bf250f128927acf444f48f383f6401eb527805936dc480b272bfb5',
 'reports/sound_crosswalk_review_ledger.csv':'d0c084b2defd1db7fccbc3fb375669e02ebcec9237dcf97f1fa50468e8f2ad1c',
 'data/field_check/ram_legacy_coverage.json':'a70233a50b3bfdaba8bb71ead5945d8b942eb21f199889f880008732a1342c8b',
 'data/field_check/advice_sources_check.json':'98033889e2b3b0bff2515f74d19df5285d8f205a89d65ded559411ab446e48b1'}
REVISIONS = {s:2016 for s in ('SEELNSSA1','SEELNSSA2','SEELNSSA3')}
FAMILIES = {'assessment_revision':('SSBdivSSBmsy','TBdivTBmsy','BdivBmsytouse','BdivBmsypref'), 'survey':('survB_index','survB','survB_absolute'), 'cpue':('CPUEstand','CPUE','CPUEraw','CPUEsmooth')}
ALLEGIANCE = {'survey':'mission','cpue':'operation','advice':'mission','industry_advisory':'operation','council':'split'}
KINDS = {**dict.fromkeys(('pending_approval','incompatible_unit','incompatible_scope','duplicate_route','outside_external_scope','no_enacted_limit','revision_lag_short','publication_window_exceeded'),'not_a_data_gap'), **dict.fromkeys(('unresolved_mapping','annual_applicability_unknown','reference_definition_unknown','ambiguous_series','insufficient_joint_years','missing_metadata','no_advice_issued'),'unclassified'), **dict.fromkeys(('vintage_unknown','pending_digitisation','ices_window'),'kind_1'), **dict.fromkeys(('eligible','route_overlap','method_changed','composite_reference','publication_upper_bound'),'')}
PROBLEMS=[]
class Stop(Exception): pass

def problem(stock,field,row):
    PROBLEMS.append(dict(stock=stock,field=field,row=row))

def stop(stock,field,row):
    problem(stock,field,row)
    raise Stop()

def present(cell):
    # Only this predicate receives measurement cells; no value escapes it.
    return cell is not None and not (isinstance(cell,float) and math.isnan(cell)) and not (isinstance(cell,str) and (not cell.strip() or cell.strip() in ('NA','NULL')))

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def now(): return datetime.now(timezone.utc).isoformat()

def dump(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def codes(items):
    c=sorted(set(items))
    return {'reason_codes':';'.join(c),'limitation_kinds':';'.join(KINDS[x] for x in c)}

def rows(wb,sheet,fields,presence=()):
    if sheet not in wb.sheetnames: stop('',sheet,0)
    ws=wb[sheet]; ws.reset_dimensions(); it=ws.iter_rows(values_only=True)
    header=next(it,()); positions={}
    for field in (*fields,*presence):
        matches=[i for i,x in enumerate(header) if isinstance(x,str) and x.casefold()==field.casefold()]
        if len(matches)!=1: stop('',sheet+'.'+field,1)
        positions[field]=matches[0]
    for n,row in enumerate(it,2):
        # Read-only workbooks drop trailing empty cells, so a short row means those cells are empty.
        cell=lambda i: row[i] if i<len(row) else None
        yield n,{**{f:cell(positions[f]) for f in fields},**{f:present(cell(positions[f])) for f in presence}}

def recorded_year(x):
    if isinstance(x,(date,datetime)): return x.year
    if isinstance(x,str):
        try: return datetime.fromisoformat(x.strip()).year
        except ValueError: return None
    return None

def read_ram(wb):
    stocks={}; vintages={}; series=defaultdict(lambda:defaultdict(set))
    for n,r in rows(wb,'stock',('stockid','region','areaid')):
        s=r['stockid']
        if not s or s in stocks: stop(s or '', 'stockid',n)
        stocks[s]=r
    if len(stocks)!=1514: stop('','stock_count',0)
    for n,r in rows(wb,'assessment',('stockid','assessid','assessyear','assesssource','daterecorded','assessmethod','mostrecent')):
        s,a=r['stockid'],r['assessid']
        if s not in stocks or not a or a in vintages: stop(s,'assessid',n)
        m=re.fullmatch(r'\s*(\d{4})\s*-\s*(\d{4})\s*',str(r['assessyear']))
        t=int(m[2]) if m else None
        years=[int(y) for y in re.findall(r'(?<!\d)\d{4}(?!\d)',str(r['assesssource'] or ''))]
        c=min((y for y in years if t is not None and max(1950,t)<=y<=2026),default=None)
        d=recorded_year(r['daterecorded']); p=(c or d) if t is not None else None
        route='citation' if c else 'recorded_upper_bound' if p else 'none'
        if p is None: problem(s,'publication_year',n)
        vintages[a]=dict(stockid=s,assessid=a,assessyear=r['assessyear'],terminal_year=t,citation_year=c,recorded_year=d,publication_year=p,publication_route=route,assessmethod=r['assessmethod'])
    units={}
    for n,r in rows(wb,'tsmetrics',('tsunique','tsshort','tsunitsshort')):
        t=r['tsunique']; u=r['tsunitsshort']
        if t in units and units[t]!=u: stop('', 'tsunique',n)
        units[t]=u
    for sheet in ('timeseries.1','timeseries.2','timeseries.3'):
        for n,r in rows(wb,sheet,('stockid','assessid','tsid','tsyear'),('tsvalue',)):
            s,a,t=r['stockid'],r['assessid'],r['tsid']
            if a not in vintages or vintages[a]['stockid']!=s: stop(s,'assessid',n)
            if not t: problem(s,'tsid',n); continue
            ys=series[s][(a,t)] # structural presence, even if all cells missing
            y=integer_series_year(r['tsyear'])
            if y is None: problem(s,'tsyear',n); continue
            if r['tsvalue']: ys.add(y)
    return stocks,vintages,series,units

def allowed(v,route): return v['publication_year'] is not None and (route=='all' or v['publication_route']=='citation')
def rank(v): return (v['publication_year'],v['terminal_year'],str(v['assessid']))

def assessment(s,series,vintages,route,lag,window):
    by=defaultdict(list)
    for (a,t),ys in series.items():
        if series_family(t) in FAMILIES['assessment_revision']:
            for y in ys: by[y,t].append(vintages[a])
    years=sorted({y for y,t in by}); result={}; failures={}
    for y in years:
        reasons=set()
        for family in FAMILIES['assessment_revision']:
            candidates=[]
            for (yy,t),vs in by.items():
                if yy!=y or series_family(t)!=family: continue
                valid=[v for v in vs if allowed(v,route)]
                if not valid: reasons.add('vintage_unknown'); continue
                official=[v for v in valid if v['publication_year']<=y+window]
                if not official: reasons.add('publication_window_exceeded'); continue
                o=min(official,key=rank)
                ops=[v for v in valid if v['assessid']!=o['assessid'] and v['publication_year']-o['publication_year']>=lag]
                if not ops: reasons.add('revision_lag_short'); continue
                boundary=REVISIONS.get(s)
                compatible=[v for v in ops if boundary is None or (v['publication_year']<boundary)==(o['publication_year']<boundary)]
                if not compatible: reasons.add('incompatible_scope'); continue
                p=max(compatible,key=rank); candidates.append((t,o,p))
            if len(candidates)>1:
                # No registered tie rule between distinct tsids of one family.
                reasons.add('ambiguous_series'); continue
            if candidates:
                t,o,p=candidates[0]; flags=[]
                changed=o['assessmethod']!=p['assessmethod']; composite=family.startswith('Bdiv')
                if changed: flags.append('method_changed')
                if composite: flags.append('composite_reference')
                if 'recorded_upper_bound' in (o['publication_route'],p['publication_route']): flags.append('publication_upper_bound')
                result[y]=dict(stockid=s,dimension='A',year=y,family=family,tsid=t,official_assessid=o['assessid'],official_pub_year=o['publication_year'],official_route=o['publication_route'],operational_assessid=p['assessid'],operational_pub_year=p['publication_year'],operational_route=p['publication_route'],revision_lag=p['publication_year']-o['publication_year'],method_changed='yes' if changed else 'no',composite_reference='yes' if composite else 'no',scope_check='compatible',**codes(['eligible',*flags])); break
        if y not in result: failures[y]=dict(stockid=s,dimension='A',year=y,**codes(reasons or {'missing_metadata'}))
    return result,failures

def overshoot(s,series,vintages,route,units):
    by=defaultdict(lambda:defaultdict(list)); result={}; failures={}
    for (a,t),ys in series.items():
        f=series_family(t)
        if f in ('TAC','Cpair'):
            for y in ys: by[y,a][f].append(t)
    for y in sorted({y for y,a in by}):
        candidates=[]; reasons=set()
        for (yy,a),fs in by.items():
            if yy!=y or not {'TAC','Cpair'}<=fs.keys(): continue
            if not allowed(vintages[a],route): reasons.add('vintage_unknown'); continue
            candidates.append(a)
        if candidates:
            a=max(candidates,key=lambda a:rank(vintages[a])); fs=by[y,a]
            if len(fs['TAC'])!=1 or len(fs['Cpair'])!=1: reasons.add('ambiguous_series')
            else:
                # Unit compatibility requires explicit metadata; never infer from magnitude.
                tac,catch=fs['TAC'][0],fs['Cpair'][0]
                if not units.get(tac) or units.get(tac)!=units.get(catch): reasons.add('incompatible_unit')
                else:
                    result[y]=dict(stockid=s,dimension='R',year=y,family='TAC;Cpair',tsid=tac+';'+catch,tac_assessid=a,cpair_assessid=a,**codes(['eligible'])); continue
        failures[y]=dict(stockid=s,dimension='R',year=y,**codes(reasons or {'insufficient_joint_years'}))
    return result,failures

def write_csv(path,fields,records):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n'); w.writeheader()
        for r in sorted(records,key=lambda r:tuple(str(r.get(k,'')) for k in fields)):
            w.writerow(r)

HASHES['reports/stock_crosswalk_join_keys.csv']='f5ab11535d9e1a227f1aab32b2cf673717f5ff8ed5cbf8a3daab368ec880203a'
KINDS['annual_applicability_assumed']=''
KINDS['superseded']='not_a_data_gap'
ROUTES=('all','citation_only')
SETTINGS=tuple(product((3,5,8),(2,3,4)))
V_FIELDS='stockid assessid assessyear terminal_year citation_year recorded_year publication_year publication_route assessmethod'.split()
E_FIELDS='stockid dimension reading in_frame route_set lag window eligible_years distinct_pairs eligible_at_5 eligible_at_10 eligible_at_20 reason_codes limitation_kinds flags'.split()
P_FIELDS='route_set lag window stockid dimension year family tsid official_assessid official_pub_year official_route operational_assessid operational_pub_year operational_route revision_lag method_changed composite_reference scope_check tac_assessid cpair_assessid reason_codes limitation_kinds'.split()
M_FIELDS='route_set stockid dimension messenger registered_allegiance source assessid_or_key tsid_or_label advice_form advice_basis years_present years_on_dimension selected route_overlap_years annual_note reason_codes limitation_kinds'.split()

def read_csv(path,required):
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not set(required)<=set(reader.fieldnames or []): stop('',path.name,1)
        return list(reader)

def keys_and_panel():
    cross=read_csv(ROOT/'reports/stock_crosswalk_frozen.csv',('stockid','status','approved'))
    crossmap={r['stockid']:r for r in cross}
    if len(crossmap)!=len(cross): stop('','crosswalk.stockid',0)
    keys=read_csv(ROOT/'reports/stock_crosswalk_join_keys.csv',('stockid','source','file','key','area_label','basis','annual_note'))
    km={r['stockid']:r for r in keys}
    approved={r['stockid'] for r in cross if r['approved']=='yes'}
    if len(keys)!=37 or len(km)!=37 or set(km)!=approved: stop('','join_keys.approved',0)
    for n,r in enumerate(keys,2):
        if r['source'] not in ('ices','alaska') or not r['key'] or (r['source']=='alaska' and (r['file'] not in ALASKA_FILES or not r['area_label'])) or r['stockid'] in REVISIONS: stop(r['stockid'],'join_keys',n)
    coverage=json.loads((ROOT/'data/field_check/ram_legacy_coverage.json').read_text())
    panel={r['stockid'] for r in coverage['stocks'] if r['status_overlap']['overlapping_assessment_pairs']>=1}
    if len(panel)!=303: stop('','panel_count',0)
    return crossmap,km,panel

def archive_ram(tmp,hashes,info):
    try: record=get_json(API_URL)
    except Exception: record=None
    url=FALLBACK_URL
    if record is not None:
        matches=[r for r in record.get('files',[]) if r.get('key')==ARCHIVE_NAME]
        if len(matches)!=1: stop('','archive_name',0)
        links=matches[0].get('links',{}); url=links.get('content') or links.get('self')
        if not url: stop('','archive_url',0)
    path=tmp/'ram.zip'; download(url,path)
    if calculate_md5(path)!='ed6d7cd3f7da1fdcbc60015c3d65014b': stop('','archive_md5',0)
    hashes['ram_archive']=sha(path); info['ram']={'url':url,'retrieved':now()}
    with zipfile.ZipFile(path) as z:
        members=[m for m in z.infolist() if not m.is_dir() and m.filename.endswith('(assessment data only).xlsx')]
        if len(members)!=1: stop('','workbook',0)
        dest=tmp/'ram.xlsx'
        with z.open(members[0]) as src,dest.open('wb') as dst: shutil.copyfileobj(src,dst)
    wb=openpyxl.load_workbook(dest,read_only=True,data_only=True,keep_links=False)
    try: return read_ram(wb)
    finally: wb.close()

def external(tmp,km,hashes,info):
    out=defaultdict(list); unique={}; labels=defaultdict(Counter); counts=[]; failures=0
    fields=('adviceValue','adviceValueLowerRange','adviceValueUpperRange','wantedCatch')
    for y in ICES_YEARS:
        if failures>=2: counts.append({'year':y,'status':'not_requested'}); continue
        try:
            raw=get_json(f'{ICES_URL}?year={y}')
            if not isinstance(raw,list): raise ValueError()
        except Exception:
            failures+=1; counts.append({'year':y,'status':'failed'}); problem('','ices_request',y); continue
        failures=0; counts.append({'year':y,'status':'succeeded','count':len(raw)})
        for n,r in enumerate(raw,1):
            if not isinstance(r,dict): problem('','ices_record',n); continue
            clean={f:r.get(f) for f in ICES_LABEL_FIELDS}
            clean.update({f:present(r.get(f)) for f in fields})
            k=clean['adviceKey']
            if not present(k): problem('','adviceKey',n); continue
            if k in unique and unique[k]!=clean: problem('','duplicate_adviceKey',n)
            unique.setdefault(k,clean)
        del raw
    info['ices']={'retrieved':now(),'years':counts}
    hashes['ices_metadata_presence']=hashlib.sha256(json.dumps(list(sorted(unique.values(),key=lambda r:str(r['adviceKey']))),sort_keys=True,default=str).encode()).hexdigest()
    bycode=defaultdict(list)
    for r in unique.values():
        bycode[r['stockCode']].append(r)
        for f in ('adviceComponent','adviceType'): labels[f][str(r[f])]+=1
    for s,k in km.items():
        if k['source']!='ices': continue
        byyear=defaultdict(list)
        if not bycode[k['key']]: problem(s,'ices_key_not_found',0)
        parts=[]
        for r in bycode[k['key']]:
            a,b=applicable_year(r['adviceApplicableFrom']),applicable_year(r['adviceApplicableUntil']); ay=integer_year(r['assessmentYear'])
            if b is None and a is not None and not present(r['adviceApplicableUntil']): b=a  # single-year advice
            if a is None or b is None or b<a or ay is None: problem(s,'annual_applicability_unknown',0); continue
            reason=[]
            if r['adviceCategory']=='NoAdv' or r['adviceType']=='NoAd': reason.append('no_advice_issued')
            elif r['adviceStatus']!='Advice' or r['adviceType'] not in ('Catches','Landings'): reason.append('missing_metadata')
            if r['adviceValueUnit']!='t': reason.append('incompatible_unit')
            if present(r['adviceComponent']): reason.append('incompatible_scope')
            form='point' if r['adviceValue'] else 'range' if r['adviceValueLowerRange'] and r['adviceValueUpperRange'] else ''
            if not form: reason.append('missing_metadata')
            for y in range(a,b+1):
                if 'incompatible_scope' in reason: parts.append((y,str(r['adviceKey']),form,r['adviceType'],reason))
                else: byyear[y].append((ay,str(r['adviceKey']),form,r['adviceType'],reason))
        for y,key,form,basis,reason in sorted(parts):
            out[s].append(dict(year=y,source='ices',key=key,label=k['key'],form=form,basis=basis,reasons=reason,note=k['annual_note']))
        for y,rs in sorted(byyear.items()):
            # Revised advice: the first published whole-stock record for the year is used; later ones are superseded.
            for i,(ay,key,form,basis,reason) in enumerate(sorted(rs,key=lambda r:r[:2])):
                if i: problem(s,'superseded_advice',y)
                out[s].append(dict(year=y,source='ices',key=key,label=k['key'],form=form,basis=basis,reasons=reason+(['superseded'] if i else []),note=k['annual_note']))
    for file,url in ALASKA_FILES.items():
        path=tmp/(file+'.csv'); download(url,path); hashes['alaska_'+file]=sha(path)
        info['alaska_'+file]={'url':url,'md5':calculate_md5(path),'retrieved':now()}
        lookup=defaultdict(list)
        for s,k in km.items():
            if k['source']=='alaska' and k['file']==file: lookup[k['key'],k['area_label']].append((s,k))
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if tuple(reader.fieldnames or ())!=tuple(ALASKA_COLUMNS): stop('','alaska_header',1)
            for n,r in enumerate(reader,2):
                for s,k in lookup[r['SPECIES_GROUP_LABEL'],r['AREA_LABEL']]:
                    y=integer_year(r['YEAR'])
                    if y is None: problem(s,'YEAR',n); continue
                    out[s].append(dict(year=y,source='alaska',key=file,label=';'.join((k['key'],k['area_label'],r['FMP_AREA_CODE'])),form='point',basis='ABC',reasons=[] if present(r['ACCEPTABLE_BIOLOGICAL_CATCH']) else ['missing_metadata'],note=k['annual_note']))
    return out,labels

def year_text(ys): return ';'.join(map(str,sorted(ys)))
def yes(x): return 'yes' if x else 'no'
def eligibility(s,reading,route,lag,window,ys,distinct='',reasons=(),flags=(),in_frame=True):
    threshold=5 if reading=='assessment_revision' else 10
    reasons=set(reasons); flags=set(flags)
    if len(ys)>=threshold: reasons={'eligible'}
    else: reasons.add('insufficient_joint_years')
    return dict(stockid=s,dimension='A' if reading in ('assessment_revision','survey','cpue') else 'R',reading=reading,in_frame=yes(in_frame),route_set=route,lag=lag,window=window,eligible_years=len(ys),distinct_pairs=distinct,**{f'eligible_at_{k}':yes(len(ys)>=k) for k in (5,10,20)},**codes(reasons),flags=';'.join(sorted(flags)))

def messenger(s,m,route,source,key,label,ys,dim,selected,reasons=(),form='',basis='',overlap=(),note=''):
    return dict(route_set=route,stockid=s,dimension='A' if m in ('survey','cpue') else 'R',messenger=m,registered_allegiance=ALLEGIANCE[m],source=source,assessid_or_key=key,tsid_or_label=label,advice_form=form,advice_basis=basis,years_present=year_text(ys),years_on_dimension=year_text(set(ys)&set(dim)),selected=yes(selected),route_overlap_years=year_text(overlap),annual_note=note,**codes(reasons or ['eligible']))

def build(stocks,vs,series,units,cross,km,panel,ext):
    er=[]; pr=[]; mr=[]; method=Counter(); distinct=defaultdict(Counter); unregistered=defaultdict(set)
    for s in sorted(stocks):
        ss=series[s]; families=defaultdict(set)
        for a,t in ss:
            f=series_family(t); families[f].add(a)
            if f in ('gillnetCPUE','longlineCPUE','towCPUE'): unregistered[f].add(s)
        for route in ROUTES:
            aa={}
            if s in panel:
                for lag,window in SETTINGS:
                    good,bad=assessment(s,ss,vs,route,lag,window); aa[lag,window]=set(good)
                    pr.extend(dict(route_set=route,lag=lag,window=window,**r) for r in [*good.values(),*bad.values()])
                    pairs=len({(r['official_assessid'],r['operational_assessid']) for r in good.values()}); distinct[f'{route}/{lag}/{window}'][str(pairs)]+=1
                    flags={c for r in good.values() for c in r['reason_codes'].split(';') if c!='eligible'}
                    reasons={c for r in bad.values() for c in r['reason_codes'].split(';')}
                    er.append(eligibility(s,'assessment_revision',route,lag,window,good,pairs,reasons,flags))
                    for k in (5,10,20):
                        method[f'{route}/{lag}/{window}/{k}/all']+=len(good)>=k
                        method[f'{route}/{lag}/{window}/{k}/unchanged']+=sum(r['method_changed']=='no' for r in good.values())>=k
            dim=aa.get((5,3),set())
            rdim={}
            if families['TAC']&families['Cpair']:
                rdim,bad=overshoot(s,ss,vs,route,units)
                pr.extend(dict(route_set=route,lag='',window='',**r) for r in [*rdim.values(),*bad.values()])
                er.append(eligibility(s,'overshoot',route,'','',rdim,reasons={c for r in bad.values() for c in r['reason_codes'].split(';')}))
            elif not families['TAC'] and (s in km or s not in cross or 'outside' in cross[s]['status']):
                er.append(eligibility(s,'overshoot',route,'','',set(),reasons=['no_enacted_limit'],in_frame=False))
            for m in ('survey','cpue'):
                candidates=[(a,t,ys) for (a,t),ys in ss.items() if series_family(t) in FAMILIES[m]]
                if not candidates: continue
                valid=[c for c in candidates if allowed(vs[c[0]],route)]
                best=None
                if valid:
                    ranker=lambda c:(-len(c[2]&dim),FAMILIES[m].index(series_family(c[1])),-vs[c[0]]['publication_year'],str(c[1]))
                    ordered=sorted(valid,key=ranker)
                    if len(ordered)==1 or ranker(ordered[0])!=ranker(ordered[1]): best=ordered[0]
                for a,t,ys in candidates:
                    reason=[] if allowed(vs[a],route) else ['vintage_unknown']
                    if best is None and valid and not reason: reason=['ambiguous_series']
                    mr.append(messenger(s,m,route,'ram',a,t,ys,dim,best is not None and (a,t)==best[:2],reason))
                for lag,window in SETTINGS:
                    er.append(eligibility(s,m,route,lag,window,(best[2]&aa.get((lag,window),set())) if best else set(),reasons=[] if best else ['ambiguous_series' if valid else 'vintage_unknown']))
            if families['Cadvised'] or s in km:
                ram=defaultdict(list); ex=defaultdict(list); selected=defaultdict(set); overlap=set(); reason=set()
                for (a,t),ys in ss.items():
                    if series_family(t)=='Cadvised' and allowed(vs[a],route):
                        for y in ys: ram[y].append((a,t))
                for r in ext[s]: ex[r['year']].append(r)
                for y in sorted(set(ram)|set(ex)|set(rdim)):
                    external_valid=[r for r in ex[y] if not r['reasons']]
                    if ram[y]:
                        preferred=[c for c in ram[y] if c[0]==rdim.get(y,{}).get('tac_assessid')]
                        pool=preferred or ram[y]; a=max((c[0] for c in pool),key=lambda a:rank(vs[a])); ts={t for aa_,t in pool if aa_==a}
                        if len(ts)!=1: reason.add('ambiguous_series'); continue
                        selected['ram',a,next(iter(ts)),'point','Cadvised',''].add(y)
                        if external_valid: overlap.add(y)
                    elif len(external_valid)==1:
                        r=external_valid[0]; selected[r['source'],r['key'],r['label'],r['form'],r['basis'],r['note']].add(y)
                    elif len(external_valid)>1: reason.add('duplicate_route')
                    else:
                        reason.update(c for r in ex[y] for c in r['reasons'])
                        if s in km and km[s]['source']=='ices' and 1990<=y<=2014: reason.add('ices_window')
                for (a,t),ys in ss.items():
                    if series_family(t)!='Cadvised': continue
                    chosen=selected.get(('ram',a,t,'point','Cadvised',''),set())
                    mr.append(messenger(s,'advice',route,'ram',a,t,ys,rdim, bool(chosen),[] if allowed(vs[a],route) else ['vintage_unknown'],form='point',basis='Cadvised',overlap=chosen&overlap))
                for r in ext[s]:
                    k=(r['source'],r['key'],r['label'],r['form'],r['basis'],r['note']); y=r['year']
                    mr.append(messenger(s,'advice',route,r['source'],r['key'],r['label'],{y},rdim,y in selected.get(k,set()) and not r['reasons'],r['reasons']+['annual_applicability_assumed'],r['form'],r['basis'],{y}&overlap,r['note']))
                years=set().union(*selected.values()) if selected else set()
                flags=(['route_overlap'] if overlap else [])+(['annual_applicability_assumed'] if any(k[0]!='ram' for k in selected) else [])
                er.append(eligibility(s,'advice',route,'','',years&set(rdim),reasons=reason,flags=flags))
            if s in km:
                for m in ('industry_advisory','council'):
                    er.append(eligibility(s,m,route,'','',set(),reasons=['pending_digitisation']))
                    mr.append(messenger(s,m,route,'pending','','',set(),set(),False,['pending_digitisation']))
    return er,pr,mr,method,distinct,{f:len(v) for f,v in unregistered.items()}

def main():
    start=now(); OUT.mkdir(parents=True,exist_ok=True); info={}; hashes={}
    try:
        for name,expected in HASHES.items():
            path=ROOT/name
            if not path.is_file() or sha(path)!=expected: stop('',name,0)
            hashes[name]=expected
        cross,km,panel=keys_and_panel()
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d); stocks,vs,series,units=archive_ram(tmp,hashes,info)
            if not (panel|set(km))<=set(stocks): stop('','stockid',0)
            ext,labels=external(tmp,km,hashes,info)
            er,pr,mr,method,distinct,unregistered=build(stocks,vs,series,units,cross,km,panel,ext)
            counts=defaultdict(Counter); common=defaultdict(set); reasons=Counter(); kinds=Counter()
            for r in er:
                setting='/'.join(str(r[k]) for k in ('reading','route_set','lag','window'))
                for k in (5,10,20): counts[setting][str(k)]+=r[f'eligible_at_{k}']=='yes'
                if r['route_set']=='all' and r['lag'] in ('',5) and r['window'] in ('',3) and r['eligible_at_10']=='yes': common[r['reading']].add(r['stockid'])
            for r in [*er,*pr,*mr]:
                for c in r['reason_codes'].split(';'):
                    if c: reasons[c]+=1; kinds[KINDS[c] or 'none']+=1
            def intersection(names): return sorted(set.intersection(*(common[n] for n in names)))
            summary=dict(counts=counts,common_eligible={'all':intersection(['assessment_revision','overshoot','survey','cpue','advice']),'A':intersection(['assessment_revision','survey','cpue']),'R':intersection(['overshoot','advice'])},reason_counts=reasons,kind_counts=kinds,publication_routes=Counter(v['publication_route'] for v in vs.values()),ices_labels=labels,unregistered_cpue=unregistered,distinct_pairs=distinct,method_counts=method,input_hashes=hashes,code_hash=sha(Path(__file__)))
            stage=tmp/'outputs'; stage.mkdir()
            for name,fields,records in [('vintages',V_FIELDS,vs.values()),('eligibility',E_FIELDS,er),('pair_manifest',P_FIELDS,pr),('messenger_series',M_FIELDS,mr)]: write_csv(stage/(name+'.csv'),fields,records)
            dump(stage/'summary.json',summary); dump(stage/'problems.json',sorted(PROBLEMS,key=lambda r:(str(r['stock']),r['field'],r['row'])))
            info.update(start=start,end=now(),python=platform.python_version(),packages={'openpyxl':openpyxl.__version__},output_hashes={p.name:sha(p) for p in sorted(stage.iterdir())})
            dump(stage/'run_info.json',info)
            for p in sorted(stage.iterdir(),key=lambda p:(p.name=='run_info.json',p.name)): shutil.copyfile(p,OUT/p.name)
        return 0
    except Stop: pass
    except Exception: problem('','unexpected_failure',0)
    dump(OUT/'problems.json',PROBLEMS); return 1

if __name__=='__main__':
    raise SystemExit(main())
