"""
Run on your computer once per TikTok account:
    pip install requests
    python tools/get_tiktok_token.py CLIENT_KEY CLIENT_SECRET REDIRECT_URI

REDIRECT_URI must exactly match one registered in your TikTok app
(e.g. https://YOURNAME.github.io/auto-uploader/ - a 404 page there is fine).

1. Open the printed link, log in to the TikTok account you want, approve.
2. You land on the redirect page. Copy the WHOLE address from the address bar
   and paste it here.
3. Copy the refresh token into the GitHub secret TT_1_REFRESH_TOKEN (or TT_2_...).
   TikTok refresh tokens last about a year - re-run this then.
"""
import secrets
import sys
import urllib.parse

import requests

key, client_secret, redirect = sys.argv[1:4]
state = secrets.token_urlsafe(16)
url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
    "client_key": key,
    "scope": "user.info.basic,video.publish",
    "response_type": "code",
    "redirect_uri": redirect,
    "state": state,
})
print("Open this link:\n\n" + url + "\n")
pasted = input("Paste the full address you were sent to: ").strip()
q = urllib.parse.parse_qs(urllib.parse.urlparse(pasted).query)
if q.get("state", [""])[0] != state:
    sys.exit("State mismatch - start again.")

data = requests.post("https://open.tiktokapis.com/v2/oauth/token/", data={
    "client_key": key,
    "client_secret": client_secret,
    "code": q["code"][0],
    "grant_type": "authorization_code",
    "redirect_uri": redirect,
}, headers={"Content-Type": "application/x-www-form-urlencoded"}).json()

if "refresh_token" not in data:
    sys.exit(f"Failed: {data}")
print("\nREFRESH TOKEN =", data["refresh_token"])
