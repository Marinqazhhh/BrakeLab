"""Run local esmini demo on the original cut-in, an XML variant or C051.
Use a trusted, unpacked demo root. Never modifies the upstream XML.
"""
import argparse, csv, hashlib, json, subprocess, tempfile
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def inspect(path):
    tree=ET.parse(path)
    params={e.get('name'):e.get('value') for e in tree.findall('./ParameterDeclarations/ParameterDeclaration')}
    entities=[e.get('name') for e in tree.findall('./Entities/ScenarioObject')]
    road=tree.find('./RoadNetwork/LogicFile')
    return {'path':path.name,'sha256':sha(path),'entities':entities,'parameters':params,
            'road':road.get('filepath') if road is not None else None}

def variant(src,out):
    tree=ET.parse(src)
    name='HeadwayTime_Brake'
    field=tree.find("./ParameterDeclarations/ParameterDeclaration[@name='HeadwayTime_Brake']")
    if field is None or float(field.get('value'))!=0.7 or not any(
        c.get('value')=='$'+name and c.get('rule')=='greaterThan' for c in tree.findall('.//TimeHeadwayCondition')):
        raise ValueError('Different cut-in version. Inspect parameters and conditions before adapting.')
    field.set('value','1.0')
    tree.write(out,encoding='utf-8',xml_declaration=True)

def execute(exe,scene,out,name,visible):
    dest=out/(name+'.csv')
    cmd=[str(exe),'--osc',str(scene),'--fixed_timestep','0.05','--csv_logger',str(dest)]
    cmd+=['--window','60','60','1000','560'] if visible else ['--headless']
    meta=inspect(scene)
    meta.update(command=cmd,binary_sha256=sha(exe))
    with (out/(name+'.log')).open('wb') as stream:
        cp=subprocess.run(cmd,cwd=exe.parent.parent,stdout=stream,stderr=subprocess.STDOUT,timeout=180)
    meta.update(exit_code=cp.returncode)
    if dest.exists():
        with dest.open('r',encoding='utf-8-sig',errors='replace') as f:
            meta['nonempty_csv_lines']=sum(1 for row in csv.reader(f) if any(w.strip() for w in row))
        meta['csv_sha256']=sha(dest)
    (out/(name+'.json')).write_text(json.dumps(meta,indent=2),encoding='utf-8')
    if cp.returncode or meta.get('nonempty_csv_lines',0)<5:
        raise RuntimeError('Check log, road file, paths and executable: '+str(out))
    print(name,meta['nonempty_csv_lines'],'nonempty CSV lines. Verify entity names and motion manually.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('demo',type=Path,help='Directory containing bin and resources')
    parser.add_argument('mode',choices=['inspect','base','variant','bridge'])
    parser.add_argument('--visible',action='store_true')
    args=parser.parse_args()
    demo=args.demo.resolve()
    exe=demo/'bin'/'esmini.exe'
    src=demo/'resources'/'xosc'/'cut-in.xosc'
    if args.mode=='inspect':
        print(json.dumps(inspect(src),indent=2)); return
    if not exe.is_file(): raise FileNotFoundError(exe)
    out=ROOT/'reproduction'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True,exist_ok=False)
    print(out)
    def run(scene,name): execute(exe,scene,out,name,args.visible)
    if args.mode=='base': run(src,'cutin_original')
    elif args.mode=='variant':
        # Keep relative road/catalog references valid, remove only our temporary copy.
        with tempfile.NamedTemporaryFile(dir=src.parent,suffix='.xosc',delete=False) as f:
            tmp=Path(f.name)
        try:
            variant(src,tmp)
            (out/'cutin_variant.xosc').write_bytes(tmp.read_bytes())
            run(tmp,'cutin_variant')
        finally: tmp.unlink(missing_ok=True)
    else:
        for policy in ('late','early'):
            name='C051_'+policy
            run(ROOT/'openx'/(name+'.xosc'),name)
if __name__=='__main__': main()
