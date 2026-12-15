"""
Run on YOUR computer once per YouTube channel:
    pip install google-auth-oauthlib
    python tools/get_youtube_token.py client_secret.json

A browser opens. Sign in and PICK THE CHANNEL you want this token for.
Copy the printed refresh token into the GitHub secret YT_1_REFRESH_TOKEN
(or YT_2_REFRESH_TOKEN for the second channel).
"""
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    sys.argv[1] if len(sys.argv) > 1 else "client_secret.json",
    scopes=["https://www.googleapis.com/auth/youtube.upload"],
)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_CLIENT_ID     =", creds.client_id)
print("YT_CLIENT_SECRET =", creds.client_secret)
print("REFRESH TOKEN    =", creds.refresh_token)
