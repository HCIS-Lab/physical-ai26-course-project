# YZU Physical AI — Cup Stacking

In the Robot Learning from Evaluation Feedback course project, we train a simulated robot to stack the blue cup on the pink cup. The robot learns from recorded examples of successful stacks. We then test it on new attempts and use the failures to decide what to improve. For example, if it often misses cups near the edge of the workspace, we can collect more examples there and test whether the next model handles those cases better.

**Deadlines (Taiwan time)**

- Internal deadline — 28 December 2026, 13:00
- Official deadline — 4 January 2027, 13:00

## Start here

| Resource | Use it to |
| --- | --- |
| [Getting started](docs/getting_started.md) | Set up the machine and learn the course framework |
| [Workflow](WORKFLOW.md) | Collect, verify, share, train, and evaluate |
| [Datasets and checkpoints](docs/cup_artifacts.md) | Choose a dataset, download either V11 policy and run the evaluation |
| [Performance tracker](PERFORMANCE_TRACKING.md) | Find results, claim upcoming runs, and record contributions |

## Work as a team

Claim a task in the team plan and pair up where possible. You can start with one part of the project, such as checking a dataset or evaluating an existing checkpoint (a saved copy of a trained policy). Check the tracker for available work and coordinate GPU time before running long jobs.

Each stage gives the next teammate something to use. For example, a collector shares the verified dataset and its exact version so the trainer can download the same data. The trainer shares a checkpoint so the evaluator can test the model without retraining it.

| Work | Hand off |
| --- | --- |
| Collect and verify | Dataset ID and Hugging Face revision, collector, seeds, episode count, and coverage report |
| Train | Training run ID, trainer, dataset revision, command, loss curve, and checkpoint |
| Evaluate and diagnose | Evaluation ID, evaluator, checkpoint, rollout settings, JSONL, failure analysis, and next test |
| Write the report | Figures, reproduction details, resource links, and individual contributions |

Add the artifact links and the relevant dataset, training, or evaluation ID to the tracker when you finish. Include failed experiments so teammates can see what has already been tried.

### Git workflow

Clone the team fork and create a persistent personal branch. If your branch already exists on the fork, run `git fetch origin` and `git switch --track origin/dev/your-name` in place of the last two lines. If it exists locally, use `git switch dev/your-name`.

```bash
git clone https://github.com/ngocdung211/YZU-physical-ai26-course-project.git
cd YZU-physical-ai26-course-project
git remote add upstream https://github.com/HCIS-Lab/physical-ai26-course-project.git
git switch -c dev/your-name
git push -u origin dev/your-name
```

Before working, switch to your branch and commit or stash any pending changes. Sync it with the fork.

```bash
git fetch origin
git merge origin/dev/your-name
git merge origin/main
```

Commit and push your own changes to `origin/dev/your-name`. On GitHub, open a pull request (PR) in the team fork with `main` as the base and your branch as the compare branch. Include what changed, how you checked it, and any experiment IDs. Request review, then sync your personal branch again after merging and push any new commits. Keep the branch for future work.

Coordinate course updates through a reviewed PR after `git fetch upstream`. Avoid upstream pushes and force-pushes to shared branches. Git history is used for individual grading.

## Proposed milestones

| Date (December 2026) | Target |
| --- | --- |
| 12–13 | Compare checkpoints and action horizons under matched settings |
| 18 | Pilot, collect, and evaluate a slower expert (v9) |
| 22 | Evaluate recovery after missed grasps (v10) |
| 24 | Finish evaluating the best checkpoint |
| 28 | Package the report and evidence |

Offline augmentation remains optional. The published V11 dataset combines routine and recovery demonstrations.

## Submission

One representative submits `YZU_cp.zip` to NTU COOL. Put `report.pdf` at the ZIP root and include `video.mp4` if required. The presentation requirement is pending.

- Write the report in English, up to 15 pages including references and appendices. List all class members on the cover and assign contribution percentages totaling 100%.
- Cover the task, collection methods and counts, training settings, coverage, rollout results, failures, improvements, contributions, and public resource links.
- Keep code, specs, configs, and lightweight docs in Git. Share datasets and checkpoints through Hugging Face and record their revisions and the code commit. Keep runtime outputs and credentials out of Git.

## License

MIT — see [LICENSE](LICENSE).
