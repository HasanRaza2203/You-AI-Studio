# Windows installation

## One-click setup

1. Download the project ZIP from the repository and extract it.
2. Double-click `INSTALL.bat`.
3. Wait for Python 3.11, app packages, FFmpeg, Ollama, the Qwen 2.5 1.5B model, Piper and Hindi/English voices to install.
4. Double-click `START.bat`.

Initial setup requires internet and several GB of free storage. `winget` is required only when Python 3.11 or Ollama is not already installed. If winget is missing, install/update Microsoft's App Installer and retry.

The installer prefers `F:\\YouTubeAIStudio` for model and project data when F: exists; otherwise it uses `%USERPROFILE%\\YouTubeAIStudio`. The app's virtual environment stays inside the extracted repository.

## What runs locally

- Ollama with `qwen2.5:1.5b` for scripts
- Piper TTS with Hindi and English ONNX voices
- FFmpeg for MP4 and SRT creation
- Streamlit for the local dashboard

Before reporting success, the installer runs Python unit tests, checks local Ollama inference, synthesizes short Hindi and English voice samples, and renders a short MP4 with FFmpeg. If a runtime check fails, installation stops and reports the failing component. The daily queue is enabled by default at 08:00 Asia/Kolkata and processes one queued project per day. The installer also creates a Startup-folder shortcut so Studio and its daily scheduler launch when you sign in. Remove `You-AI-Studio.lnk` from the Windows Startup folder to disable auto-start. The first launch starts Ollama if its local service is not already running. Keep the terminal window open while Studio runs.

## Troubleshooting

- If Python/Ollama installation finishes but the command is not detected, restart Windows and run INSTALL.bat again.
- If a download is interrupted, run INSTALL.bat again; existing valid downloads are reused.
- If the model cannot be downloaded, check the internet connection and free disk space, then rerun INSTALL.bat.
- If Studio reports a missing runtime, run INSTALL.bat again and check the Dashboard system status.

## Hardware limits

The default configuration is for an Intel i5-10500, 8 GB RAM and GTX 1650 4 GB. The compact language model is CPU/GPU local inference; Piper and FFmpeg are local. Topic-based scripts are generated in sequential sections with checkpoints; supplied scripts are split into scenes. Long narration is synthesized in chunks and video is rendered scene-by-scene with checkpoints, so interrupted jobs can reuse completed work. The small local model may be slow or repetitive on very long scripts and does not perform live research or fact verification. 1080p rendering may take substantial time. Close unnecessary applications during large jobs. There is no fixed total video-duration cap for supplied scripts, but storage, runtime and hardware remain finite.

This version renders still images/title cards with pan/zoom. It does not generate unlimited AI video. The optional ComfyUI integration requires separate installation and a compatible workflow/model, and may be slow or fail on 4 GB VRAM.
