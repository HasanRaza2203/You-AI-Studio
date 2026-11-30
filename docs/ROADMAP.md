# Roadmap

## Milestone 1 — Local foundation
- [x] Streamlit dashboard
- [x] Documentary project creation and local project metadata
- [x] Ollama script-generation adapter
- [x] Piper offline narration adapter
- [x] FFmpeg audio/video render scaffold
- [x] Windows setup and launch scripts
- [ ] Run on target Windows PC and validate exact installed dependencies

## Milestone 2 — Real scene production
- [ ] Parse scripts into structured scene records
- [ ] Add per-scene visual prompts and image asset management
- [ ] Add optional ComfyUI generation with queue/status polling
- [ ] Assemble scene visuals, narration, subtitles and transitions
- [ ] Add soundtrack controls and loudness normalization

## Milestone 3 — Research and quality
- [ ] Source-backed research workflow and citations in project files
- [ ] Fact-check checklist and human approval gate
- [ ] Thumbnail generation and metadata templates
- [ ] Resume/retry failed production jobs and detailed logs

## Milestone 4 — Publishing automation
- [ ] Google OAuth setup wizard
- [ ] YouTube upload queue, privacy selection and scheduled publishing
- [ ] Upload status, quota/error handling and audit log
- [ ] Explicit owner approval before first public upload

## Operating constraints
The local machine must be powered on for local inference, rendering and local scheduling. The app must not fabricate facts, bypass platform quotas, or publish unreviewed content automatically.
