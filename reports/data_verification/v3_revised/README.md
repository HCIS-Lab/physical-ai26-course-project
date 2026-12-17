# Revised V3 verification — December 17, 2026

Successful repository `pai26-group6/toyblocks-v3-revised`, revision **a46d518e8c144c8dd7912a5637acf77073e64988**. Separate failed repository `pai26-group6/toyblocks-v3-revised-failed`, revision **fe181facb7e774cc20f322e2e8d636aa2bcded32**. These replace original V3 for intended training according to the cards; preserve original V3 as historical evidence.

## Verified comparison

```csv
dataset,episodes,wide,empty,insufficient,orderings,close_8cm,minimum_cm,lighting
V1,83,18,148,2,2,0,8.195606454406677,9
V2,420,159,0,9,36,0,8.011762482325667,9
Original V3,388,162,2,4,36,72,4.323809123570362,9
Revised V3,326,152,0,16,36,54,3.593407553450092,9
Failed attempts,249,134,0,34,36,43,2.8319295802658875,9
```

The retained revised dataset contains **326 episodes / 790,550 frames**; the failed cohort **249 / 597,352 frames**. Both full numeric integrity audits pass: no null/nonfinite values, duplicate complete numeric trajectories, bad keys/indices, mismatched timestamps or wrong vector widths. Successful episodes have 2,425 frames; failed episodes range 1,445–2,425. Videos were not downloaded or checked. No mesh collision, image freshness or terminal box-frame success guarantee follows from numeric integrity.

The same 7×8, 5×4 cm, minimum-three grid is used over X3.20–3.55/Y0.68–1.00. Revised successes pass **152/168**, with **0 empty and 16 nonempty insufficient cells**; original V3 passed162/168, V2 159/168. Revised sample size is smaller. All36 combined orderings remain observed. Revised minimum root separation is **3.593 cm**, with **54/326 (16.56%)** below8cm; failed starts have43/249 (17.27%) below8cm and minimum2.832cm. Root proximity is not mesh overlap; quaternion/mesh clearance cannot be reconstructed from XYZ alone.

RDF/OWL/SHACL reused unchanged official specs and the V2 wide TTL. Revised-success results: public position FAIL (24 deficient cells,951 outside-area warnings); wide position FAIL (16 deficient cells); lighting PASS (9/9); instruction reference PASS (168 name/158 color, both≥20). SPARQL returns 40 deficient cells. Failed cohort coverage is descriptive only, not a training-quality endorsement; see its RDF result. Occupancy thresholds are practical repeat-support screens, not guarantees of sufficiency or private generalization.

## Success filtering and recovery limits

Cards' shared stages/seeds and separate outcomes reconcile to575 attempts:326 retained (56.70%) and249 failed (43.30%). Close-start retention is54/97 (55.67%); other-start retention is272/478 (56.90%). These observational differences do not establish a causal distance effect. The failed set spans all36 orderings; filtering changes support and may introduce selection bias. No joint attempt IDs/logs independently establish one-to-one completeness of the two exports. Card failure counts (two blocks inside210,one32,none7; green missing196,blue51,red2) are uploader-reported, not independently reproduced without box pose and rotation.

The revised card declares noise throughout descent/grasp plus a capped-step scaling fix, versus the original descent/grasp-disabled recording. No actual noise-source implementation, per-frame injected vectors, executed-versus-expert pairs, box pose, object quaternions or recovery labels are uploaded. Therefore descent-noise execution, corrective actions, successful recoveries and rotation diversity remain **unverified**, not zero. Stored command transitions in metrics are proxies only; ordinary motion variation is not recovery evidence. Card RMS/pilot/box-motion bounds are declarations. Actual collection commit and December14 reset/gain execution trace remain unavailable, despite current group main incorporating course fixes. State-machine damping matched the corrected value, so that fix alone did not require recollection.

No adopted revised-V3 policy split or V2+revised mixture is established. Storage `train` is not a policy split; the card's final-stage holdout is an example. Organization model metadata lists no V3 model. Failed attempts are not confirmed training examples; original V3 is explicitly retired for intended training. V2 policies' IDs0–401 and held-out402–419 remain separate from full420 comparisons. No combined training result is invented.

## Corrected evaluation evidence

`corrected_evaluation.csv` verifies actual corrected JSONL statuses, seed42, one environment,60s limit and exactly paired starts. Current HF evaluation revision is `d46a161a65fd491de7a81969fc5b01ed54582e17`. Counts: base49/50, GW47/50, AUG42/50; all0aborted. Training-support strata use actual402 V2 training episodes and the unchanged wide grid. They measure spatial support; V2 lighting/reference requirements pass for these factors. Public tests remain narrow and are not independent wide-area or private tests. Horizon20 and wall86/92/97minutes are uploader-card settings, not present in these JSONL headers. Checkpoint IDs are local paths without immutable revisions; historical checkpoint declarations must be reconfirmed for corrected runs. No shifted A/B JSONL appears in the current snapshot. Do not spend time inventing missing outcomes. Reported December16 leaderboard50/50,48/50,50/50 and intendedhorizons remain teammate reports pending receipts.

Old pre-fix evidence is preserved in the unfinished V2 evaluation directory; do not pool its0/10 V1 or50/50 V2 results with corrected protocols. Corrected seeding changes initial layouts, preventing exact pre/post pairing. No data-only causal performance claim is justified.

## Reproduction and checks

Run `.venv-verification/bin/python scripts/verification/verify_revised_v3.py` from repository root after downloading only pinned metadata/Parquet named by the manifests. It reuses existing helpers, ingest, verify and SPARQL commands; raw data, full RDF and logs stay ignored. The RDF command's exit1 denotes coverage violations, not execution errors. Figures were produced from cached first-frame factors and old outputs, not new simulator experiments. `37` relevant regression tests pass. Download manifests include per-file SHA-256; public output contains aggregate evidence only. Neither training nor evaluation behavior was changed. Existing V1/V2/originalV3 and unfinished evaluation files are preserved. No commit/push/merge.

Figures: [spatial progression](figures/spatial_progression.png), [root-distance distributions](figures/minimum_separation.png). PDF versions are vector exports. Exact comparisons and limitations support the collaborative report and poster.

## Corrected support comparison

| Model | Success/completed | Supported cells | Sparse cells | Aborted |
|---|---:|---:|---:|---:|
| act_v2_aug | 42/50 | 19/23 | 23/27 | 0 |
| act_v2_base | 49/50 | 22/23 | 27/27 | 0 |
| act_v2_gw | 47/50 | 22/23 | 25/27 | 0 |

Both strata are within the wide bounds; sparse means fewer than three placements for at least one object, not out-of-range. Corrected base fails one supported start; this is evidence against a coverage-only explanation.

Reproduce figures and corrected-log aggregation after the audit with `PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg .venv-verification/bin/python scripts/verification/finalize_revised_v3.py`; it needs the pinned corrected JSONL files in the ignored cache. Run this before drafting documents. Use HF CLI `download --repo-type dataset --revision <manifest revision> --include README.md meta/** data/**/*.parquet --local-dir datasets/<repo>` for each pinned dataset; quote glob patterns in a shell. Corrected logs use only `*damp10/*.jsonl`, never videos/weights.
