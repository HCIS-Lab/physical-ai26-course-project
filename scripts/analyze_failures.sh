#!/usr/bin/env bash
# Coverage check of the V11 training set and failure analysis of rollout logs.
#
# Run from the repository root in the general environment (make install-gen):
#   bash scripts/analyze_failures.sh outputs/rollout/act-cup-stacking-v11-*.jsonl
#
# Only meta/ and data/ (Parquet) of V11 are downloaded: ingest never reads the videos.
# Specs: team_v1 (2x2 pose grid, lighting, object references) plus team_v2/object_pose_fine.ttl,
# a 4x4 grid over the same areas (5 cm cells) that locates failures more precisely.
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: bash scripts/analyze_failures.sh <rollout.jsonl>..." >&2
  exit 1
fi

DATASET=DanielDo211/cup-stacking-v11-full
REVISION=dc9b1862b09d2f54183c4f7cb75a82136256ab6f
ROOT="datasets/$DATASET"
STORE="stores/${DATASET##*/}"
SPECS=(
  specs/team_v1/object_pose.ttl
  specs/team_v1/image_augmentation.ttl
  specs/team_v1/object_property.ttl
  specs/team_v2/object_pose_fine.ttl
)

py() { if [[ "${VIRTUAL_ENV:-}" == *".venv"* ]]; then python "$@"; else uv run python "$@"; fi; }
hf_cli() { if command -v hf >/dev/null; then hf "$@"; else uv run hf "$@"; fi; }

if [ ! -f "$ROOT/meta/info.json" ]; then
  hf_cli download "$DATASET" --repo-type dataset --revision "$REVISION" \
    --include "meta/*" "data/*" --local-dir "$ROOT"
fi

mkdir -p results
py scripts/store.py ingest --dataset "$ROOT"
py scripts/store.py verify --store "$STORE" --spec "${SPECS[@]}" --format text | tee results/v11_verify.txt

for log in "$@"; do
  name=$(basename "$log" .jsonl)
  py scripts/store.py compare --store "$STORE" --spec "${SPECS[@]}" --rollout-log "$log" \
    --format text | tee "results/compare_${name}.txt"
done

# Keep the figures with the results: the next verify replaces the store's figures folder.
mkdir -p results/figures
cp -r "$STORE/figures/." results/figures/
py scripts/summarize_rollouts.py --markdown "$@" | tee results/summary.md
echo "Results in results/ (verify report, one compare report per log, figures, summary.md)"
