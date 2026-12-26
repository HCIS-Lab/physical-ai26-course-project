#!/usr/bin/env bash
# Free disk space in outputs/train: keep each experiment's final checkpoint (the one checkpoints/last points to),
# delete every intermediate checkpoint and the empty crashed E7 folder.
#   bash outputs/cleanup_checkpoints.sh                       list what would be deleted, delete nothing
#   bash outputs/cleanup_checkpoints.sh --yes                 delete intermediate checkpoints (~303 GB)
#   bash outputs/cleanup_checkpoints.sh --yes --drop-state    also delete the final checkpoints' training_state
#                                                             (optimizer state, ~32 GB): training can no longer be
#                                                             resumed, rollouts and uploads are unaffected
# The final pretrained_model folders (~23 GB, what rollout.py and an HF upload use) are never touched.
cd "$(dirname "$0")/train" || exit 1  # outputs/train (this script lives in outputs/)
yes=0; state=0
for a in "$@"; do
  case $a in --yes) yes=1 ;; --drop-state) state=1 ;; *) echo "unknown option $a"; exit 1 ;; esac
done
targets=()
for d in */; do
  d=${d%/}
  if [ ! -L "$d/checkpoints/last" ]; then
    [[ $d == *_crashed_* ]] && targets+=("$d")
    continue
  fi
  last=$(readlink "$d/checkpoints/last")
  [ -d "$d/checkpoints/$last/pretrained_model" ] || { echo "skip $d: final checkpoint $last has no pretrained_model"; continue; }
  for c in $(ls "$d/checkpoints"); do
    [ "$c" = last ] || [ "$c" = "$last" ] || targets+=("$d/checkpoints/$c")
  done
  [ $state = 1 ] && [ -d "$d/checkpoints/$last/training_state" ] && targets+=("$d/checkpoints/$last/training_state")
done
[ ${#targets[@]} -eq 0 ] && { echo "nothing to delete"; exit 0; }
du -sh "${targets[@]}"
echo "total: $(du -sch "${targets[@]}" | tail -1 | cut -f1) in ${#targets[@]} folders"
if [ $yes = 1 ]; then
  rm -rf -- "${targets[@]}"
  echo "deleted. outputs/train is now $(du -sh . | cut -f1)"
else
  echo "dry run: nothing deleted (add --yes to delete)"
fi
