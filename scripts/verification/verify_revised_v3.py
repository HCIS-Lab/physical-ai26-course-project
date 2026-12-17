"""CPU audit of pinned revised V3 success/failed datasets. Run from repo root."""
import sys,json,csv,shutil,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from dataset_integrity import audit_dataset
from verify_dataset import read_factors,summarize,inspect_config,EVAL_CONFIG,write_json,sha256,OBJECTS
from verify_v2 import extra_statistics
from verify_v3 import separation_statistics,trajectory_evidence,csv_write
OUT=Path('reports/data_verification/v3_revised');OUT.mkdir(parents=True,exist_ok=True)
config=inspect_config(EVAL_CONFIG);metrics={};plots={};comparison=[]
old=json.loads(Path('reports/data_verification/v3/metrics.json').read_text())
for label,key in [('V1','v1_full'),('V2','v2_full'),('Original V3','v3_full')]:
 c=old['cohorts'][key];d=old['separation'][key]
 comparison.append(dict(dataset=label,episodes=c['official']['episodes'],wide=sum(c['extra']['wide'][o]['covered'] for o in OBJECTS),empty=sum(c['extra']['wide'][o]['empty'] for o in OBJECTS),insufficient=sum(c['extra']['wide'][o]['insufficient_nonempty'] for o in OBJECTS),orderings=len(c['extra']['joint_xy_orderings']),close_8cm=d['minimum_xy']['below_8cm'],minimum_cm=d['minimum_xy']['min_m']*100,lighting=c['official']['lighting']['covered_cells_at_3']))
for label,name in [('Revised V3','toyblocks-v3-revised'),('Failed attempts','toyblocks-v3-revised-failed')]:
 root=Path('datasets/pai26-group6')/name;cache=Path('.cache/verification')/name;manifest=json.loads((cache/'download_manifest.json').read_text())
 for f in manifest['files']:assert sha256(root/f['path'])==f['sha256']
 integrity=audit_dataset(root);assert integrity['passed'],integrity['errors']
 _,_,rows,_=read_factors(root);off=summarize(rows,config);extra=extra_statistics(rows,config);sep,minima=separation_statistics(rows)
 write_json(OUT/(name+'_integrity.json'),integrity);write_json(OUT/(name+'_manifest.json'),manifest)
 metrics[label]={'official':off,'extra':extra,'separation':sep,'command_evidence':trajectory_evidence(root,cache,name),'policy_split':None}
 plots[label]={'rows':rows,'minima':minima.tolist()};write_json(cache/'initial_factors.json',rows)
 comparison.append(dict(dataset=label,episodes=len(rows),wide=sum(extra['wide'][o]['covered'] for o in OBJECTS),empty=sum(extra['wide'][o]['empty'] for o in OBJECTS),insufficient=sum(extra['wide'][o]['insufficient_nonempty'] for o in OBJECTS),orderings=len(extra['joint_xy_orderings']),close_8cm=sep['minimum_xy']['below_8cm'],minimum_cm=sep['minimum_xy']['min_m']*100,lighting=off['lighting']['covered_cells_at_3']))
 specs=[str(Path('specs/data_verification')/(s+'.ttl')) for s in ['object_pose','image_augmentation','object_property']]+['reports/data_verification/v3/specs/object_pose_wide.ttl']
 store=cache/'stores'/name
 subprocess.run([sys.executable,'scripts/store.py','ingest','--dataset',str(root),'--stores',str(cache/'stores'),'--name',name],check=True,stdout=(cache/'ingest.txt').open('w'))
 p=subprocess.run([sys.executable,'scripts/store.py','verify','--store',str(store),'--spec',*specs,'--no-figures','--json',str(cache/'rdf.json')],stdout=(cache/'verify.txt').open('w'));assert p.returncode in [0,1]
 rdf=json.loads((cache/'rdf.json').read_text());assert all(not c['errors'] for c in rdf['checks'])
 write_json(OUT/(name+'_rdf.json'),{'checks':[{'spec':c['spec'],'passed':c['passed'],'violations':len(c['violations']),'warnings':len(c['warnings']),'errors':c['errors']} for c in rdf['checks']]})
 q=subprocess.run([sys.executable,'scripts/store.py','query','--store',str(store),'--query-file','queries/uncovered_cells.rq','--format','csv'],capture_output=True,text=True,check=True)
 (cache/'query.csv').write_text(q.stdout);metrics[label]['sparql_deficient_rows']=len(list(csv.DictReader(q.stdout.splitlines())))
write_json(OUT/'metrics.json',metrics);csv_write(OUT/'comparison.csv',comparison);write_json(Path('.cache/verification/v3_revised/plot_data.json'),plots)
print(json.dumps(comparison,indent=2))
