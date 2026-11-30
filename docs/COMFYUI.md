# Optional ComfyUI image generation

You-AI-Studio can ask a local ComfyUI server to generate one still image for each scene. It does not install ComfyUI or download image models automatically.

## Prepare ComfyUI

1. Install ComfyUI using its official instructions: https://github.com/Comfy-Org/ComfyUI
2. Install a checkpoint/model compatible with your GPU and ComfyUI.
3. Build a text-to-image workflow in ComfyUI.
4. Ensure the workflow has a positive text-prompt node (commonly a CLIP Text Encode node) and a Save Image output node.
5. Save/export the workflow in **API format** (not the normal UI workflow format).

## Configure Studio

In Settings:
- Enable ComfyUI image generation.
- Set ComfyUI URL (default `http://127.0.0.1:8188`).
- Set the full path to the API workflow JSON file.
- Enter the node ID that receives the positive prompt.
- Enter the input field name for that prompt (commonly `text`).

Click **Generate all scene images with ComfyUI** in the Production page. Images are stored under the project's `assets` folder as `scene_001.png`, etc.

## Hardware note

Image generation can be slow or fail on a GPU with limited VRAM. Use a lightweight model, low resolution and low-VRAM settings. Do not expect fast animation/video generation from a low-memory graphics card; this integration creates still images that FFmpeg turns into pan/zoom scenes.
