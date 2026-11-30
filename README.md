# You-AI-Studio

A local-first Windows video-production studio built around the available PC: Intel i5-10500, 8 GB RAM and NVIDIA GTX 1650 4 GB VRAM.

## One-click Windows installation

1. Download the [latest project ZIP](https://github.com/HasanRaza2203/You-Ai-Studio/archive/refs/heads/main.zip) and extract it.
2. Open the extracted folder.
3. Double-click **INSTALL.bat** and wait for it to finish.
4. Double-click **START.bat** whenever you want to open the studio. The installer also adds a Windows Startup shortcut and enables the daily local queue (08:00 Asia/Kolkata, one queued project per day) so processing starts when you sign in; delete `You-AI-Studio.lnk` from your Startup folder to disable auto-start.

The installer configures Python 3.11, the app dependencies, Piper TTS, FFmpeg, Ollama, the compact `qwen2.5:1.5b` local language model, and Hindi + English Piper voices. It creates a private Python virtual environment and local configuration. It checks for existing Python/Ollama installations and reuses them when possible.

**Initial installation needs internet and several GB of free disk space.** Windows Package Manager (`winget`) is required only if Python 3.11 or Ollama needs to be installed. If winget is missing, install/update Microsoft's App Installer, then run INSTALL.bat again.

Project files and models are stored in `F:\\YouTubeAIStudio` when F: exists; otherwise they are stored in `%USERPROFILE%\\YouTubeAIStudio`. Source code and the Python environment stay in the extracted repository folder.

## Hardware-aware defaults

- Ollama model: Qwen 2.5 1.5B
- Piper: CPU offline narration, Hindi and English voices
- FFmpeg: 1080p, 24 fps, two encoding threads, ultrafast preset
- Scene images: import your own artwork or optionally connect a separately installed ComfyUI
- Default render: still-image pan/zoom and title-card fallback, not generative text-to-video

The 1.5B model is chosen to fit a low-memory PC. Generation and long renders will be slower than on a modern workstation. Keep other applications closed during longer jobs if Windows runs low on memory.

## Current features

- Streamlit local dashboard and project library
- Local topic-to-script generation in sequential sections up to the requested duration, with script checkpoints; or exact user-supplied narration split into scenes
- Recurring-character description notes carried into scene visual prompts
- Offline Hindi and English voiceover through Piper, synthesized in small resumable chunks for very long scripts
- Long-form rendering split into scene segments with saved checkpoints; interrupted renders reuse completed segments
- One-click script → voice → video draft workflow
- Landscape 16:9 long-form and vertical 9:16 Shorts/Reels output
- Per-scene image upload and optional ComfyUI API workflow
- FFmpeg MP4 rendering with slow pan/zoom and title-card fallback
- SRT subtitle generation aligned to the generated audio duration
- Optional user-supplied background music mixed under narration
- Local daily queue for projects explicitly queued by the owner, oldest-first with a configurable daily limit
- Optional user-triggered YouTube upload and opt-in scheduled uploads after one-time Google OAuth authorization

## Important limitations (no hidden claims)

- This is not unlimited AI text-to-video. It turns still images/title cards into video with simple camera motion. The GTX 1650 4 GB and 8 GB RAM cannot realistically generate hours of high-quality AI video locally.
- There is no fixed total video-duration cap in the source-script workflow. Long narration is synthesized in chunks, and video is rendered as resumable scene segments; an interrupted render can reuse finished segments. Actual limits are available disk space, Windows stability, runtime and hardware. For very long documentaries, paste a complete source script: it is split into scenes without rewriting your narration. Topic-only generation makes repeated local-model calls and saves each completed section, but the small 1.5B model can be slow, repetitive or inaccurate on very long projects. It does not perform live research or fact verification.
- Live web research, automatic fact verification and autonomous daily topic discovery are not implemented. You must provide the topic or source script.
- Character notes help keep visual prompts consistent, but they do not guarantee identical AI-generated faces. ComfyUI still-image generation requires separate setup.
- Background music must be supplied by you; the software does not source licensed tracks.
- The daily queue only processes projects you explicitly queue. The installer starts Studio at Windows sign-in; the PC must remain powered on, awake and signed in for scheduled jobs.
- Automatic YouTube upload is optional, disabled by default, requires your Google OAuth desktop client and one-time authorization, and can upload queued projects using the selected visibility. YouTube API quota and platform controls still apply.
- YouTube upload requires the user's Google OAuth desktop client, explicit review/confirmation and is subject to YouTube API quota.
- ComfyUI and its model are optional and are not installed by the one-click setup because of the GPU/RAM constraints.

## Tests

GitHub Actions checks Python syntax, unit tests and PowerShell installer syntax on Windows and Ubuntu. This is repository-level validation; the final real hardware installation and render test must still be run on the target PC.

## Privacy and licensing

Project files, model files and local OAuth tokens are not stored in Git. Review the license of each Piper voice model and all imported/generated visual or audio assets before publishing. See [installation](docs/INSTALLATION.md), [ComfyUI](docs/COMFYUI.md) and [publishing](docs/PUBLISHING.md).
