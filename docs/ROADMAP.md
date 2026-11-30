# Roadmap and implementation status

## Implemented in the current repository
- [x] Local Streamlit dashboard and project storage
- [x] Structured scene-script generation through local Ollama
- [x] Offline narration through installed Piper
- [x] Per-scene artwork import and storage
- [x] FFmpeg scene assembly with pan/zoom and fallback title cards
- [x] SRT subtitle sidecar generation
- [x] Optional user-triggered YouTube upload with Google OAuth
- [x] Daily local processing of projects explicitly placed in the queue
- [x] Windows setup scripts and GitHub Actions syntax checks

## Still required for a truly hands-off studio
- [ ] Autonomous topic discovery and reliable source-backed web research
- [ ] Automatic image generation workflow integration (e.g. ComfyUI workflow templates)
- [ ] Automatic licensed music selection and mixing
- [ ] Advanced scene timing aligned to spoken narration
- [ ] Robust resumable job database, retries, alerts and crash recovery
- [ ] Full end-to-end testing on the target Windows PC
- [ ] Optional YouTube scheduling after owner review and channel-specific checks

## Safety and operating limits
The local PC must be powered on, connected as needed, and running the Studio for scheduled jobs. The daily queue worker creates a draft render for review; it does not automatically publish. Local model output can be inaccurate: independently verify every claim and use properly licensed assets. YouTube API quota and platform requirements still apply.
