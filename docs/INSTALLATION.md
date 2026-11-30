# Windows installation

## Prerequisites
- Windows 10/11 64-bit
- Python 3.11+
- FFmpeg available on PATH
- Ollama installed and running
- A local Ollama model small enough for available memory
- Piper executable and a compatible ONNX voice model

## Install and start
Open Command Prompt in the cloned repository:

```bat
scripts\setup_windows.bat
scripts\start_windows.bat
```

Open the Streamlit URL printed in the terminal.

## Local model
For a small starter model:

```bat
ollama pull qwen2.5:3b
```

If it runs slowly or exceeds available memory, choose a smaller compatible model in Studio Settings.

## Workspace
The default data folder is `F:\\YouTubeAIStudio`. Change it in Settings if the drive letter differs. The repository holds source code; projects, imported scene images and rendered videos live in the workspace.

## Daily queue
A project can be marked **Queued for daily processing**. Enable the scheduler and choose a local time in Settings. The app must remain open and the PC must be on. Scheduled work creates a draft render for human review and never auto-publishes.

## Known limitations
- Image generation is not yet built in. Import one image per scene or create artwork with another tool.
- Live web research is not yet integrated. Add source material to the brief and verify facts yourself.
- The video renderer uses scene stills with pan/zoom or title-card placeholders.
- YouTube upload is optional and requires a Google Cloud OAuth desktop client; API quota applies.
- This first release has not been tested on your specific PC yet.
