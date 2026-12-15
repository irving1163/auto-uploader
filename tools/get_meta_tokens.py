"""
Turns a short-lived Facebook user token into NON-EXPIRING Page tokens, and finds
the Instagram account linked to each Page.

Run on your computer:
    pip install requests
    python tools/get_meta_tokens.py APP_ID APP_SECRET SHORT_LIVED_USER_TOKEN

Get SHORT_LIVED_USER_TOKEN from developers.facebook.com/tools/explorer with your app
selected and these permissions ticked: pages_show_list, pages_read_engagement,
pages_manage_posts, instagram_basic, instagram_content_publish, business_management.
"""
import sys

import requests

GRAPH = "https://graph.facebook.com/v23.0"
app_id, app_secret, short_token = sys.argv[1:4]

long_user = requests.get(f"{GRAPH}/oauth/access_token", params={
    "grant_type": "fb_exchange_token",
    "client_id": app_id,
    "client_secret": app_secret,
    "fb_exchange_token": short_token,
}).json()
if "access_token" not in long_user:
    sys.exit(f"Token exchange failed: {long_user}")

pages = requests.get(f"{GRAPH}/me/accounts", params={
    "fields": "id,name,access_token,instagram_business_account{id,username}",
    "access_token": long_user["access_token"],
}).json()

for p in pages.get("data", []):
    ig = p.get("instagram_business_account") or {}
    print(f"\n=== Facebook Page: {p['name']} ===")
    print(f"FB_n_PAGE_ID    = {p['id']}")
    print(f"FB_n_PAGE_TOKEN = {p['access_token']}")
    if ig:
        print(f"Instagram @{ig.get('username')} linked to this Page:")
        print(f"IG_n_USER_ID    = {ig['id']}")
        print(f"IG_n_TOKEN      = {p['access_token']}   (same Page token)")
    else:
        print("No Instagram Professional account linked to this Page.")
print("\nReplace n with 1 or 2 to match the brand when you add GitHub secrets.")
