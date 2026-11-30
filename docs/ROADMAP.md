# Roadmap and implementation status

## Implemented in the current repository
- [x] Local Streamlit dashboard and project storage
- [x] Structured scene-script generation through local Ollama
- [x] Offline narration through Piper
- [x] Optional ComfyUI API workflow integration for per-scene still images
- [x] Per-scene artwork import when using an external image tool
- [x] FFmpeg scene assembly with pan/zoom and title-card fallbacks
- [x] SRT subtitle sidecar generation
- [x] Optional user-triggered YouTube upload with Google OAuth
- [x] Daily local processing of projects explicitly placed in the queue
- [x] Windows setup scripts and basic automated tests

## Still required for a truly hands-off studio
- [ ] Autonomous topic discovery and reliable source-backed web research
- [ ] Automatic licensed music selection and mixing
- [ ] Advanced scene timing aligned to spoken narration
- [ ] Robust resumable job database, retries, alerts and crash recovery
- [ ] Character consistency controls and reusable character reference library
- [ ] Full end-to-end testing on the target Windows PC
- [ ] YouTube scheduled publishing workflow with channel-specific checks

## Safety and operating limits
The local PC must be powered on and the Studio running for scheduled jobs. The daily queue worker creates a draft render for review; it does not auto-publish. Local model output can be inaccurate: independently verify every claim and use properly licensed assets. ComfyUI needs its own installed model and API-format workflow. YouTube API quota and platform requirements still apply.
