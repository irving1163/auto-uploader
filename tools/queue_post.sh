#!/usr/bin/env bash
# Queue a video for posting by pushing it to its own post/... branch.
# Run from inside a clone of the repo:
#   tools/queue_post.sh /path/to/video.mp4 /path/to/post.json
# post.json example:
#   {"brand": "1", "title": "...", "description": "...", "caption": "...", "tags": ["history"]}
set -euo pipefail
video=$(realpath "$1"); post=$(realpath "$2")
title=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["title"])' "$post")
slug=$(echo "$title" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//;s/-$//' | cut -c1-50)
branch="post/$(date -u +%Y-%m-%d)-$slug"

git fetch -q --depth 1 origin main
git checkout -q -B "$branch" origin/main
mkdir -p post
cp "$video" post/video.mp4
cp "$post" post/post.json
git add post/video.mp4 post/post.json
git -c user.name="${GIT_NAME:-Claude}" -c user.email="${GIT_EMAIL:-noreply@anthropic.com}" \
  commit -qm "Queue: $title"
git -c push.negotiate=true push -q origin "HEAD:refs/heads/$branch"
git checkout -q --detach origin/main
echo "Queued on branch: $branch"
