from pathlib import Path


def upload_video(cfg, video_path, title, description, tags=None, category_id="27", publish_at=None):
    """Upload a reviewed video only after the user explicitly invokes this function."""
    settings = cfg.get("youtube", {})
    if not settings.get("enabled", False):
        raise RuntimeError("YouTube upload is disabled in local settings.")
    secrets = settings.get("client_secrets_file", "")
    if not secrets or not Path(secrets).is_file():
        raise RuntimeError("Configure a local Google OAuth client secrets JSON file.")
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
    except ImportError as exc:
        raise RuntimeError("Install the Google API packages from requirements.txt.") from exc

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    workspace = Path(video_path).resolve().parents[1]
    token_dir = workspace / "secrets"
    token_dir.mkdir(parents=True, exist_ok=True)
    token_file = token_dir / "youtube_token.json"
    credentials = Credentials.from_authorized_user_file(str(token_file), scopes) if token_file.exists() else None

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    elif not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(secrets, scopes)
        credentials = flow.run_local_server(port=0)

    token_file.write_text(credentials.to_json(), encoding="utf-8")
    service = build("youtube", "v3", credentials=credentials)
    status = {"privacyStatus": settings.get("privacy_status", "private")}
    if publish_at:
        status = {"privacyStatus": "private", "publishAt": publish_at}
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": (tags or [])[:500],
            "categoryId": str(category_id),
        },
        "status": status,
    }
    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/*")
    response = service.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    return response.get("id")
