"""
Upload one video to YouTube, Instagram, Facebook and TikTok for one "brand"
(a brand = one YouTube channel + its matching IG, FB and TikTok accounts).

Usage (GitHub Actions runs this for you):
    python publish.py --video video.mp4 --post post.json --status status.json

- Reads every token from the SECRETS_JSON environment variable (all repo secrets).
- Writes status.json after each platform, so a re-run skips platforms that
  already succeeded and nothing gets posted twice.
"""
import argparse
import json
import os
import sys
import time

import requests

CONFIG = json.load(open(os.path.join(os.path.dirname(__file__), "config.json")))
GRAPH = f"https://graph.facebook.com/{CONFIG['graph_api_version']}"
SECRETS = json.loads(os.environ.get("SECRETS_JSON", "{}"))


def secret(name):
    value = SECRETS.get(name) or os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing GitHub secret: {name}")
    return value


def check(resp):
    if resp.status_code >= 400:
        raise RuntimeError(f"{resp.request.method} {resp.url.split('?')[0]} -> "
                           f"{resp.status_code}: {resp.text[:500]}")
    return resp.json() if resp.content else {}


# ---------------------------------------------------------------- YouTube
def post_youtube(prefix, video, post):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=secret(f"{prefix}_REFRESH_TOKEN"),
        client_id=secret("YT_CLIENT_ID"),
        client_secret=secret("YT_CLIENT_SECRET"),
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {
        "snippet": {
            "title": post["title"][:100],
            "description": post.get("description", post.get("caption", "")),
            "tags": post.get("tags", []),
            "categoryId": str(CONFIG["youtube_category_id"]),
        },
        "status": {
            "privacyStatus": CONFIG["youtube_privacy"],
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": CONFIG["youtube_contains_synthetic_media"],
        },
    }
    media = MediaFileUpload(video, mimetype="video/mp4", chunksize=-1, resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return {"id": response["id"], "url": f"https://youtu.be/{response['id']}"}


# -------------------------------------------------------------- Instagram
def post_instagram(prefix, video, post):
    token = secret(f"{prefix}_TOKEN")
    ig_id = secret(f"{prefix}_USER_ID")
    size = os.path.getsize(video)

    # 1) create a resumable Reels container
    container = check(requests.post(f"{GRAPH}/{ig_id}/media", data={
        "media_type": "REELS",
        "upload_type": "resumable",
        "caption": post.get("caption", post["title"]),
        "share_to_feed": "true",
        "access_token": token,
    }))
    cid = container["id"]

    # 2) upload the file bytes to Meta
    with open(video, "rb") as f:
        check(requests.post(
            f"https://rupload.facebook.com/ig-api-upload/{CONFIG['graph_api_version']}/{cid}",
            headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)},
            data=f,
        ))

    # 3) wait for Instagram to process it
    for _ in range(60):
        status = check(requests.get(f"{GRAPH}/{cid}",
                                    params={"fields": "status_code,status", "access_token": token}))
        if status.get("status_code") == "FINISHED":
            break
        if status.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {status}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timed out")

    # 4) publish
    published = check(requests.post(f"{GRAPH}/{ig_id}/media_publish",
                                     data={"creation_id": cid, "access_token": token}))
    return {"id": published["id"]}


# --------------------------------------------------------------- Facebook
def post_facebook(prefix, video, post):
    token = secret(f"{prefix}_PAGE_TOKEN")
    page_id = secret(f"{prefix}_PAGE_ID")
    size = os.path.getsize(video)

    start = check(requests.post(f"{GRAPH}/{page_id}/video_reels",
                                data={"upload_phase": "start", "access_token": token}))
    vid = start["video_id"]

    with open(video, "rb") as f:
        check(requests.post(
            f"https://rupload.facebook.com/video-upload/{CONFIG['graph_api_version']}/{vid}",
            headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)},
            data=f,
        ))

    check(requests.post(f"{GRAPH}/{page_id}/video_reels", data={
        "upload_phase": "finish",
        "video_id": vid,
        "video_state": "PUBLISHED",
        "description": post.get("caption", post["title"]),
        "access_token": token,
    }))
    return {"id": vid}


# ----------------------------------------------------------------- TikTok
TIKTOK = "https://open.tiktokapis.com/v2"


def tiktok_access_token(prefix):
    data = check(requests.post(f"{TIKTOK}/oauth/token/", data={
        "client_key": secret("TIKTOK_CLIENT_KEY"),
        "client_secret": secret("TIKTOK_CLIENT_SECRET"),
        "grant_type": "refresh_token",
        "refresh_token": secret(f"{prefix}_REFRESH_TOKEN"),
    }, headers={"Content-Type": "application/x-www-form-urlencoded"}))
    if "access_token" not in data:
        raise RuntimeError(f"TikTok token refresh failed: {data}")
    return data["access_token"]


def post_tiktok(prefix, video, post):
    token = tiktok_access_token(prefix)
    headers = {"Authorization": f"Bearer {token}",
               "Content-Type": "application/json; charset=UTF-8"}

    info = check(requests.post(f"{TIKTOK}/post/publish/creator_info/query/", headers=headers))["data"]
    privacy = CONFIG["tiktok_privacy"]
    if privacy not in info.get("privacy_level_options", []):
        raise RuntimeError(f"TikTok privacy {privacy} not allowed; options: "
                           f"{info.get('privacy_level_options')}")

    size = os.path.getsize(video)
    chunk = size if size <= 64 * 1024 * 1024 else 10 * 1024 * 1024
    chunks = max(1, size // chunk)

    init = check(requests.post(f"{TIKTOK}/post/publish/video/init/", headers=headers, json={
        "post_info": {
            "title": post.get("caption", post["title"])[:2200],
            "privacy_level": privacy,
            "disable_comment": False,
            "disable_duet": False,
            "disable_stitch": False,
            "is_aigc": CONFIG["tiktok_is_aigc"],
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": size,
            "chunk_size": chunk,
            "total_chunk_count": chunks,
        },
    }))["data"]

    with open(video, "rb") as f:
        for i in range(chunks):
            start = i * chunk
            end = size - 1 if i == chunks - 1 else start + chunk - 1  # last chunk takes the rest
            f.seek(start)
            body = f.read(end - start + 1)
            r = requests.put(init["upload_url"], data=body, headers={
                "Content-Type": "video/mp4",
                "Content-Length": str(len(body)),
                "Content-Range": f"bytes {start}-{end}/{size}",
            })
            if r.status_code not in (200, 201, 206):
                raise RuntimeError(f"TikTok upload chunk {i} -> {r.status_code}: {r.text[:300]}")

    pid = init["publish_id"]
    for _ in range(60):
        st = check(requests.post(f"{TIKTOK}/post/publish/status/fetch/", headers=headers,
                                 json={"publish_id": pid}))["data"]
        if st.get("status") == "PUBLISH_COMPLETE":
            return {"id": pid}
        if st.get("status") == "FAILED":
            raise RuntimeError(f"TikTok publish failed: {st}")
        time.sleep(10)
    return {"id": pid, "note": "still processing on TikTok"}


PLATFORMS = {
    "youtube": post_youtube,
    "instagram": post_instagram,
    "facebook": post_facebook,
    "tiktok": post_tiktok,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--post", required=True)
    ap.add_argument("--status", default="status.json")
    ap.add_argument("--only", help="comma list of platforms to try, e.g. youtube,instagram")
    args = ap.parse_args()

    post = json.load(open(args.post))
    brand = str(post["brand"])
    accounts = CONFIG["brands"][brand]
    status = json.load(open(args.status)) if os.path.exists(args.status) else {}
    only = set(args.only.split(",")) if args.only else None

    failures = 0
    for platform, prefix in accounts.items():
        if only and platform not in only:
            continue
        if not prefix or platform in CONFIG.get("disabled_platforms", []):
            print(f"- {platform}: skipped (disabled)")
            continue
        if status.get(platform, {}).get("ok"):
            print(f"- {platform}: already posted, skipping")
            continue
        try:
            result = PLATFORMS[platform](prefix, args.video, post)
            status[platform] = {"ok": True, **result}
            print(f"✓ {platform}: {result}")
        except Exception as e:  # keep going so one platform can't block the rest
            failures += 1
            status[platform] = {"ok": False, "error": str(e)[:800]}
            print(f"✗ {platform}: {e}")
        json.dump(status, open(args.status, "w"), indent=2)

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
