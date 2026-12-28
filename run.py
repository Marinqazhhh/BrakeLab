"""One command regenerates the data, comparison table and offline viewer."""
import argparse, csv, json, itertools, statistics
from pathlib import Path
from dataclasses import asdict
from sensitivity import write_study
from model import Case, simulate

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
def write(name, rows):
    with (OUT/name).open('w', encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})

def run(config):
    OUT.mkdir(exist_ok=True)
    spec=json.loads(Path(config).read_text(encoding="utf-8-sig"))
    a,b=spec["thresholds"]
    assert 0<a<b
    pairs, runs, frames = [], [], []
    grid=itertools.product(spec["kinds"], spec["speeds"], spec["gaps"], spec["lags"])
    for idx, (kind, speed, gap, lag) in enumerate(grid,1):
        case=Case(kind,speed,gap,lag,spec["brake"])
        cid=f'C{idx:03d}'
        scores=[]
        for policy,threshold in [('coast',None),('late',a),('early',b)]:
            s,history=simulate(case,threshold,spec['sample'],spec['horizon'],trace=True)
            record={'id':cid,**asdict(case),'policy':policy,'threshold':threshold,**s}
            runs.append(record)
            scores.append(s)
            # Keep velocity breakpoints for exact piecewise replay, not all samples.
            events=[history[0]]
            for left,mid,right in zip(history,history[1:],history[2:]):
                if any(abs((mid[j]-left[j])*(right[0]-mid[0]) -
                           (right[j]-mid[j])*(mid[0]-left[0]))>1e-8 for j in (3,4)):
                    events.append(mid)
            frames.append([record,events+[history[-1]]])
        ref,late,early=scores
        pairs.append(dict(id=cid, **asdict(case), coast_hit=ref['contact'],
            late_hit=late['contact'],early_hit=early['contact'],
            avoided=late['contact'] and not early['contact'],
            late_extra=not ref['contact'] and late['brake_on'] is not None,
            early_extra=not ref['contact'] and early['brake_on'] is not None))
    write("runs.csv",runs)
    write("paired.csv",pairs)
    summary=[]
    for policy in ('coast','late','early'):
        subset=[r for r in runs if r['policy']==policy]
        summary.append(dict(policy=policy,n=len(subset),contacts=sum(r['contact'] for r in subset),
            brakes=sum(r['brake_on'] is not None for r in subset),
            interventions_without_coast_contact=sum(p.get(policy+'_extra',False) for p in pairs),
            mean_closing_zero_if_clear=statistics.mean(r['closing_hit'] or 0. for r in subset)))
    write('summary.csv',summary)
    write_study(OUT)
    assert len(set((p['kind'],p['speed'],p['gap'],p['lag']) for p in pairs))==len(pairs)
    payload=json.dumps(dict(spec=spec,summary=summary,frames=frames,pairs=pairs),separators=(',',':'),allow_nan=False)
    template=(ROOT/'viewer.html.in').read_text(encoding='utf-8')
    (OUT/'BrakeLab.html').write_text(template.replace('/*DATA*/',payload.replace('<',r'\u003c')),encoding='utf-8')
    (OUT/'settings.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
    print(*summary,sep='\n')
    print('late contact -> early clear:',sum(p['avoided'] for p in pairs))
    print('late clear -> early contact:',sum(p['early_hit'] and not p['late_hit'] for p in pairs))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,default=ROOT/'grid.json')
    parser.add_argument('--case',help='Replay one CSV case ID, e.g. C001')
    args=parser.parse_args()
    if args.case:
        spec=json.loads((OUT/'settings.json').read_text(encoding='utf-8'))
        with (OUT/'paired.csv').open(encoding='utf-8') as f:
            row=next((r for r in csv.DictReader(f) if r['id']==args.case),None)
        if not row: parser.error('Unknown ID')
        c=Case(row['kind'],*[float(row[k]) for k in ('speed','gap','lag','brake')])
        data=[]
        for name,threshold in zip(('coast','late','early'),[None]+spec['thresholds']):
            result,hist=simulate(c,threshold,spec['sample'],spec['horizon'],True)
            print(name,result)
            for vals in hist:
                data.append(dict(policy=name,**dict(zip(('t','ego_front','lead_rear','ego_v','lead_v','gap'),vals))))
        write(args.case+'.csv',data)
    else:
        run(args.config)
