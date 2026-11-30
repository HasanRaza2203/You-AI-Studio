# You-AI-Studio

A local-first Windows studio for producing documentary and business-story videos. Designed for the owner's existing Windows PC (Intel i5-10500, 8 GB RAM, NVIDIA GTX 1650 4 GB VRAM) with a low-memory software profile.

## One-click Windows installation

1. Download the repository ZIP from GitHub and extract it, or clone the repository.
2. Open the extracted `You-Ai-Studio` folder.
3. Double-click **INSTALL.bat** and allow it to finish. It installs Python 3.11, the app's Python packages, FFmpeg, Ollama, a small local language model (`qwen2.5:1.5b`), and Hindi + English Piper voices. It creates a local virtual environment and configuration.
4. Double-click **START.bat** to open the studio in your browser.

The installer uses Windows Package Manager (winget) for Python and Ollama and downloads FFmpeg and the two voice files. An internet connection is required for the initial installation. Some Windows installations may show package-manager confirmation or security prompts. No cloud hosting, paid API key, or hardware upgrade is required.

The installer uses `F:\\YouTubeAIStudio` for project data when the F: drive exists; otherwise it uses `%USERPROFILE%\\YouTubeAIStudio`. Source code and the Python environment remain in the extracted repository folder.

## Hardware-aware profile

- Intel i5-10500 CPU
- 8 GB system RAM
- NVIDIA GTX 1650 with 4 GB VRAM
- Existing SSD

The default model is deliberately small and runs through Ollama. Piper and FFmpeg run locally. Image generation through ComfyUI is optional and disabled by default because a 4 GB GPU and 8 GB RAM are constrained. The renderer can assemble scene stills with pan/zoom and title-card fallbacks; it is not unlimited generative video synthesis.

## Current features

- Streamlit production dashboard and project library
- Scene-structured script generation through a local Ollama model
- Offline Hindi and English narration through Piper (voice selected in Settings)
- Optional ComfyUI still-image generation using a user-supplied API workflow
- Per-scene image import
- FFmpeg scene assembly with pan/zoom and title-card fallbacks
- SRT subtitle generation
- Local daily queue for projects explicitly queued by the owner
- Optional user-triggered YouTube upload using Google OAuth

## Honest limitations

- Local generation speed and maximum practical video length depend on available RAM, CPU, GPU, disk space and model size.
- This build does not provide unlimited text-to-video generation. It assembles still images and simple motion effects into video.
- The daily queue processes projects explicitly queued by the owner. It does not autonomously discover and verify daily topics.
- Scheduled processing creates a draft for human review; it does not auto-publish.
- YouTube upload requires the user's own Google OAuth desktop client and is subject to YouTube API quota and platform rules.
- Live web research and automatic source verification are not yet integrated.
- Initial installation requires internet access to download the local tools and models. After installation, the core script, voice and render pipeline can run locally.

## Testing

GitHub Actions runs Python compilation and unit tests on Windows and Ubuntu. The Windows job also parses the PowerShell installer for syntax errors. This verifies repository-level checks, not performance on the owner's individual PC; the first local launch still performs runtime checks.

## Privacy and safety

Project data stays in the configured local workspace. Do not commit Google OAuth credentials, tokens, private source material or generated media. Review facts, media rights and the full rendered video before publishing.
