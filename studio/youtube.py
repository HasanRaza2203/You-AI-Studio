from pathlib import Path


def _get_credentials(settings, workspace, allow_interactive=True):
    if not settings.get("enabled", False):
        raise RuntimeError("YouTube upload is disabled in local settings.")
    secrets = settings.get("client_secrets_file", "")
    if not secrets or not Path(secrets).is_file():
        raise RuntimeError("Configure a local Google OAuth client secrets JSON file.")
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
    except ImportError as exc:
        raise RuntimeError("Install the Google API packages from requirements.txt.") from exc

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    token_dir = Path(workspace) / "secrets"
    token_dir.mkdir(parents=True, exist_ok=True)
    token_file = token_dir / "youtube_token.json"
    credentials = Credentials.from_authorized_user_file(str(token_file), scopes) if token_file.exists() else None

    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
        except Exception:
            credentials = None
    if not credentials or not credentials.valid:
        if not allow_interactive:
            raise RuntimeError("YouTube authorization needs attention. Re-authorize it from Studio Settings.")
        flow = InstalledAppFlow.from_client_secrets_file(secrets, scopes)
        credentials = flow.run_local_server(port=0)
    token_file.write_text(credentials.to_json(), encoding="utf-8")
    return credentials


def authorize_youtube(cfg, workspace):
    """Run the one-time interactive Google OAuth consent flow."""
    credentials = _get_credentials(cfg.get("youtube", {}), workspace)
    return Path(workspace) / "secrets" / "youtube_token.json"


def upload_video(
    cfg, video_path, title, description, tags=None, category_id="27",
    publish_at=None, allow_interactive=True
):
    """Upload a reviewed video only after an explicit user action or opted-in queued workflow."""
    settings = cfg.get("youtube", {})
    workspace = Path(video_path).resolve().parents[1]
    credentials = _get_credentials(settings, workspace, allow_interactive=allow_interactive)
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise RuntimeError("Install the Google API packages from requirements.txt.") from exc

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
    media = MediaFileUpload(
        str(video_path),
        chunksize=8 * 1024 * 1024,
        resumable=True,
        mimetype="video/*",
    )
    response = service.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    ).execute()
    video_id = response.get("id")
    if not video_id:
        raise RuntimeError("YouTube did not return a video ID after upload.")
    return video_id
