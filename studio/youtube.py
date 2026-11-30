from pathlib import Path

def upload_video(cfg, video_path, title, description, tags=None, category_id="27", publish_at=None):
    """Upload a reviewed video only after the user explicitly invokes this function."""
    yt = cfg.get("youtube", {})
    if not yt.get("enabled", False):
        raise RuntimeError("YouTube upload is disabled in local settings.")
    secrets = yt.get("client_secrets_file", "")
    if not secrets or not Path(secrets).is_file():
        raise RuntimeError("Configure a local Google OAuth client secrets JSON file.")
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise RuntimeError("Install the Google API packages from requirements.txt.") from exc
    from google.oauth2.credentials import Credentials
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    token = Path(secrets).parent / "youtube_token.json"
    creds = Credentials.from_authorized_user_file(str(token), scopes) if token.exists() else None
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(secrets, scopes)
        creds = flow.run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    service = build("youtube", "v3", credentials=creds)
    status = {"privacyStatus": yt.get("privacy_status", "private"), "selfDeclaredMadeForKids": False}
    if publish_at:
        status = {"privacyStatus": "private", "publishAt": publish_at, "selfDeclaredMadeForKids": False}
    body = {"snippet": {"title": title[:100], "description": description[:5000],
                        "tags": (tags or [])[:500], "categoryId": str(category_id)}, "status": status}
    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True, mimetype="video/*")
    response = service.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    return response.get("id")
