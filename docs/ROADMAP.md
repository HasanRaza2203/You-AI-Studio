# Roadmap and implementation status

## Implemented in repository
- [x] Local Streamlit dashboard and project library
- [x] Windows one-click installer and launcher
- [x] Local Ollama script generation
- [x] User-supplied narration preserved and split into scenes
- [x] Recurring-character description notes carried into scene prompts
- [x] Offline Hindi and English Piper narration
- [x] One-click script → voice → video draft
- [x] Landscape 16:9 and vertical 9:16 output
- [x] Per-scene image upload and optional ComfyUI API integration
- [x] FFmpeg video assembly with pan/zoom and title-card fallback
- [x] Optional user-supplied background music mixing
- [x] SRT subtitle sidecars aligned to narration duration
- [x] Daily local queue for projects explicitly queued by the owner, oldest-first with configurable daily limit
- [x] Optional user-triggered YouTube upload after OAuth authorization
- [x] Opt-in automatic YouTube upload for queued projects
- [x] Unit tests, Windows/Ubuntu CI, and installer runtime smoke-test script

## Still not implemented
- [ ] Automatic topic discovery and live source-backed research
- [ ] Automatic factual verification and citation tracking
- [ ] Robust resumable multi-hour script generation in chapters
- [ ] AI-generated scene images installed/configured automatically
- [ ] Guaranteed character identity consistency across generated images
- [ ] Automatic licensed music sourcing
- [ ] Robust resumable render jobs, retries, notifications and crash recovery
- [x] Windows Startup-folder shortcut to launch the local scheduler at sign-in
- [ ] End-to-end test on the owner's actual PC

## Operating constraints
The target PC has 8 GB RAM and a GTX 1650 4 GB. The current build creates video from still images/title cards with simple motion; it is not unlimited generative text-to-video. The local scheduler only processes projects the owner queues, and the PC must be awake with Studio running. Automatic YouTube upload is disabled by default and requires the user's Google OAuth desktop client, one-time authorization and explicit opt-in. YouTube API quota and platform controls still apply. Local model output may contain factual errors; review it before public release.
