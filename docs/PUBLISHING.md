# YouTube publishing

Publishing is disabled by default and is a user-triggered action.

1. Create a Google Cloud project and enable YouTube Data API v3.
2. Configure OAuth consent and create a desktop-app OAuth client.
3. Download the client secrets JSON to your PC. Never commit it.
4. In local config, set `youtube.enabled: true` and the local secrets file path.
5. The first upload opens Google's consent flow. A token is stored beside the secrets file; keep both private.
6. Review video, title, description, tags, audience settings and visibility before uploading.

YouTube API quota applies. Scheduled publishing and public upload eligibility are controlled by Google/YouTube and cannot be bypassed.
