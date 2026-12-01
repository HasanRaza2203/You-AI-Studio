# You-AI-Studio v1.0.0 — Initial Public Preview

You-AI-Studio is a local-first Windows video-production studio designed for modest hardware. It helps turn a topic or supplied narration into a narrated video draft using local language-model generation, offline text-to-speech, scene assets and FFmpeg rendering.

## Included

- Local Streamlit dashboard and project library.
- Topic-to-script generation in resumable sections, or scene splitting for a supplied script.
- Hindi and English offline narration with Piper TTS.
- Resumable long-form audio synthesis and segmented video rendering.
- 16:9 long-form and 9:16 Shorts/Reels output.
- Per-scene image import and optional separately configured ComfyUI integration.
- FFmpeg MP4 rendering with pan/zoom motion and title-card fallback.
- SRT subtitle generation and optional user-supplied background music.
- Optional YouTube upload after the user configures Google OAuth and explicitly enables the workflow.
- Windows setup and launch scripts.

## Installation

1. Download the ZIP from the **Source code** section below and extract it.
2. Open the extracted folder.
3. Run `INSTALL.bat` and allow setup to complete.
4. Run `START.bat` to launch the studio.

Initial setup requires an internet connection and several GB of free disk space. See [README](README.md) and [installation guide](docs/INSTALLATION.md) for details and troubleshooting.

## Hardware and performance

The default configuration targets an Intel i5-10500, 8 GB RAM and GTX 1650 4 GB VRAM. Long scripts and renders can take considerable time. Close unnecessary applications and ensure adequate free disk space.

## Important limitations

- This release does **not** provide unlimited generative text-to-video. Video is assembled from still images or title cards with simple camera motion.
- Live web research, automatic fact verification and automatic topic discovery are not included.
- ComfyUI and its models are optional and require separate installation.
- You must supply music and ensure that all media assets and voice models are properly licensed.
- YouTube upload is optional, requires your own Google OAuth desktop client and authorization, and remains subject to YouTube API quota and platform policies.
- GitHub Actions passing does not replace a real installation and end-to-end rendering test on your own Windows PC.

## Release status

This is an **initial public preview**. Please report bugs through GitHub Issues and include your Windows version, error message and relevant log details. Back up project files before testing.

## Validation

The latest recorded GitHub Actions run for the main branch completed successfully on 30 November 2026. It checked Python and installer-related tests; it did not verify a full video render on every supported Windows PC.
