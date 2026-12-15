# Auto-uploader

**[Privacy Policy](PRIVACY.md)** · **[Terms of Service](TERMS.md)**

> This tool uses **YouTube API Services**. By using it you agree to the
> [YouTube Terms of Service](https://www.youtube.com/t/terms). See also the
> [Google Privacy Policy](http://www.google.com/policies/privacy).

Posts each video to **YouTube, Instagram Reels, Facebook Reels and TikTok** for one brand
(brand 1 or brand 2) after you approve it.

## How it works

1. **Claude** (a scheduled task) makes the video and pushes it to a new branch named
   `post/<date>-<topic>`, holding `post/video.mp4` and `post/post.json` (see `tools/queue_post.sh`).
2. That starts the **Publish** workflow, which **waits for your approval**. You get a GitHub
   notification. Open the branch, watch `post/video.mp4`, then go to Actions → the waiting run → **Approve**.
3. The workflow uploads the video to all 4 platforms for that brand. If everything worked, the
   branch is deleted. If a platform failed, the results are saved on the branch. Run the workflow
   by hand with that branch name and only the failed platforms are retried.

## One-time setup (do this in order)

### 1. Repo
- Push these files to your GitHub repo.
- **Settings → Environments → New environment** named `production` → tick **Required reviewers** →
  add yourself. *(For a private repo this needs GitHub Pro, which is free with the
  GitHub Student Developer Pack. Public repos get it for free. Secrets stay hidden in both.)*

### 2. Videos must be vertical
Use **9:16 (1080×1920) MP4, H.264 + AAC**, 3–90 seconds. That shape works on all four platforms.

### 3. YouTube (both channels)
1. Go to console.cloud.google.com → new project → enable **YouTube Data API v3**.
2. OAuth consent screen → External → add yourself as a test user.
3. Credentials → Create OAuth client ID → **Desktop app** → download as `client_secret.json`.
4. Run `python tools/get_youtube_token.py client_secret.json` once per channel. Pick the right
   channel when you sign in.
5. Secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_1_REFRESH_TOKEN`, `YT_2_REFRESH_TOKEN`.
6. Publish the consent screen ("In production"). While it's in Testing, refresh tokens expire
   after 7 days.
7. Apply for the **YouTube API audit** (YouTube API Services Audit and Quota Extension form).
   Until it passes, **uploads are locked private**. Leave `youtube` in `disabled_platforms`
   in `config.json` until then if you don't want private copies.

### 4. Instagram + Facebook (both pages)
1. Switch both Instagram accounts to **Professional** (Creator or Business) and link each one to its
   Facebook Page.
2. developers.facebook.com → Create app → **Business** type. Add the products
   *Facebook Login for Business* and *Instagram*.
3. In Graph API Explorer, pick your app, tick the permissions listed in `tools/get_meta_tokens.py`,
   and generate a token.
4. Run `python tools/get_meta_tokens.py APP_ID APP_SECRET THAT_TOKEN`.
5. Secrets for each brand n: `FB_n_PAGE_ID`, `FB_n_PAGE_TOKEN`, `IG_n_USER_ID`, `IG_n_TOKEN`.

Because you own the accounts and are an admin of the app, this works without Meta App Review.

### 5. TikTok (both accounts)
1. developers.tiktok.com → create app → add **Login Kit** + **Content Posting API** (turn on
   **Direct Post**). Add a redirect URI, e.g. `https://YOURNAME.github.io/auto-uploader/`.
2. Run `python tools/get_tiktok_token.py CLIENT_KEY CLIENT_SECRET REDIRECT_URI` once per account.
3. Secrets: `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TT_1_REFRESH_TOKEN`, `TT_2_REFRESH_TOKEN`.
4. **Until TikTok audits your app**, posts are private ("only me"), and the TikTok accounts must be
   set to private when posting. Submit the app for audit. When it passes, set
   `"tiktok_privacy": "PUBLIC_TO_EVERYONE"` in `config.json`.

## Turning platforms on and off
Edit `config.json` → `disabled_platforms`, e.g. `["youtube", "tiktok"]` while you wait for audits.

## Retrying
Actions → **Publish video everywhere** → Run workflow → enter the post branch name.
Platforms that already succeeded are skipped.
