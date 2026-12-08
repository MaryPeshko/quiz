#!/usr/bin/env sh

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_DIR=$(dirname -- "$SCRIPT_DIR")
CSV_FILE="$PROJECT_DIR/data/leaderboard.csv"

printf 'nickname,total_score,finished_at_utc\n' > "$CSV_FILE"

echo "Cleared $CSV_FILE"