# Windows one-click installation

## Requirements

- Windows 10/11, 64-bit
- Internet connection for the first installation
- Windows Package Manager (`winget`), normally provided by Microsoft's App Installer
- Several GB of free SSD space for Ollama, the local language model, FFmpeg and voice files

No administrator-level manual installation of Python, FFmpeg, Ollama or Piper should be necessary when winget is available. The installer may display Windows package/security prompts.

## Install

1. Extract the GitHub ZIP.
2. Double-click `INSTALL.bat` in the repository root.
3. Wait for the installer to finish downloading and configuring local components.
4. Double-click `START.bat`.

The installer creates a Python virtual environment, installs requirements and Piper, downloads FFmpeg essentials, installs Ollama, pulls `qwen2.5:1.5b`, downloads Hindi and English Piper voices, and writes local configuration.

If the F: drive exists, project data is placed in `F:\\YouTubeAIStudio`; otherwise it is placed in the user's profile folder under `YouTubeAIStudio`.

If installation reports that Python or Ollama was installed but cannot yet be found, restart Windows once and double-click `INSTALL.bat` again. The installer reuses downloaded files and the existing virtual environment.

## Start

Double-click `START.bat`. The app opens locally in the browser. Keep the terminal window open while using the studio.

## Hardware profile

The default model is `qwen2.5:1.5b`, selected for an 8 GB RAM PC. ComfyUI is disabled by default. It is an optional advanced feature and may be too demanding for a GTX 1650 4 GB system.

## Known limitations

- Still-image generation requires optional ComfyUI setup or manually imported images.
- The renderer uses still images, pan/zoom and title-card placeholders; it is not unlimited AI text-to-video.
- Live source-backed research is not yet implemented.
- Daily scheduled processing only handles projects the owner explicitly queues, and produces a draft for review.
- YouTube upload is optional, requires Google OAuth credentials, and remains subject to API quota.
- The local PC must remain on and the app running for local scheduled processing.
