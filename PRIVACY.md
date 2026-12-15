# Privacy Policy — auto-uploader

_Last updated: 15 December 2026_

**auto-uploader** is a private, internal tool operated by its owner (GitHub user irving1163).
It uploads videos to the owner's own social media accounts. It has no other users and no
public-facing interface.

## Use of YouTube API Services

auto-uploader uses **YouTube API Services** (the YouTube Data API v3) to upload videos to the
owner's own YouTube channels. It uses only the `youtube.upload` permission scope.

By using auto-uploader, you agree to be bound by the
**YouTube Terms of Service**: https://www.youtube.com/t/terms

Google's handling of data is described in the
**Google Privacy Policy**: http://www.google.com/policies/privacy

## What data is accessed, collected and stored

- **Accessed:** authorization to upload videos to the owner's own YouTube channels.
  No other YouTube data (such as viewer, comment, analytics or subscriber data) is accessed.
- **Stored:** OAuth refresh tokens for the owner's channels, kept only as encrypted
  GitHub Actions secrets. The video ID returned after each upload is written to the
  workflow log.
- **Not collected:** no personal information about any other person is collected,
  stored, shared, sold or used for advertising.

## Sharing

No data obtained through YouTube API Services is shared with any third party.

## Cookies and device information

auto-uploader does not use cookies and does not store or read information on any user's device.

## Revoking access

Access can be revoked at any time from the Google security settings page:
https://security.google.com/settings/security/permissions
Revoking access stops all uploads. The stored tokens are then deleted from GitHub.

## Data deletion

Stored tokens are deleted when access is revoked or when the tool is no longer used,
and in any case within 7 days of a deletion request.

## Contact

Questions about this policy: open an issue at https://github.com/irving1163/auto-uploader/issues
