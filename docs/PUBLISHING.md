# YouTube publishing

Publishing is disabled by default. Manual uploads are user-triggered. Scheduled uploads are available only after explicit opt-in.

## One-time setup

1. Create a Google Cloud project and enable YouTube Data API v3.
2. Configure OAuth consent and create a desktop-app OAuth client.
3. Download the client secrets JSON to your PC. Never commit it.
4. In Studio Settings, enable YouTube upload and set the local secrets JSON path.
5. Click **Save settings and authorize YouTube**. Complete Google's consent flow in the browser.
6. The refreshable OAuth token is stored under the local workspace `secrets/youtube_token.json`; keep it private.

## Optional automatic uploads

1. Choose the default visibility (private, unlisted or public).
2. Enable **Automatically upload queued projects after rendering**.
3. Enable the daily local scheduler and set its time/timezone.
4. Queue projects in Production.

At the scheduled time, Studio renders each queued project and uploads it using the configured visibility. If authorization expires or upload fails, the rendered file remains available for review and the project is not marked uploaded. Automatic upload never discovers topics or creates projects by itself.

Review the full video, factual claims, audience settings and media rights before enabling unattended public uploads. YouTube API quota applies. YouTube may require additional verification or impose upload restrictions on new API projects. These platform controls cannot be bypassed.
