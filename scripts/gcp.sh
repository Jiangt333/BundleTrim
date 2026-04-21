#!/bin/bash
# gcp - git add + commit + push
# Usage:
#   gcp "commit message"          # 手动指定 message
#   gcp                            # 自动从 diff --stat 生成 message
set -e
cd /home/jiangt/Agent-Slicer

git add .

if [ -n "$1" ]; then
    MSG="$1"
else
    # 自动生成: 类型: N files changed, +X/-Y in dir/
    STATS=$(git diff --cached --shortstat)
    PY_STATS=$(git diff --cached --stat -- '*.py' | tail -1)
    BRANCH=$(git branch --show-current)
    MSG="update: ${PY_STATS:-$STATS} on $BRANCH"
fi

git commit -m "$MSG"
git push origin "$(git branch --show-current)"
echo "Done: $MSG"
