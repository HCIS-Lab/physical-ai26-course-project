#!/usr/bin/env python3
"""Pinned CPU V3 audit, preserving historical reports and pre-existing work.

Separate compute/RDF/figure phases avoid repeating valid data processing.
Raw data, RDF facts and episode-level command events remain ignored.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import importlib.metadata
from itertools import combinations, permutations
import json
from pathlib import Path
import re
import shutil
import sys

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from dataset_integrity import audit_dataset
from verify_dataset import (OBJECTS, COLORS, EVAL_CONFIG, inspect_config, read_factors,
                            sha256, summarize, run_command, write_json, resolve_training_ids)
from verify_v2 import extra_statistics, read_v1_rows, reported_stages

REPO = 'pai26-group6/toyblocks-v3'
REVISION = '2fd8b03eb91e1d61d5d645e3193367a3ad1f7ef9'
WIDE = {'x':[3.20,3.55], 'y':[.68,1.]}
GRID = (7,8)
MINIMUM = 3
PHASES = ('compute','rdf','figures','validate')


def csv_write(path, rows):
    if not rows: return
    with Path(path).open('w', newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def record_environment(out, phase):
    path=out/'environments.json';data=json.loads(path.read_text()) if path.exists() else {}
    versions={}
    for name in ['numpy','pyarrow','rdflib','pyshacl','matplotlib','pytest']:
        try: versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: pass
    data[phase]={'python':sys.version.split()[0],'packages':versions,'device':'CPU','environment_modified':False}
    write_json(path,data)


def validate_inputs(args):
    manifest_path=args.cache/'download_manifest.json'
    if not manifest_path.exists():
        manifest_path=args.output/'download_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    if manifest['repo']!=REPO or manifest['revision']!=REVISION: raise ValueError('V3 snapshot changed')
    for item in manifest['files']:
        path=args.dataset/item['path']
        if path.stat().st_size!=item['bytes'] or sha256(path)!=item['sha256']: raise ValueError('Pinned input changed: '+item['path'])
        if item.get('hub_lfs_sha256') and item['sha256']!=item['hub_lfs_sha256']: raise ValueError('LFS hash mismatch')
    actual={str(p.relative_to(args.dataset)) for p in (args.dataset/'data').rglob('*.parquet')}
    expected={f['path'] for f in manifest['files'] if f['path'].startswith('data/')}
    if actual!=expected: raise ValueError('Stale/unmanifested data shard')
    return manifest


def initial_only(root):
    """Read existing Parquet factors at frame zero, without rerunning old audits."""
    info=json.loads((root/'meta/info.json').read_text())
    factors=[k for k in info['features'] if k.startswith(('object_position.','lighting.','object_color.'))]
    rows=[]
    for path in sorted((root/'data').rglob('*.parquet')):
        rows.extend(pq.read_table(path,columns=['episode_index','frame_index','task_index',*factors],filters=[('frame_index','=',0)]).to_pylist())
    tasks=pq.read_table(root/'meta/tasks.parquet').to_pydict();mapping=dict(zip(tasks['task_index'],tasks.get('task',tasks.get('__index_level_0__'))))
    for row in rows: row['instruction']=mapping[row['task_index']]
    rows.sort(key=lambda r:r['episode_index'])
    if len(rows)!=info['total_episodes'] or len({r['episode_index'] for r in rows})!=len(rows): raise ValueError('Initial-factor count mismatch')
    return rows


def separation_statistics(rows):
    layouts=np.array([[r['object_position.'+o] for o in OBJECTS] for r in rows],dtype=float)
    xy=np.column_stack([np.linalg.norm(layouts[:,a,:2]-layouts[:,b,:2],axis=1) for a,b in combinations(range(3),2)])
    xyz=np.column_stack([np.linalg.norm(layouts[:,a]-layouts[:,b],axis=1) for a,b in combinations(range(3),2)])
    minimum=xy.min(axis=1)
    def describe(values):
        percentiles=np.percentile(values,[0,5,25,50,75,95,100])
        return {**dict(zip(['min_m','p05_m','p25_m','median_m','p75_m','p95_m','max_m'],map(float,percentiles))),
            'below_5cm':int((values<.05).sum()),'below_7p5cm':int((values<.075).sum()),
            'below_8cm':int((values<.08).sum()),'below_8cm_beyond_1um':int((values<.08-1e-6).sum())}
    return {'episodes':len(rows),'minimum_xy':describe(minimum),'minimum_xyz':describe(xyz.min(axis=1)),
        'pairs':{'--'.join(pair):describe(xy[:,i]) for i,pair in enumerate(combinations(OBJECTS,2))},
        'pair_observations_below_8cm':int((xy<.08).sum()),
        'episodes_with_multiple_pairs_below_8cm':int(((xy<.08).sum(axis=1)>1).sum()),
        'coincident_xy_roots_within_1um':int((xy<=1e-6).sum()),
        'fraction_episodes_below_8cm':float((minimum<.08).mean()),
        'interpretation':'Frame-zero XY root distances; not mesh-centroid distances, clearances or collision measurements.'},minimum


def command_events(gripper):
    values=np.asarray(gripper,dtype=float)
    if values.ndim!=1 or not len(values) or not np.isfinite(values).all(): raise ValueError('Invalid gripper command vector')
    return {'closing':(np.flatnonzero((values[1:]<0)&(values[:-1]>=0))+1).tolist(),
            'opening':(np.flatnonzero((values[1:]>=0)&(values[:-1]<0))+1).tolist(),
            'initial_closed':bool(values[0]<0)}


def trajectory_evidence(root, cache, label):
    event_path=cache/(label+'_command_events.json')
    if event_path.exists(): events=json.loads(event_path.read_text())
    else:
        table=pa.concat_tables([pq.read_table(p,columns=['episode_index','frame_index','action']) for p in sorted((root/'data').rglob('*.parquet'))])
        ep=table['episode_index'].to_numpy();frame=table['frame_index'].to_numpy();g=table['action'].combine_chunks().values.to_numpy().reshape(-1,8)[:,7]
        events=[]
        for episode in np.unique(ep):
            selected=np.flatnonzero(ep==episode);selected=selected[np.argsort(frame[selected])]
            events.append({'episode':int(episode),**command_events(g[selected])})
        write_json(event_path,events)
    return {'episodes':len(events),'closing_command_counts':dict(Counter(len(e['closing']) for e in events)),
        'opening_command_counts':dict(Counter(len(e['opening']) for e in events)),
        'closing_frame_patterns':[{'frames':list(k),'episodes':v} for k,v in Counter(tuple(e['closing']) for e in events).items()],
        'opening_frame_patterns':[{'frames':list(k),'episodes':v} for k,v in Counter(tuple(e['opening']) for e in events).items()],
        'episodes_with_more_than_three_closing_commands':sum(len(e['closing'])>3 for e in events),
        'total_closing_commands':sum(len(e['closing']) for e in events),
        'confirmed_perturbations':None,'confirmed_failed_grasps':None,'confirmed_recoveries':None,
        'interpretation':'Stored binary command transitions only. They do not identify physical grasps, injected noise or recovery events; no extra closure does not imply no motion correction.'}


def coverage_changes(v2,v3):
    result={}
    for obj in OBJECTS:
        before=np.asarray(v2['extra']['wide'][obj]['counts_x_y']);after=np.asarray(v3['extra']['wide'][obj]['counts_x_y'])
        result[obj]={'new_empty_cells':np.argwhere((before>0)&(after==0)).tolist(),
            'previously_passing_now_deficient':np.argwhere((before>=MINIMUM)&(after<MINIMUM)).tolist(),
            'previously_deficient_now_passing':np.argwhere((before<MINIMUM)&(after>=MINIMUM)).tolist(),
            'comparison_scope':'Different full datasets, not paired samples; same declared grid and threshold.'}
    return result


def strict_joint_order_count(extra):
    return sum('tie_within_1um' not in key for key in extra['joint_xy_orderings'])


def compute(args, source):
    out=args.output;config=inspect_config(EVAL_CONFIG)
    receipt_path=args.cache/'computation_receipt.json'
    reuse=False
    if receipt_path.exists():
        receipt=json.loads(receipt_path.read_text())
        reuse=(receipt['input_manifest_sha256']==sha256(args.cache/'download_manifest.json') and
               receipt['integrity_helper_sha256']==sha256('scripts/verification/dataset_integrity.py') and
               receipt['initial_factor_helper_sha256']==sha256('scripts/verification/verify_dataset.py') and
               all(sha256(args.cache/name)==digest for name,digest in receipt['files'].items()))
    if reuse:
        audit=json.loads((args.cache/'probe_integrity.json').read_text());rows=json.loads((args.cache/'initial_factors.json').read_text())
    else:
        audit=audit_dataset(args.dataset)
        if not audit['passed']: write_json(out/'integrity.json',audit);raise ValueError('V3 integrity failed')
        _,_,rows,_=read_factors(args.dataset)
        write_json(args.cache/'initial_factors.json',rows)
    write_json(out/'integrity.json',audit)
    if not audit['passed'] or len(rows)!=audit['episodes']:raise ValueError('Incomplete V3 audit')
    baseline=json.loads(Path('reports/data_verification/v2/metrics.json').read_text())
    baseline_inputs=json.loads(Path('reports/data_verification/v2/download_manifest.json').read_text())
    if baseline_inputs['revision']!='cd28ac1bab4948c3e8f6da11c0debd7835a9ff94':raise ValueError('V2 baseline revision changed')
    for item in baseline_inputs['files']:
        path=Path('datasets/pai26-group6/toyblocks-v2')/item['path']
        if sha256(path)!=item['sha256']:raise ValueError('V2 baseline input changed: '+item['path'])
    v1=read_v1_rows('reports/data_verification/v1/episode_factors.csv')
    v2_path=args.cache/'initial_v2.json'
    v2=json.loads(v2_path.read_text()) if v2_path.exists() else initial_only(Path('datasets/pai26-group6/toyblocks-v2'))
    if not v2_path.exists():write_json(v2_path,v2)
    if len(v2)!=420:raise ValueError('V2 full-dataset baseline missing')
    for obj in OBJECTS:
        check=extra_statistics(v2,config)['wide'][obj]['counts_x_y']
        if check!=baseline['v2']['extra']['wide'][obj]['counts_x_y']:raise ValueError('V2 initial factors disagree with baseline audit')
    cohorts={'v1_full':baseline['v1'],'v2_full':baseline['v2'],
        'v3_full':{'official':summarize(rows,config),'extra':extra_statistics(rows,config)}}
    pooled=v2+rows
    cohorts['v2_plus_v3_hypothetical_full']={'official':summarize(pooled,config),'extra':extra_statistics(pooled,config),
        'status':'Hypothetical aggregation only; no combined dataset, policy split or training job created.'}
    groups={'v1_full':v1,'v2_full':v2,'v3_full':rows,'v2_plus_v3_hypothetical_full':pooled}
    separation={};private={};frames={'v1_full':201275,'v2_full':1018500,'v3_full':audit['frames'],'v2_plus_v3_hypothetical_full':1018500+audit['frames']}
    comparison=[];objects=[];order_rows=[];distance_rows=[]
    for label,data in cohorts.items():
        sep,minima=separation_statistics(groups[label]);separation[label]=sep;private[label]={'rows':groups[label],'minimum_pair_distances_m':minima.tolist()}
        official=data['official'];extra=data['extra'];grids=[np.asarray(official['objects'][o]['eval_grid_counts_x_y']) for o in OBJECTS]
        forms=official['instructions'];name=sum(n for text,n in forms.items() if 'bridge' in text);color=sum(n for text,n in forms.items() if 'green object' in text)
        comparison.append({'cohort':label,'episodes':official['episodes'],'frames':frames[label],
            'public_covered':sum(int((g>=3).sum()) for g in grids),'public_empty':sum(int((g==0).sum()) for g in grids),
            'public_insufficient_nonempty':sum(int(((g>0)&(g<3)).sum()) for g in grids),
            'wide_covered':sum(extra['wide'][o]['covered'] for o in OBJECTS),'wide_empty':sum(extra['wide'][o]['empty'] for o in OBJECTS),
            'wide_insufficient_nonempty':sum(extra['wide'][o]['insufficient_nonempty'] for o in OBJECTS),
            'x_orderings':len(extra['orders']['x']),'y_orderings':len(extra['orders']['y']),'strict_combined_orderings':strict_joint_order_count(extra),
            'joint_unique_2cm':extra['joint_layouts']['rounded_0.02m_unique'],'lighting_covered_of_9':official['lighting']['covered_cells_at_3'],
            'name_form':name,'color_form':color,'episodes_min_pair_below_8cm':sep['minimum_xy']['below_8cm'],
            'minimum_pair_xy_m':sep['minimum_xy']['min_m'],'median_minimum_pair_xy_m':sep['minimum_xy']['median_m']})
        for obj in OBJECTS:
            d=official['objects'][obj];w=extra['wide'][obj];g=np.asarray(d['eval_grid_counts_x_y']);z=extra['initial_z'][obj]
            objects.append({'cohort':label,'object':obj,'x_min':d['min_xy'][0],'x_max':d['max_xy'][0],'y_min':d['min_xy'][1],'y_max':d['max_xy'][1],
                'public_inside':d['inside_eval_range'],'public_covered':int((g>=3).sum()),'public_empty':int((g==0).sum()),'public_insufficient_nonempty':int(((g>0)&(g<3)).sum()),
                'wide_covered':w['covered'],'wide_empty':w['empty'],'wide_insufficient_nonempty':w['insufficient_nonempty'],'outside_wide':w['outside'],
                'occupancy_cv':w['occupancy_cv'],'normalized_entropy':w['normalized_occupancy_entropy'],'initial_z_min':z['min'],'initial_z_max':z['max']})
        for order,count in extra['joint_xy_orderings'].items():order_rows.append({'cohort':label,'combined_order':order,'episodes':count})
        for pair,values in {'episode_minimum_xy':sep['minimum_xy'],**sep['pairs']}.items():distance_rows.append({'cohort':label,'pair_or_statistic':pair,**values})
    signatures=lambda group:{tuple(round(v,6) for obj in OBJECTS for v in r['object_position.'+obj][:2]) for r in group}
    cross=len(signatures(v2)&signatures(rows))
    info=json.loads((args.dataset/'meta/info.json').read_text());info2=json.loads(Path('datasets/pai26-group6/toyblocks-v2/meta/info.json').read_text())
    schema_match={k:info['features'][k].get('dtype')==v.get('dtype') and info['features'][k].get('shape')==v.get('shape') for k,v in info2['features'].items() if k in info['features']}
    evidence={'v3':trajectory_evidence(args.dataset,args.cache,'v3'),'v2_reference':trajectory_evidence(Path('datasets/pai26-group6/toyblocks-v2'),args.cache,'v2'),
        'recorded_fields':list(info['features']),'object_orientation_recorded':bool(audit['orientation_fields']),
        'executed_vs_expert_action_fields_recorded':False,'perturbation_event_fields_recorded':False,
        'box_pose_recorded':False,'recovery_count_verified':False,
        'limitations':'Only one action field, joint state and object XYZ are available. Expert/noisy command identity, injected vectors, failed-grasp labels and corrective-event boundaries cannot be established. Ordinary variation is not confirmed recovery.'}
    stages=reported_stages((args.dataset/'README.md').read_text(),rows)
    csv_write(out/'stage_summary.csv',stages)
    provenance_path=args.cache/'source_provenance.json'
    if not provenance_path.exists():provenance_path=out/'provenance.json'
    provenance=json.loads(provenance_path.read_text())
    provenance.update({'dataset_card_sha256':sha256(args.dataset/'README.md'),'declared_not_execution_verified':{
        'footprint_clearance_m':.01,'yaw_offset_degrees':[-45,45],'noise':'DART, covariance from ACT V2 held-out stage s23','ar1_rho':.975,
        'joint_noise_std_rad':[.0045,.0084,.0049,.0108,.0057,.0139,.025],'gripper_noised':False,
        'stored_action':'Claimed clean expert action; executed action is not separately recorded','attempts':575,'successful_saved_episodes':388,
        'reported_known_issue':'Merged episode 39: box reportedly pushed about 5cm; box trajectory and videos were not available to this audit.'},
        'dataset_role':{'standalone_upload_episodes':len(rows),'metadata_schema_compatible_with_v2':all(schema_match.values()) and set(info['features'])==set(info2['features']) and info['fps']==info2['fps'],
            'training_combination_intent':'Card says V2/V3 can be trained together; no published V3 or mixed-model config determines an actual recipe.',
            'cross_v2_v3_shared_joint_xy_signatures_rounded_1um':cross,
            'actual_policy_training_ids':resolve_training_ids(REPO),'actual_policy_validation_ids':None,
            'storage_splits':info.get('splits'),'card_holdout_example':'369-387 (s23), example only; not an actual split'}})
    write_json(out/'metrics.json',{'cohorts':cohorts,'separation':separation,'coverage_change_v2_to_v3':coverage_changes(cohorts['v2_full'],cohorts['v3_full'])})
    write_json(out/'recovery_evidence.json',evidence);write_json(out/'provenance.json',provenance)
    write_json(args.cache/'plot_data.json',private)
    csv_write(out/'comparison.csv',comparison);csv_write(out/'object_comparison.csv',objects)
    csv_write(out/'relative_orderings.csv',order_rows);csv_write(out/'separation_summary.csv',distance_rows)
    cells=[]
    for region,bins in [('wide',GRID),('public',(3,3))]:
        for obj in OBJECTS:
            rg=WIDE if region=='wide' else config['absolute_xy_ranges'][obj];edges=[np.linspace(*rg[a],n+1) for a,n in zip(('x','y'),bins)]
            count=lambda key:np.asarray(cohorts[key]['extra']['wide'][obj]['counts_x_y'] if region=='wide' else cohorts[key]['official']['objects'][obj]['eval_grid_counts_x_y'])
            a,b,c=(count(key) for key in ['v2_full','v3_full','v2_plus_v3_hypothetical_full'])
            for i in range(bins[0]):
                for j in range(bins[1]):cells.append({'region':region,'object':obj,'i':i,'j':j,'x_min':edges[0][i],'x_max':edges[0][i+1],'y_min':edges[1][j],'y_max':edges[1][j+1],
                    'v2_full_count':int(a[i,j]),'v3_full_count':int(b[i,j]),'hypothetical_pool_count':int(c[i,j]),'minimum':3,'v3_deficit':int(max(0,3-b[i,j]))})
    csv_write(out/'cell_coverage.csv',cells)
    write_json(out/'download_manifest.json',source)
    (out/'specs').mkdir(exist_ok=True);shutil.copyfile('reports/data_verification/v2/specs/object_pose_wide.ttl',out/'specs/object_pose_wide.ttl')
    write_json(out/'manifest.json',{'repo':REPO,'revision':REVISION,'input_bytes':sum(f['bytes'] for f in source['files']),
        'input_files':source['files'],'audit_reused_with_matching_receipt':reuse,'actual_policy_split':None,
        'comparison_scope':'Full V1 83, V2 420 and V3 388; hypothetical V2+V3 808 is not an actual training split.',
        'source_sha256':{str(p):sha256(p) for p in [Path('scripts/verification/verify_v3.py'),Path('scripts/verification/verify_v2.py'),Path('scripts/verification/verify_dataset.py'),Path('scripts/verification/dataset_integrity.py'),Path('scripts/verification/requirements.lock')]},
        'official_specs_sha256':{str(p):sha256(p) for p in Path('specs/data_verification').glob('*.ttl')},
        'baseline_metrics_sha256':sha256('reports/data_verification/v2/metrics.json'),
        'baseline_input_manifest_sha256':sha256('reports/data_verification/v2/download_manifest.json'),
        'course_source_ref':provenance['group_reference'],'privacy':'Aggregate results only. Raw datasets, initial factors, command-event rows, full RDF and verbose logs stay ignored; no videos, weights, credentials or private-test data.'})
    record_environment(out,'compute')
    print(json.dumps({'episodes':audit['episodes'],'frames':audit['frames'],'wide_covered':comparison[2]['wide_covered'],'below_8cm_episodes':separation['v3_full']['minimum_xy']['below_8cm'],'combined_hypothetical_wide_covered':comparison[3]['wide_covered']},indent=2))


def rdf(args):
    out=args.output;store=args.cache/'stores/toyblocks-v3-full'
    if not (store/'dataset.ttl').exists():
        run_command([sys.executable,'scripts/store.py','ingest','--dataset',args.dataset,'--stores',args.cache/'stores','--name','toyblocks-v3-full','--task','HCIS-ToyBlocksCollection-SingleArm-v0'],args.cache/'ingest.txt')
    specs=[Path('specs/data_verification')/(name+'.ttl') for name in ['object_pose','image_augmentation','object_property']]+[out/'specs/object_pose_wide.ttl']
    raw=args.cache/'verification.json'
    code=run_command([sys.executable,'scripts/store.py','verify','--store',store,'--spec',*specs,'--format','text','--no-figures','--json',raw],args.cache/'verify.txt',allowed=(0,1))
    result=json.loads(raw.read_text())
    if any(c['errors'] for c in result['checks']):raise ValueError('RDF/SHACL verifier execution errors')
    compact={'passed':result['passed'],'exit_code':code,'checks':[{'spec':c['spec'],'num_episodes':c['num_episodes'],'passed':c['passed'],'errors':c['errors'],
        'violations':len(c['violations']),'warnings':len(c['warnings']),'axes':[{'axis':a['axis'],'coverage':a['coverage']} for a in c['axes']]} for c in result['checks']],
        'raw_result_sha256':sha256(raw),'interpretation':'Coverage failures do not imply corrupt data or mesh collisions.'}
    write_json(out/'rdf_verification.json',compact)
    queries={}
    for name in ['episodes','uncovered_cells']:
        dest=args.cache/(name+'_query.csv')
        run_command([sys.executable,'scripts/store.py','query','--store',store,'--query-file','queries/'+name+'.rq','--format','csv'],dest)
        rows=list(csv.DictReader(dest.open()))
        queries[name]={'rows':len(rows),'source_query_sha256':sha256('queries/'+name+'.rq'),'result_sha256':sha256(dest)}
        if name=='uncovered_cells':queries[name]['deficient_cells_by_spec']=dict(Counter(r['spec'] for r in rows))
        else:queries[name]['distinct_episodes']=len({r['episode'] for r in rows})
    write_json(out/'sparql_summary.json',queries);record_environment(out,'rdf')
    print(json.dumps({'rdf_exit_code':code,'checks':[{k:c[k] for k in ['spec','violations','warnings']} for c in compact['checks']],'sparql':queries},indent=2))


def figures(args):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from matplotlib.backends.backend_pdf import PdfPages
    out=args.output/'figures';out.mkdir(exist_ok=True)
    data=json.loads((args.output/'metrics.json').read_text());private=json.loads((args.cache/'plot_data.json').read_text())
    names=['v1_full','v2_full','v3_full'];labels=['V1','V2','V3'];config=inspect_config(EVAL_CONFIG)
    with PdfPages(out/'poster_figures.pdf') as pdf:
        def save(fig,name):fig.savefig(out/(name+'.png'),dpi=170);pdf.savefig(fig);plt.close(fig)
        fig,axes=plt.subplots(1,3,figsize=(12,4.5),constrained_layout=True,sharex=True,sharey=True)
        for ax,key,label in zip(axes,names,labels):
            rows=private[key]['rows']
            for obj in OBJECTS:
                xy=np.array([r['object_position.'+obj][:2] for r in rows]);ax.scatter(*xy.T,s=9,c=COLORS[obj],alpha=.5,label=obj.replace('_block',''))
            n=data['cohorts'][key]['official']['episodes'];covered=sum(data['cohorts'][key]['extra']['wide'][o]['covered'] for o in OBJECTS)
            ax.add_patch(Rectangle((3.2,.68),.35,.32,fill=False,edgecolor='black',lw=1))
            ax.set(title=f'{label}: n={n}; {covered}/168 cells ≥3',xlim=(3.18,3.57),ylim=(.66,1.02),xlabel='Initial X (m)',ylabel='Initial Y (m)',aspect='equal');ax.grid(alpha=.12)
        axes[0].legend(fontsize=8);fig.suptitle('Recorded initial XY support: V1 → V2 → V3')
        fig.supxlabel('Full datasets; different sample sizes. XY support does not certify mesh clearance, recovery or policy performance.',fontsize=9)
        save(fig,'spatial_progression')
        fig,axes=plt.subplots(3,3,figsize=(11,10),constrained_layout=True)
        vmax=max(int(np.asarray(data['cohorts'][k]['extra']['wide'][o]['counts_x_y']).max()) for k in names for o in OBJECTS)
        x,y=np.linspace(3.2,3.55,8),np.linspace(.68,1.,9)
        for i,(key,label) in enumerate(zip(names,labels)):
            for j,obj in enumerate(OBJECTS):
                ax=axes[i,j];w=data['cohorts'][key]['extra']['wide'][obj];m=np.asarray(w['counts_x_y'])
                im=ax.pcolormesh(x,y,m.T,cmap='viridis',vmin=0,vmax=vmax,edgecolors='white',linewidth=.4)
                for a in range(7):
                    for b in range(8):
                        ax.text((x[a]+x[a+1])/2,(y[b]+y[b+1])/2,str(m[a,b]),ha='center',va='center',fontsize=6.5,color='white' if m[a,b]<vmax*.6 else 'black')
                        if m[a,b]<3:ax.add_patch(Rectangle((x[a],y[b]),x[a+1]-x[a],y[b+1]-y[b],fill=False,edgecolor='#e76f51',lw=1.3))
                ax.set(title=f"{label} {obj.replace('_block','')}: {w['covered']}/56 ≥3",xlabel='X (m)',ylabel='Y (m)',aspect='equal')
        fig.colorbar(im,ax=axes,label='Episode count; outlined cells contain fewer than 3')
        fig.suptitle('Same wide grid: 7×8 cells, 5×4 cm, minimum 3')
        fig.supxlabel('V1 n=83; V2 n=420; V3 n=388. Counts reflect both sampling design and sample size.',fontsize=9)
        save(fig,'wide_coverage_comparison')
        fig,axes=plt.subplots(1,2,figsize=(11,4.8),constrained_layout=True)
        for key,label,color in zip(names,labels,['#777777','#2874a6','#c0392b']):
            d=np.sort(private[key]['minimum_pair_distances_m']);axes[0].plot(d*100,np.arange(1,len(d)+1)/len(d),label=f"{label}: {(d<.08).sum()}/{len(d)} <8cm",color=color,lw=1.8)
        axes[0].axvline(8,color='black',ls='--',lw=1);axes[0].set(xlabel='Minimum initial pairwise XY root distance (cm)',ylabel='Fraction of episodes',title='Closer starts are demonstrated in V3');axes[0].legend(fontsize=8)
        rows=private['v3_full']['rows']
        for row in rows:
            xy=np.array([row['object_position.'+o][:2] for o in OBJECTS]);a,b=min(combinations(range(3),2),key=lambda pair:np.linalg.norm(xy[pair[0]]-xy[pair[1]]));distance=np.linalg.norm(xy[a]-xy[b])
            if distance<.08:axes[1].plot(xy[[a,b],0],xy[[a,b],1],color='#c0392b',alpha=.35,lw=.8)
        for obj in OBJECTS:
            xy=np.array([r['object_position.'+obj][:2] for r in rows]);axes[1].scatter(*xy.T,s=5,c=COLORS[obj],alpha=.35)
        axes[1].set(xlabel='Initial X (m)',ylabel='Initial Y (m)',title='V3: closest pair per episode, shown when <8cm',aspect='equal');axes[1].grid(alpha=.12)
        fig.supxlabel('The 8cm line is a historical root-distance reference. Shorter roots do not establish overlap; rotations and meshes were not verified.',fontsize=9)
        save(fig,'minimum_separation')
        fig,axes=plt.subplots(2,3,figsize=(12,8),constrained_layout=True)
        orders=[' < '.join(p) for p in permutations(OBJECTS)];short=[o.replace('_block','').replace(' < ','–') for o in orders]
        order_vmax=max(data['cohorts'][key]['extra']['joint_xy_orderings'].get(f'X: {x}; Y: {y}',0) for key in names for x in orders for y in orders)
        for j,(key,label) in enumerate(zip(names,labels)):
            rows=private[key]['rows'];xy=np.array([[r['object_position.'+o][:2] for o in OBJECTS] for r in rows])
            for i,obj in enumerate(OBJECTS):
                delta=xy[:,i]-xy[:,1];axes[0,j].scatter(*delta.T,s=7,c=COLORS[obj],alpha=.5,label=obj.replace('_block',''))
            axes[0,j].set(xlim=(-.36,.36),ylim=(-.34,.34),xlabel='X relative to blue (m)',ylabel='Y relative to blue (m)',title=label,aspect='equal')
            counts=data['cohorts'][key]['extra']['joint_xy_orderings'];matrix=np.array([[counts.get(f'X: {x}; Y: {y}',0) for x in orders] for y in orders])
            im=axes[1,j].imshow(matrix,origin='lower',cmap='viridis',vmin=0,vmax=order_vmax)
            for a in range(6):
                for b in range(6):axes[1,j].text(a,b,str(matrix[b,a]),ha='center',va='center',fontsize=7,color='white' if matrix[b,a]<order_vmax*.6 else 'black')
            axes[1,j].set(xticks=range(6),xticklabels=short,yticks=range(6),yticklabels=short,xlabel='X ordering',ylabel='Y ordering',title=f"{strict_joint_order_count(data['cohorts'][key]['extra'])}/36 combined orderings")
            axes[1,j].tick_params(axis='x',labelrotation=60,labelsize=6);axes[1,j].tick_params(axis='y',labelsize=6)
        axes[0,0].legend(fontsize=7);fig.suptitle('Relative layout diversity is retained in V3')
        fig.supxlabel('Ordering is spatial, not pick sequence. Count matrices use common scales; continuous joint coverage is not guaranteed.',fontsize=9)
        save(fig,'relative_layouts_and_orderings')
    record_environment(args.output,'figures')


def validate(args):
    from PIL import Image
    out=args.output;data=json.loads((out/'metrics.json').read_text());manifest=json.loads((out/'manifest.json').read_text())
    for path,digest in {**manifest['source_sha256'],**manifest['official_specs_sha256']}.items():
        if sha256(path)!=digest:raise ValueError('Source or original spec changed: '+path)
    prior=json.loads((args.cache/'preserved_before.json').read_text())
    for item in prior:
        if sha256(item['path'])!=item['sha256']:raise ValueError('Pre-existing file changed: '+item['path'])
    audit=json.loads((out/'integrity.json').read_text())
    assert audit['passed'] and audit['audit_complete'] and audit['global_rows_ordered'] and audit['numeric_trajectory_duplicate_check_complete']
    assert audit['episodes']==388 and audit['frames']==940900
    checks=json.loads((out/'rdf_verification.json').read_text())['checks'];by_spec={c['spec']:c for c in checks}
    v3=data['cohorts']['v3_full']
    assert all(not c['errors'] and c['num_episodes']==388 for c in checks)
    for name,kind in [('object_pose','public'),('object_pose_wide','wide')]:
        deficient=0
        for coverage in by_spec[name]['axes'][0]['coverage']:
            obj=coverage['object_name'];expected=np.asarray(v3['extra']['wide'][obj]['counts_x_y'] if kind=='wide' else v3['official']['objects'][obj]['eval_grid_counts_x_y'])
            assert np.array_equal(np.asarray(coverage['counts']),expected.T)
            deficient+=int((expected<3).sum())
        assert deficient==by_spec[name]['violations']
    assert by_spec['image_augmentation']['passed'] and by_spec['object_property']['passed']
    light=by_spec['image_augmentation']['axes'][0]['coverage'][0]['counts']
    assert np.array_equal(np.asarray(light),np.asarray(v3['official']['lighting']['grid_counts_intensity_temperature']).T)
    sparql=json.loads((out/'sparql_summary.json').read_text())
    assert sparql['episodes']['distinct_episodes']==388 and sparql['episodes']['rows']==1164
    expected={name:by_spec[name]['violations'] for name in ['object_pose','object_pose_wide']}
    assert sparql['uncovered_cells']['deficient_cells_by_spec']==expected
    rows=list(csv.DictReader((out/'comparison.csv').open()))
    for row in rows:
        cohort=data['cohorts'][row['cohort']];extra=cohort['extra'];sep=data['separation'][row['cohort']]
        assert int(row['episodes'])==cohort['official']['episodes']
        assert int(row['wide_covered'])==sum(extra['wide'][o]['covered'] for o in OBJECTS)
        assert int(row['wide_empty'])==sum(extra['wide'][o]['empty'] for o in OBJECTS)
        assert int(row['wide_insufficient_nonempty'])==sum(extra['wide'][o]['insufficient_nonempty'] for o in OBJECTS)
        assert int(row['episodes_min_pair_below_8cm'])==sep['minimum_xy']['below_8cm']
    evidence=json.loads((out/'recovery_evidence.json').read_text())
    assert evidence['v3']['episodes']==388 and evidence['v3']['confirmed_recoveries'] is None
    assert not evidence['object_orientation_recorded'] and not evidence['recovery_count_verified']
    provenance=json.loads((out/'provenance.json').read_text())
    assert provenance['dataset_role']['actual_policy_training_ids'] is None and provenance['dataset_role']['actual_policy_validation_ids'] is None
    files=[p for p in out.rglob('*') if p.is_file() and p.name!='validation.json']
    assert len(list((out/'figures').glob('*.png')))==4
    for path in files:
        assert path.stat().st_size<1_000_000,path
        assert path.suffix in {'.json','.csv','.md','.ttl','.png','.pdf','.txt'},path
        if path.suffix=='.json':json.loads(path.read_text(),parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
        if path.suffix=='.png':
            with Image.open(path) as image:image.verify()
        elif path.suffix=='.pdf':
            blob=path.read_bytes();assert blob.startswith(b'%PDF-') and len(re.findall(rb'/Type\s*/Page\b',blob))==4
        else:
            assert not re.search(r'hf_[A-Za-z0-9]{20,}|(?:ghp|gho|ghs)_[A-Za-z0-9]{20,}|/Users/[^/]+/|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',path.read_text()),path
    record_environment(out,'validate')
    write_json(out/'validation.json',{'status':'passed','preserved_preexisting_files':len(prior),
        'preservation_snapshot_sha256':sha256(args.cache/'preserved_before.json'),
        'checks':['Pinned V3 input SHA-256/LFS hashes match','All-frame numeric integrity complete with no errors',
            'Official RDF/OWL/SHACL verifier and independent position/lighting grids agree',
            'SPARQL recovers 388 episodes /1164 initial positions and the same deficient-cell counts',
            'Comparison table, separation counts, unknown policy split and unavailable recovery/rotation evidence agree',
            'Four PNGs and four-page vector PDF parse','Every pre-existing protected file, including unfinished V2 evaluation work, is byte-identical'],
        'limitations':'No simulator/video/mesh replay, executed collector trace, actual policy split, executed-noisy action or recovery labels available.'})
    print('V3 artifact and preservation checks passed')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase',choices=['all',*PHASES],default='all')
    parser.add_argument('--dataset',type=Path,default=Path('datasets')/REPO)
    parser.add_argument('--cache',type=Path,default=Path('.cache/verification/v3'))
    parser.add_argument('--output',type=Path,default=Path('reports/data_verification/v3'))
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    args.cache.mkdir(parents=True,exist_ok=True)
    if not (args.cache/'download_manifest.json').exists() and (args.output/'download_manifest.json').exists():
        shutil.copyfile(args.output/'download_manifest.json',args.cache/'download_manifest.json')
    if not (args.cache/'preserved_before.json').exists():
        roots=['reports/data_verification/v1','reports/data_verification/v2','reports/data_verification/v2_proposal',
               'specs/data_verification','scripts/verification','tests']
        protected=[p for root in roots for p in Path(root).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        protected.append(Path('docs/data_verification_cpu.md'))
        write_json(args.cache/'preserved_before.json',[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha256(p)} for p in sorted(set(protected))])
    source=validate_inputs(args)
    if args.phase in ['all','compute']:compute(args,source)
    if args.phase in ['all','rdf']:rdf(args)
    if args.phase in ['all','figures']:figures(args)
    if args.phase in ['all','validate']:validate(args)


if __name__=='__main__':main()
