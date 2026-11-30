# Roadmap and implementation status

## Implemented in repository
- [x] Local Streamlit dashboard and project library
- [x] Windows one-click installer and launcher
- [x] Local Ollama script generation
- [x] Offline Hindi and English Piper narration
- [x] One-click script → voice → video draft
- [x] Scene image upload
- [x] Optional ComfyUI API workflow integration for still images
- [x] FFmpeg video assembly with pan/zoom and title-card fallback
- [x] SRT subtitles scaled to narration duration
- [x] Daily local queue for projects explicitly queued by the owner
- [x] Optional user-triggered YouTube upload after review
- [x] Unit tests and Windows/Ubuntu GitHub Actions checks

## Not implemented yet
- [ ] Automatic topic discovery and reliable source-backed web research
- [ ] Automated factual verification and citation tracking
- [ ] Long-documentary script generation in resumable chapters
- [ ] Automatic licensed music selection and audio mixing
- [ ] Consistent character reference library and character-preserving image generation
- [ ] Robust resumable jobs, retries, alerts and crash recovery
- [ ] Windows startup service for unattended daily processing
- [ ] End-to-end test on the owner's actual PC

## Operating constraints
The target PC has 8 GB RAM and a GTX 1650 4 GB. This version creates video from still images/title cards with simple motion; it is not unlimited generative text-to-video. The PC must be awake and Studio running for its daily queue. Scheduled work creates a draft for human review and never silently publishes. Model output may contain errors; verify claims and media rights.
