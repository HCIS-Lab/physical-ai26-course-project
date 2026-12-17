# Toy Blocks V3 data verification

Reviewed December 16, 2026 (Asia/Taipei). **V3 adds recorded close layouts while retaining the broad marginal XY and ordering diversity of V2. Noise injection, recovery events and mesh clearance remain unverified.** This is a dataset audit, with no new policy training, simulator runs or evaluation scores.

## Snapshot and integrity

- Dataset: [`pai26-group6/toyblocks-v3`](https://huggingface.co/datasets/pai26-group6/toyblocks-v3/tree/2fd8b03eb91e1d61d5d645e3193367a3ad1f7ef9), revision **`2fd8b03eb91e1d61d5d645e3193367a3ad1f7ef9`**.
- Downloaded **7 files, 89,721,391 bytes**: README, info/stats/tasks metadata, episode metadata and two data Parquet shards. SHA-256 and Hub LFS hashes checked; no videos or model weights downloaded. See [download_manifest.json](download_manifest.json).
- **388 episodes, 940,900 frames; 2,425 frames per episode, 60 Hz.** All-frame numeric audit passed: zero null/nonfinite values, wrong vector widths, duplicate episode/frame keys, duplicate global indices, timestamp mismatches, unknown task rows or duplicate complete numeric trajectories. IDs, row ordering, episode metadata and declared numeric types match. See [integrity.json](integrity.json). Duplicate checking excludes videos; video integrity was not assessed.
- Recorded: one 8-component action, 9-component robot state, three object XYZ trajectories, lighting, object colors, task/instruction and frame/time identifiers. Camera features exist in metadata but were excluded from retrieval. Object quaternions, box pose, executed-versus-expert command pairs, injected noise vectors/masks and recovery labels are absent.
- V3 is a **standalone 388-episode upload**. Its schema and FPS match V2; the card says they *can* be trained together. No actual V3-only or mixed training recipe/split was found in the available model metadata. HF `train: 0:388` is a **storage split**, not evidence of a policy training/validation split. The card's s23 IDs **369–387** are a holdout *example*, not an established validation set. No training IDs have been invented.
- V1 baseline revision: `2ff1b2828562881fa210df36388b948af655494b`; V2: `cd28ac1bab4948c3e8f6da11c0debd7835a9ff94`. Comparisons below use **full datasets**, not their different policy splits. Original V1/V2 metrics are reused; existing V2 Parquet supplies full-precision initial factors and command transitions only.

## Progression on identical checks

| Recorded measure | V1 | V2 | V3 |
|---|---:|---:|---:|
| Episodes / frames | 83 / 201,275 | 420 / 1,018,500 | 388 / 940,900 |
| Wide cells with ≥3 episodes, out of 168 | 18 | 159 | **162** |
| Wide empty / nonempty insufficient cells | 148 / 2 | 0 / 9 | **2 / 4** |
| Wide passing cells: green / blue / red, each out of 56 | 6 / 6 / 6 | 52 / 53 / 54 | **54 / 52 / 56** |
| Public-position cells with ≥3, out of 27 | 0 | 5 | 3 |
| Public empty / nonempty insufficient cells | 25 / 2 | 9 / 13 | 8 / 16 |
| Combined strict X/Y orderings, out of 36 | 2 | 36 | **36** |
| Unique joint layouts rounded to 2 cm | 82 | 420 | **388** |
| Episodes with initial minimum pair distance <8 cm | 0 | 0 | **72 (18.56%)** |
| Minimum / median episode-minimum XY distance, cm | 8.196 / 14.806 | 8.012 / 12.707 | **4.324 / 11.843** |
| Lighting cells passing, out of 9 | 9 | 9 | **9** |
| Name-form / color-form instructions | 43 / 40 | 226 / 194 | **188 / 200** |

Machine-readable values: [comparison.csv](comparison.csv), [object_comparison.csv](object_comparison.csv), [metrics.json](metrics.json). Rounded values in this report are descriptive; different dataset sizes and successful-only retention affect comparisons.

## Spatial coverage and density

The V2 wide screen is unchanged: **X [3.20, 3.55] m, Y [0.68, 1.00] m**, **7×8** equal-area cells, **5×4 cm**, minimum **3 episodes per object/cell**. The V3 copy of [object_pose_wide.ttl](specs/object_pose_wide.ttl) is byte-identical to V2. A 388-episode equal-area reference gives **6.929 placements per cell**; meeting the threshold everywhere requires at least 168 placements per object. Three is a coarse repeated-support screen, not statistical sufficiency or a performance guarantee. It preserves the prior comparison rather than adapting the threshold to the new result. Minimum-three cells correspond to 1,500 placements/m² locally; V3's overall mean is 3,464.286 placements/m² per object.

| Block | Recorded X range, m | Recorded Y range, m | Wide passing / empty / insufficient | Cell count range | Occupancy CV / normalized entropy |
|---|---|---|---:|---:|---:|
| Green | 3.200808525–3.549475908 | 0.681144893–0.998703957 | 54 / 0 / 2 | 2–15 | 0.433 / 0.977 |
| Blue | 3.200501680–3.549102068 | 0.680372238–0.998060524 | 52 / 2 / 2 | 0–14 | 0.406 / 0.974 |
| Red | 3.200551748–3.549698353 | 0.681405067–0.999535322 | 56 / 0 / 0 | 3–13 | 0.275 / 0.991 |

**All 1,164 initial block positions are within the wide bounds.** Green and blue have localized count variation; red is more even on this grid. The largest green cell has 15 placements, 2.165× the equal-area reference. Conditional placement and successful-only selection can produce nonuniform marginals; these statistics do not establish a sampling bug or its cause.

V3 newly passes **9** previously deficient object/cells but falls below threshold in **6** previously passing ones. Blue's two new empty cells had V2 counts 4 and 10. Exact deficient cells follow (intervals use the existing grid's boundary rules):

| Block | X interval, m | Y interval, m | V2 count | V3 count | Placement deficit to 3 |
|---|---|---|---:|---:|---:|
| Green | 3.25–3.30 | 0.84–0.88 | 6 | 2 | 1 |
| Green | 3.30–3.35 | 0.88–0.92 | 9 | 2 | 1 |
| Blue | 3.35–3.40 | 0.72–0.76 | 4 | 2 | 1 |
| Blue | 3.35–3.40 | 0.96–1.00 | 10 | 1 | 2 |
| Blue | 3.40–3.45 | 0.72–0.76 | 4 | 0 | 3 |
| Blue | 3.45–3.50 | 0.96–1.00 | 10 | 0 | 3 |

These are **11 missing object/cell placements**, not a prescribed number of new episodes: placements may share a demonstration, and reachability, physical clearance and the final split need checking. See [cell_coverage.csv](cell_coverage.csv).

A **hypothetical full V2+V3 aggregation** contains 808 episodes / 1,959,400 frames and passes **168/168** wide cells (zero empty or insufficient). There are zero shared joint XY signatures between V2 and V3 rounded to 1 µm; this is not a cross-dataset video/trajectory duplicate audit. No datasets were merged and no split was created. Removing held-out stages or a suspect episode changes the training cohort; recheck coverage on the actual chosen training IDs.

The original official screen remains **3×3, 2×2 cm cells, minimum 3**, in the green X 3.42–3.48/Y 0.79–0.85, blue X 3.30–3.36/Y 0.79–0.85, red X 3.36–3.42/Y 0.69–0.75 rectangles. V3 has **13/12/8** placements inside those rectangles and **1/2/0** passing cells. At a uniform wide reference, an official cell would receive only **1.386** placements per object in 388 episodes. These public-region deficits do not justify evaluation-specific oversampling, establish policy failure, or measure private-test generalization. No V3 episode simultaneously places all three blocks within their public rectangles.

## Relative layouts, separation and initial height

V3 retains **all 6 X orderings, all 6 Y orderings and all 36 combinations**. Combined counts range **3–20**; they are spatial orderings, not the fixed pick sequence. All 388 joint and blue-relative layout signatures remain unique at 1 mm, 1 cm and 2 cm rounding. This does not imply dense coverage of the continuous multi-object configuration space. All observed ordering counts are in [relative_orderings.csv](relative_orderings.csv).

For each episode, take the minimum of the three frame-zero XY root distances. V3 percentiles **0/5/25/50/75/95/100** are **4.324 / 6.104 / 8.788 / 11.843 / 15.523 / 20.329 / 27.980 cm**. There are **72/388 (18.56%)** episodes below 8 cm, **60 (15.46%)** below 7.5 cm and **3 (0.77%)** below 5 cm. Strict and 1 µm tolerance counts agree; XYZ minimum-distance threshold counts are also unchanged.

| Pair | Minimum / median XY distance, cm | Pair observations <8 cm |
|---|---:|---:|
| Green–blue | 4.324 / 18.375 | 26 |
| Green–red | 5.142 / 18.419 | 17 |
| Blue–red | 4.829 / 18.775 | 30 |

The **73 close pair observations occur in 72 episodes**; one episode has two close pairs. No XY roots coincide within 1 µm. **Root distance is neither mesh clearance nor a collision test**: differently shaped/rotated blocks can have different boundaries and root offsets. The recorded close starts demonstrate that V3 did not retain V2's strict 8 cm initial root exclusion. They do not verify the card's replacement rule of ≥1 cm rotated-footprint clearance or prove absence of penetration. Those properties require the actual mesh geometry, quaternions and simulator replay.

The three <5 cm review candidates are episodes **77** (blue–red, 4.941 cm), **355** (blue–red, 4.829 cm) and **379** (green–blue, 4.324 cm). These are review candidates, not confirmed collisions.

Initial Z ranges (m): green **0.392773836851** constant; blue **0.392776757479–0.392776817083**; red **0.392774969339–0.396249055862**, a **3.474 mm** span. The red height tail warrants settling/contact review; it does not by itself prove rotation, overlap or bad physics. See [separation_summary.csv](separation_summary.csv) and `initial_z` in metrics.

## Lighting and instruction checks

V3 lighting spans intensity **2503.087–7999.658** and temperature **3009.146–6476.603 K**, within the unchanged 2500–8000 / 3000–6500 ranges. All **9/9** lighting cells pass, with **33–54** episodes per cell. Both official instruction forms exceed the minimum 20 per object: **188 name-based (48.45%)**, **200 color-based (51.55%)**. All 18 lighting×instruction strata are occupied, minimum **12** episodes. Recorded object RGB values are constant and match the established property interpretation. Numeric lighting coverage does not confirm reset-render freshness in excluded camera frames.

## Noise, recovery and rotation: evidence boundaries

**Uploader declarations**, rather than independently verified execution settings: 23 stages with seeds 4101–4123, 575 attempted / 388 saved successful episodes (**67.48%** retention); random yaw ±45°; ≥1 cm rotated-footprint clearance; DART-like closed-loop noise with clean stored expert actions. The card gives joint standard deviations **[0.0045, 0.0084, 0.0049, 0.0108, 0.0057, 0.0139, 0.025] rad**, AR(1) **ρ=0.975**, no gripper noise, late-approach fading and no descent/grasp noise. Attempt-level executed-minus-label RMS and pilot success rates are declarations without uploaded logs; they are not independently verified rollout results or a controlled causal comparison. Stage ranges sum to the observed 388 episodes; seed execution is not proven. See [stage_summary.csv](stage_summary.csv) and [provenance.json](provenance.json).

**Recorded command evidence:** all **388/388** V3 episodes have exactly three closing and three opening commands. Closures occur at frames **345, 1155, 1965**; openings at **775, 1585, 2395**. The same schedule occurs in all 420 V2 episodes. V3 therefore contains **1,164 closing commands** and **zero episodes with extra closing commands**. These are command transitions, not observed physical grasps or failed attempts. Motion correction can occur inside a phase without another closure.

**Confirmed perturbation, failed-grasp, corrective-action and recovery-event counts are unavailable, not zero.** A single action field plus robot/object motion does not establish whether an action is the clean expert target, how much noise was executed, or whether ordinary variation represents recovery. No recovery-event plot is produced because event labels would be speculative. Object quaternion fields are absent, so rotation distribution/convention and shape-symmetry-aware diversity cannot be verified. No rotation statistics are inferred from initial Z or XYZ movement. See [recovery_evidence.json](recovery_evidence.json).

The card also flags **merged episode 39**, reportedly ending with the last block on the box edge and the box displaced about **5 cm**, yet accepted by its success check. This is an **uploader-reported issue**; box pose and video were not available to verify it. Preserve the source, review this episode with the collector, and decide explicitly whether to exclude it from a training manifest. A fixed private-evaluation destination does not make a demonstration with an accidentally displaced box acceptable automatically.

## December 14 course fixes and collection provenance

The inspected current group main, **`b66a228bf754853eea2f0069512da8ceb221c4c7`**, contains upstream merge **`60e3e6ec4c347115e1da25fcbc75410c79f1bafd`** and these fixes:

- [`969c40f`](https://github.com/HCIS-Lab/physical-ai26-course-project/commit/969c40fa7630cb2def5797f6b9130260cdf28bb7): set shared joint-position actuator damping to **10 on all 9 joints**, from initialization; remove collection-only runtime writes. Prior rollout defaults differed (arm 4, gripper 100).
- [`46249f8`](https://github.com/HCIS-Lab/physical-ai26-course-project/commit/46249f86a7dcd4fbd14cfc3c06e96165ac04a68e): episode-indexed randomization and reset/partial-batch handling, so resets and execution timing do not shift the intended factor sequence.
- [`1b759ee`](https://github.com/HCIS-Lab/physical-ai26-course-project/commit/1b759ee98c1537856b651fef6a60b7358e144b46): move **5 reset rerenders** into shared setup so collection/teleoperation also receive fresh reset images.

**V3's executed collector commit, overrides, gain/reset trace and DART collector source were not uploaded or found in the inspected branches.** The checked-in reference collector has no DART implementation; its task configuration still contains narrow V1 XY ranges and an 8 cm minimum. Those files cannot be treated as V3's executed configuration. Upload date and current-main ancestry cannot prove collection used the fixes. Numeric integrity cannot certify damping, deterministic resets or image freshness. Archive the real collector and runtime settings before making a provenance claim; use a frozen post-fix runtime for final comparisons.

The card says the noise covariance was estimated using ACT V2 errors on its held-out **s23, IDs 402–419**. That set has consequently informed collection design and is **not an untouched final test**. This is distinct from assuming those episodes were used as supervised training labels. Reserve fresh, independent final-evaluation seeds and document validation use.

## Verification, reproduction and artifacts

The existing RDF/OWL, SHACL and SPARQL workflow is reused unchanged: three original official TTL specifications plus the byte-identical V2 wide TTL copy. Its exit code **1** reflects **24 public-position and 6 wide-position deficient cells**, not an execution error; lighting and object-reference checks pass. The **1,131 public-position warnings** are initial placements outside the small official rectangles (1,164 minus 33 inside); there are no wide out-of-range warnings. SPARQL recovers **388 episodes / 1,164 initial positions** and the same **30 deficient cells**. These position coverage failures do not mean corrupt frames or mesh collisions. [rdf_verification.json](rdf_verification.json) and [sparql_summary.json](sparql_summary.json) retain aggregate results; raw RDF and verbose logs stay ignored. [validation.json](validation.json) checks numeric/RDF agreement, table counts, figures, unknown evidence and preservation of pre-existing work. **175 CPU regression tests passed**, including 14 new V3 cases; selection and hashes are in [tests.txt](tests.txt).

Use the existing CPU environment and local HF authentication; never put a token in a command or report. With the existing pinned V1/V2 baselines and V2 Parquet present:

```sh
.venv-verification/bin/hf download pai26-group6/toyblocks-v3 \
  --repo-type dataset --revision 2fd8b03eb91e1d61d5d645e3193367a3ad1f7ef9 \
  --include README.md 'meta/**' 'data/**/*.parquet' \
  --local-dir datasets/pai26-group6/toyblocks-v3
.venv-verification/bin/python scripts/verification/verify_v3.py --phase all
```

Run from the repository root. Published V3 manifests/provenance bootstrap the ignored cache on a fresh checkout; the latter preserves the inspected historical source reference rather than silently claiming a new provenance inspection. The compute phase validates input hashes and reuses an integrity receipt only when input/helper/cache hashes match. Without a receipt it runs the full numeric audit. Phases `compute`, `rdf`, `figures`, `validate` can be run separately; avoid recomputing valid results unnecessarily. This audit used the existing verification venv for RDF and regression work and an existing read-only CPU Python for initial numeric/figure work; exact phase versions are in [environments.json](environments.json). No Conda environment or dependency was modified. [manifest.json](manifest.json) pins inputs, baseline metrics and reusable script/specification hashes.

Poster-ready figures, all four also in [poster_figures.pdf](figures/poster_figures.pdf):

- [V1 → V2 → V3 spatial progression](figures/spatial_progression.png)
- [Identical wide-grid heatmaps](figures/wide_coverage_comparison.png)
- [Minimum separation distribution and close-pair locations](figures/minimum_separation.png)
- [Relative layouts and all combined orderings](figures/relative_layouts_and_orderings.png)

See [recommendations.md](recommendations.md) for decisions before training and final evaluation. Existing V1/V2 reports, official specifications and unfinished V2 evaluation analysis remain untouched. Nothing has been committed, pushed or merged.
