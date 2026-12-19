import sys,json,csv,shutil,hashlib
from pathlib import Path
sys.path.insert(0,'scripts/verification')
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from verify_dataset import OBJECTS,COLORS,write_json
from verify_v3 import csv_write,separation_statistics
R=Path('reports/data_verification/v3_revised');M=json.loads((R/'metrics.json').read_text());P=json.loads(Path('.cache/verification/v3_revised/plot_data.json').read_text());old=json.loads(Path('.cache/verification/v3/plot_data.json').read_text());F=R/'figures';F.mkdir(exist_ok=True)
cohorts=[('V1',old['v1_full']),('V2',old['v2_full']),('Original V3',old['v3_full']),('Revised V3',P['Revised V3'])]
fig,axes=plt.subplots(1,4,figsize=(16,4.8),constrained_layout=True,sharex=True,sharey=True)
for ax,(label,c) in zip(axes,cohorts):
 for o in OBJECTS:
  xy=np.array([r['object_position.'+o][:2] for r in c['rows']]);ax.scatter(*xy.T,s=7,c=COLORS[o],alpha=.55,label=o.replace('_block',''))
 ax.set(xlabel='Initial X (m)',ylabel='Initial Y (m)',title=label+' (n='+str(len(c['rows']))+')',xlim=(3.18,3.57),ylim=(.66,1.02),aspect='equal');ax.grid(alpha=.1)
axes[0].legend(fontsize=8);fig.suptitle('Recorded initial spatial support across four dataset iterations');fig.supxlabel('Full retained datasets; sample sizes differ. Coverage does not certify policy performance or mesh clearance.',fontsize=10)
fig.savefig(F/'spatial_progression.png',dpi=190);fig.savefig(F/'spatial_progression.pdf');plt.close(fig)
fig,ax=plt.subplots(figsize=(8,4.5),constrained_layout=True)
for label,c in cohorts+[('Revised failures',P['Failed attempts'])]:
 vals=c.get('minima',c.get('minimum_pair_distances_m'));d=np.sort(vals)*100;ax.plot(d,np.arange(1,len(d)+1)/len(d),label=label+' (n='+str(len(d))+')')
ax.axvline(8,color='black',ls='--',lw=1);ax.set(xlabel='Minimum initial pairwise XY root distance (cm)',ylabel='Fraction of episodes',title='Close-start distributions; successful retention conditions the sample');ax.legend(fontsize=8);fig.savefig(F/'minimum_separation.png',dpi=190);fig.savefig(F/'minimum_separation.pdf');plt.close(fig)
# Corrected rollout comparison, using actual V2 training IDs.
training=json.loads(Path('.cache/verification/v3/initial_v2.json').read_text())[:402]
grid={o:np.histogram2d([r['object_position.'+o][0] for r in training],[r['object_position.'+o][1] for r in training],bins=[np.linspace(3.2,3.55,8),np.linspace(.68,1,9)])[0] for o in OBJECTS}
def supported(row):
 for o in OBJECTS:
  x,y=row['factors']['object_position'][o][:2]
  if not(3.2<=x<=3.55 and .68<=y<=1):return False
  i=min(6,int((x-3.2)/.05));j=min(7,int((y-.68)/.04))
  if grid[o][i,j]<3:return False
 return True
rows=[];headers={};starts=[]
for p in sorted(Path('.cache/verification/v3_revised/evaluation').rglob('*damp10/*.jsonl')):
 records=[json.loads(l) for l in p.read_text().splitlines() if l.strip()];h=records[0];eps=[r for r in records if r['type']=='episode'];done=[r for r in eps if r['status']!='aborted'];inside=[r for r in done if supported(r)];outside=[r for r in done if not supported(r)];model=p.parts[-3];headers[model]=h
 assert len({r['episode'] for r in eps})==len(eps)==50
 rows.append(dict(model=model,completed=len(done),successes=sum(r['status']=='succeeded' for r in done),failed=sum(r['status']=='failed' for r in done),aborted=len(eps)-len(done),seed=h['seed'],num_envs=h['num_envs'],limit_s=h['episode_length_s'],supported_successes=sum(r['status']=='succeeded' for r in inside),supported_completed=len(inside),sparse_successes=sum(r['status']=='succeeded' for r in outside),sparse_completed=len(outside),horizon_card_reported=20,wall_minutes_card_reported={'act_v2_base':86,'act_v2_gw':92,'act_v2_aug':97}[model]))
 starts.append([(r['factors'],r['instruction']) for r in eps])
assert len(rows)==3 and starts[0]==starts[1]==starts[2]
csv_write(R/'corrected_evaluation.csv',rows)
# Public aggregate provenance, never local paths from JSONL headers.
write_json(R/'corrected_evaluation_sources.json',json.loads(Path('.cache/verification/v3_revised/evaluation/corrected_manifest.json').read_text()))
for h in headers.values():h.pop('checkpoint',None);h.pop('robot_base',None);h.pop('fixed_objects',None)
write_json(R/'corrected_evaluation_config.json',{'headers':headers,'paired_initial_factors':True,'checkpoint_revision_in_jsonl':None,'horizon_and_runtime':'Uploader card only, not encoded in these JSONL headers','A_B':'No matching shifted JSONL files in current snapshot'})
# Selection analysis, never confuse correlation with causal effect.
s=M['Revised V3']['separation']['minimum_xy']['below_8cm'];f=M['Failed attempts']['separation']['minimum_xy']['below_8cm']
selection={'retained':326,'failed':249,'attempts_reconciled':575,'retention_rate':326/575,'close_retained':s,'close_failed':f,'retention_close':s/(s+f),'retention_other':(326-s)/(575-s-f),'interpretation':'Card outcome labels and common recording attribution; descriptive selection association, not causal effect. No per-attempt identity/log independently verifies the 575-attempt pairing.'}
write_json(R/'selection_analysis.json',selection)
shutil.copyfile('.cache/verification/v3_revised/tests.txt',R/'tests.txt')
comparison=(R/'comparison.csv').read_text();result=M['Revised V3'];failed=M['Failed attempts'];manifest=json.loads((R/'toyblocks-v3-revised_manifest.json').read_text());fmanifest=json.loads((R/'toyblocks-v3-revised-failed_manifest.json').read_text())
text=f'''# Revised V3 verification — December 17, 2026

Successful repository `pai26-group6/toyblocks-v3-revised`, revision **{manifest['revision']}**. Separate failed repository `pai26-group6/toyblocks-v3-revised-failed`, revision **{fmanifest['revision']}**. These replace original V3 for intended training according to the cards; preserve original V3 as historical evidence.

## Verified comparison

```csv
{comparison.strip()}
```

The retained revised dataset contains **326 episodes / 790,550 frames**; the failed cohort **249 / 597,352 frames**. Both full numeric integrity audits pass: no null/nonfinite values, duplicate complete numeric trajectories, bad keys/indices, mismatched timestamps or wrong vector widths. Successful episodes have 2,425 frames; failed episodes range 1,445–2,425. Videos were not downloaded or checked. No mesh collision, image freshness or terminal box-frame success guarantee follows from numeric integrity.

The same 7×8, 5×4 cm, minimum-three grid is used over X3.20–3.55/Y0.68–1.00. Revised successes pass **152/168**, with **0 empty and 16 nonempty insufficient cells**; original V3 passed162/168, V2 159/168. Revised sample size is smaller. All36 combined orderings remain observed. Revised minimum root separation is **3.593 cm**, with **54/326 (16.56%)** below8cm; failed starts have43/249 (17.27%) below8cm and minimum2.832cm. Root proximity is not mesh overlap; quaternion/mesh clearance cannot be reconstructed from XYZ alone.

RDF/OWL/SHACL reused unchanged official specs and the V2 wide TTL. Revised-success results: public position FAIL (24 deficient cells,951 outside-area warnings); wide position FAIL (16 deficient cells); lighting PASS (9/9); instruction reference PASS (168 name/158 color, both≥20). SPARQL returns {result['sparql_deficient_rows']} deficient cells. Failed cohort coverage is descriptive only, not a training-quality endorsement; see its RDF result. Occupancy thresholds are practical repeat-support screens, not guarantees of sufficiency or private generalization.

## Success filtering and recovery limits

Cards' shared stages/seeds and separate outcomes reconcile to575 attempts:326 retained (56.70%) and249 failed (43.30%). Close-start retention is{s}/{s+f} ({100*s/(s+f):.2f}%); other-start retention is{326-s}/{575-s-f} ({100*(326-s)/(575-s-f):.2f}%). These observational differences do not establish a causal distance effect. The failed set spans all36 orderings; filtering changes support and may introduce selection bias. No joint attempt IDs/logs independently establish one-to-one completeness of the two exports. Card failure counts (two blocks inside210,one32,none7; green missing196,blue51,red2) are uploader-reported, not independently reproduced without box pose and rotation.

The revised card declares noise throughout descent/grasp plus a capped-step scaling fix, versus the original approach-only/descent-disabled recording. No actual noise-source implementation, per-frame injected vectors, executed-versus-expert pairs, box pose, object quaternions or recovery labels are uploaded. Therefore descent-noise execution, corrective actions, successful recoveries and rotation diversity remain **unverified**, not zero. Stored command transitions in metrics are proxies only; ordinary motion variation is not recovery evidence. Card RMS/pilot/box-motion bounds are declarations. Actual collection commit and December14 reset/gain execution trace remain unavailable, despite current group main incorporating course fixes. State-machine damping matched the corrected value, so that fix alone did not require recollection.

No adopted revised-V3 policy split or V2+revised mixture is established. Storage `train` is not a policy split; the card's final-stage holdout is an example. Organization model metadata lists no V3 model. Failed attempts are not confirmed training examples; original V3 is explicitly retired for intended training. V2 policies' IDs0–401 and held-out402–419 remain separate from full420 comparisons. No combined training result is invented.

## Corrected evaluation evidence

`corrected_evaluation.csv` verifies actual corrected JSONL statuses, seed42, one environment,60s limit and exactly paired starts. Current HF evaluation revision is `d46a161a65fd491de7a81969fc5b01ed54582e17`. Counts: base49/50, GW47/50, AUG42/50; all0aborted. Training-support strata use actual402 V2 training episodes and the unchanged wide grid. They measure spatial support; V2 lighting/reference requirements pass for these factors. Public tests remain narrow and are not independent wide-area or private tests. Horizon20 and wall86/92/97minutes are uploader-card settings, not present in these JSONL headers. Checkpoint IDs are local paths without immutable revisions; historical checkpoint declarations must be reconfirmed for corrected runs. No shifted A/B JSONL appears in the current snapshot. Do not spend time inventing missing outcomes. Reported December16 leaderboard50/50,48/50,50/50 and intendedhorizons remain teammate reports pending receipts.

Old pre-fix evidence is preserved in the unfinished V2 evaluation directory; do not pool its0/10 V1 or50/50 V2 results with corrected protocols. Corrected seeding changes initial layouts, preventing exact pre/post pairing. No data-only causal performance claim is justified.

## Reproduction and checks

Run `.venv-verification/bin/python scripts/verification/verify_revised_v3.py` from repository root after downloading only pinned metadata/Parquet named by the manifests. It reuses existing helpers, ingest, verify and SPARQL commands; raw data, full RDF and logs stay ignored. The RDF command's exit1 denotes coverage violations, not execution errors. Figures were produced from cached first-frame factors and old outputs, not new simulator experiments. `37` relevant regression tests pass. Download manifests include per-file SHA-256; public output contains aggregate evidence only. Neither training nor evaluation behavior was changed. Existing V1/V2/originalV3 and unfinished evaluation files are preserved. No commit/push/merge.

Figures: [spatial progression](figures/spatial_progression.png), [root-distance distributions](figures/minimum_separation.png). PDF versions are vector exports. Exact comparisons and limitations support the collaborative report and poster.
'''
(R/'README.md').write_text(text)
(R/'recommendations.md').write_text('''# Recommendations before training and final evaluation

1. Use revised V3 rather than retired original V3 for intended new training, subject to explicit source/stage-aware split confirmation. Do not include failed attempts as successful supervised demonstrations. Confirm the actual V2 mixture; calculate coverage on chosen training IDs after holdouts, not all retained episodes.
2. Resolve 16 revised wide-grid deficiencies using metrics.json before targeted collection; no empty cells remain. Preserve the 36 joint orderings and sample diverse valid close layouts. Public coverage deficits do not justify public-position oversampling.
3. Ask Sophie for the executed collector commit/patch, capped-step noise implementation, stage/attempt IDs and logs. Record clean target, executed target, injected vector/mask, phase, quaternions and box pose to establish actual descent noise, corrections and recoveries. Current card statements are not execution verification.
4. Replay the closest successful and failed starts with meshes/contact checks; verify settling and claimed footprint clearance. XYZ root distance cannot certify overlap or the claimed box-motion bound. Review failed cohort terminal labels using actual box pose/visualizer.
5. Use corrected post-December14 rollout settings. Preserve pre-fix scores as superseded historical context. Confirm best checkpoint immutable SHA and training snapshot, horizon, wall timing, seed and fixed box; get leaderboard receipts. Prioritize independent wide and close-start evaluation, including planned A/B if available, before another broad collection round.
6. Add the required LeRobot visualization: first/last frames, both cameras and state/action curves. Upload true screenshots, not synthetic images. No recovery plot should be labelled confirmed without event evidence.
''')
write_json(R/'validation.json',{'status':'passed','numeric_audits':2,'regression_tests':37,'source_script_sha256':hashlib.sha256(Path('scripts/verification/verify_revised_v3.py').read_bytes()).hexdigest(),'comparisons':'identical prior grids/thresholds; full retained cohorts; failed cohort separate','limitations':['No video or simulator validation','No executed noise source/trace','No actual revised policy split','No corrected checkpoint SHA in JSONL','A/B outcomes missing']})
print('Phase1 SAVED',json.dumps(selection));print('Corrected',rows)
