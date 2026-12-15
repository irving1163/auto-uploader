#!/usr/bin/env bash
# Queue a video for posting. Claude's scheduled task runs this; you can too.
#   tools/make_release.sh video.mp4 post.json
# post.json example:
#   {"brand": "1", "title": "...", "description": "...", "caption": "...", "tags": ["history"]}
set -euo pipefail
video="$1"; post="$2"
title=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["title"])' "$post")
slug=$(echo "$title" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//;s/-$//' | cut -c1-50)
tag="post-$(date -u +%Y-%m-%d)-$slug"
tmp=$(mktemp -d)
cp "$video" "$tmp/video.mp4"; cp "$post" "$tmp/post.json"
gh release create "$tag" "$tmp/video.mp4" "$tmp/post.json" \
  --title "$title" \
  --notes "Watch video.mp4 below, then approve the waiting run in the Actions tab to post it."
echo "Queued: $tag"
