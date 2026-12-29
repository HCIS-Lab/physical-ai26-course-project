# Additional Cup Stacking Demonstrations

## Method
Collected demonstrations in Isaac Lab on Glows.ai using the v10b scripted teacher, with nominal stacking and three recovery scenarios. Only successful demonstrations were exported.

| Scenario | Seed | Attempts | Saved episodes |
|---|---:|---:|---:|
| Normal | 6225 | 100 | 89 |
| Miss pilot | 6226 | 8 | 7 |
| Miss recovery | 6227 | 50 | 40 |
| Slip recovery | 6228 | 50 | 40 |
| Placement recovery | 6229 | 50 | 38 |
| Total | | 258 | 214 |

## Dataset
The 214 additional demonstrations (140,831 frames) were merged with the team's V11 dataset (417 episodes), resulting in 631 episodes and 445,557 frames at 60 FPS.

- Dataset: https://huggingface.co/datasets/kenpai/cup-stacking-v12
- Dataset revision: 042928520958ebddfd5e0a900503bb48efb500f7
- Source V11 revision: dc9b1862b09d2f54183c4f7cb75a82136256ab6f
- Merge provenance: [merge_manifest.json](merge_manifest.json)

This is a separate dataset from the team's other V12 experiment.

## Verification
- All three team_v1 coverage checks passed.
- Numeric audit (assisted by ChatGPT): no missing or non-finite numeric values, no exact duplicate action/state trajectories, and consistent episode/frame indices across the merged dataset.
- The 214 additional episodes ended with a median horizontal cup-center distance of 6.6 mm and a maximum of 22.5 mm.
- Front-camera frames from four sampled episodes showed stacked cups near the end.

These checks support dataset usability but do not establish improved policy success rates. The next step is a controlled comparison with V11 using identical training and evaluation settings.
