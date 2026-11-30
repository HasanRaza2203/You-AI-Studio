# YouTube publishing

Publishing is disabled by default and is a user-triggered action.

1. Create a Google Cloud project and enable YouTube Data API v3.
2. Configure OAuth consent and create a desktop-app OAuth client.
3. Download the client secrets JSON to your PC. Never commit it.
4. In local Studio Settings, enable YouTube upload and set the local secrets JSON path.
5. The first upload opens Google's consent flow. The refreshable OAuth token is stored under the local workspace `secrets/youtube_token.json`; keep it private and do not share it.
6. Review the full video, title, description, audience settings, visibility and media rights before uploading.

YouTube API quota applies. YouTube may require additional verification or impose upload restrictions on new API projects. These platform controls cannot be bypassed. Uploading is never part of the automatic daily queue.
