# Windows installation

## Prerequisites
- Windows 10/11, 64-bit
- Python 3.11 or newer
- FFmpeg available on PATH (or configured by full path)
- Ollama installed and running
- A local Ollama model suitable for the available RAM/VRAM
- Piper and a compatible ONNX voice model for offline narration

## Install
Open Command Prompt in the cloned repository and run:

```bat
scripts\setup_windows.bat
scripts\start_windows.bat
```

Open the local Streamlit address printed in the terminal.

## Model setup
For the starter configuration, download a small model with:

```bat
ollama pull qwen2.5:3b
```

Model memory requirements vary. If this model is too large or slow, choose a smaller Ollama model and change it in Settings.

## Workspace
The default workspace is `F:\\YouTubeAIStudio`. Change it in Settings if the drive letter differs. Application source stays in the cloned repository; projects and rendered media are stored in the workspace.

## Known first-build limitations
- The first render currently creates a simple background video with the narration track. Scene-specific image generation and visual assembly are roadmap items, not yet implemented.
- Script generation is local and does not perform live web research. Verify factual claims independently before publishing.
- Piper voice model installation/licensing must be handled by the user.
- YouTube upload is not yet implemented and remains disabled.
