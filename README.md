# You-AI-Studio

A local-first Windows studio for producing documentary and business-story videos with open-source tools.

## Goals

- Create documentary projects from a topic or research brief.
- Draft scene-based scripts with a local Ollama model.
- Generate offline narration with Piper.
- Assemble narration, visuals, captions and music with FFmpeg.
- Keep production files in a configurable local workspace (default: `F:\\YouTubeAIStudio`).
- Optionally schedule production while the local computer and application are running.
- Support opt-in YouTube publishing through the official YouTube Data API after the owner completes Google OAuth.

## Important boundaries

This is a local production tool, not an unlimited cloud renderer. Long videos can be assembled scene by scene, but generation speed and quality depend on local hardware and model size. YouTube uploads require the user's own Google OAuth setup and are subject to API quota and platform rules. No upload is enabled by default.

## Windows setup

1. Install Python 3.11+, FFmpeg, and Ollama.
2. Pull a model that fits your PC, for example `ollama pull qwen2.5:3b`.
3. Clone this repository.
4. Run `scripts\\setup_windows.bat`.
5. Run `scripts\\start_windows.bat`.
6. Configure the workspace, model and voice in Settings.

## Current development stage

The first milestone is a local dashboard, project storage, script generation, offline narration and a basic FFmpeg render pipeline. Visual generation and YouTube publishing are subsequent opt-in integrations. Model weights and third-party binaries are not included in this repository.

## Safety and publishing

- Verify factual claims, names, dates and financial figures before publishing.
- Use only media, music and voices you have rights to use.
- Never commit OAuth tokens, API credentials or personal data.
- Scheduled jobs run only while the host computer is on and the application is running.
