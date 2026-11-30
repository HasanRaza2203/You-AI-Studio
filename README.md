# You-AI-Studio

A local-first Windows application for producing documentary and business-story videos with open-source/local AI tools. A strict zero-cost cloud deployment plan is now documented separately; it is not yet deployed.

## Included in this build

- Streamlit production dashboard and project library
- Scene-structured script generation through a local Ollama model
- Offline narration through Piper
- Optional ComfyUI image generation using a user-provided API workflow
- Per-scene image import when ComfyUI is not configured
- FFmpeg scene assembly with pan/zoom, title-card fallbacks and SRT subtitles
- Daily processing queue for projects the owner explicitly queues
- Optional, user-triggered YouTube upload using Google OAuth
- Windows setup/start scripts and basic automated tests

## Important limitations

This is not a cloud render farm and cannot bypass hardware, model, copyright, YouTube quota or platform limits. Long videos can be assembled scene by scene, but generation speed depends on the local PC. The current daily worker processes projects already placed in the queue; it does not autonomously discover topics or perform source-backed web research. Scheduled processing creates a draft render for human review and does not auto-publish. Image generation requires the user to install ComfyUI, download a compatible model and configure an API-format workflow. YouTube upload requires the user's Google OAuth client and remains disabled by default.

## Zero-cost cloud plan

See [Zero-cost cloud deployment plan](docs/CLOUD_DEPLOYMENT_ZERO_COST.md). It proposes Cloudflare Workers + D1 for the lightweight control plane and GitHub Actions for bounded CPU jobs. It is an architecture plan only: no Cloudflare account is connected and no cloud deployment is active. Free quotas do not provide an always-on GPU or unlimited video rendering.

## Windows quick start

1. Install Python 3.11+, FFmpeg and Ollama.
2. Install Piper and download a compatible voice model.
3. Pull a local model, e.g. `ollama pull qwen2.5:3b`.
4. Clone this repository.
5. Run `scripts\\setup_windows.bat`.
6. Run `scripts\\start_windows.bat`.
7. Set your Piper model path in Settings and create a project.

Default data workspace: `F:\\YouTubeAIStudio`. Change it in Settings if needed.

## Documentation

- [Zero-cost cloud deployment plan](docs/CLOUD_DEPLOYMENT_ZERO_COST.md)
- [Windows installation](docs/INSTALLATION.md)
- [ComfyUI image generation](docs/COMFYUI.md)
- [YouTube publishing](docs/PUBLISHING.md)
- [Development roadmap and limitations](docs/ROADMAP.md)

## Safety

Verify facts, names, dates, financial figures and quotations before publishing. Use only media, music and voices you have rights to use. Keep OAuth credentials and tokens out of Git. The local computer must be on and the app running for local scheduled jobs.
