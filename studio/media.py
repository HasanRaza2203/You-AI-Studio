from pathlib import Path
import json
import shutil
import subprocess
import wave
import hashlib
from PIL import Image, ImageDraw, ImageFont


def _audio_seconds(path):
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def _video_dimensions(cfg, project):
    if project.get("video_format") == "short_vertical":
        return 1080, 1920
    return int(cfg["video"]["width"]), int(cfg["video"]["height"])


def _timeline(data, audio_duration=None):
    blocks = []
    opening = (data.get("opening_hook") or "").strip()
    if opening:
        blocks.append({"kind": "opening", "text": opening, "duration": 8, "scene": None})
    for index, scene in enumerate(data.get("scenes", []), 1):
        blocks.append({
            "kind": "scene",
            "text": (scene.get("narration") or "").strip(),
            "duration": max(5, int(scene.get("duration_seconds", 30))),
            "scene": scene,
            "index": index,
        })
    closing = (data.get("closing") or "").strip()
    if closing:
        blocks.append({"kind": "closing", "text": closing, "duration": 8, "scene": None})
    expected = sum(item["duration"] for item in blocks)
    if audio_duration and expected > 0:
        scale = audio_duration / expected
        for item in blocks:
            item["duration"] *= scale
    return blocks


def _stamp(seconds):
    millis = int(max(0, seconds) * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def create_subtitles(workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    scenes_path = folder / "scenes.json"
    if not scenes_path.is_file():
        raise RuntimeError("Generate the structured script before creating subtitles.")
    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    audio = folder / "narration.wav"
    duration = _audio_seconds(audio) if audio.is_file() else None
    blocks = _timeline(data, duration)
    cues, clock = [], 0.0
    for block in blocks:
        text = block["text"]
        if not text:
            clock += block["duration"]
            continue
        words, lines, line = text.split(), [], ""
        for word in words:
            candidate = (line + " " + word).strip()
            if len(candidate) > 42 and line:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        if not lines:
            clock += block["duration"]
            continue
        per_line = block["duration"] / len(lines)
        for line_text in lines:
            end = clock + per_line
            cues.append(
                f"{len(cues) + 1}\n{_stamp(clock)} --> {_stamp(end)}\n{line_text}\n"
            )
            clock = end
    output = folder / "subtitles.srt"
    output.write_text("\n".join(cues), encoding="utf-8")
    return output


def _wrap_text(draw, text, font, max_width):
    words = str(text or "").split()
    lines, line = [], ""
    for word in words:
        candidate = (line + " " + word).strip()
        if line and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines or [""]


def _make_title_card(path, title, width, height):
    image = Image.new("RGB", (width, height), (19, 29, 43))
    draw = ImageDraw.Draw(image)
    font = None
    font_candidates = [
        Path("C:/Windows/Fonts/Nirmala.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in font_candidates:
        if candidate.is_file():
            try:
                font = ImageFont.truetype(str(candidate), max(28, width // 22))
                break
            except OSError:
                pass
    if font is None:
        font = ImageFont.load_default()
    try:
        lines = _wrap_text(draw, title, font, int(width * 0.78))
        heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
    except (UnicodeEncodeError, OSError):
        # If Windows has no Indic font installed, keep the render working with safe fallback text.
        fallback_title = str(title).encode("ascii", "replace").decode("ascii")
        lines = _wrap_text(draw, fallback_title, font, int(width * 0.78))
        heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
    gap = max(12, height // 45)
    total = sum(heights) + gap * (len(lines) - 1)
    y = (height - total) // 2
    for line, line_height in zip(lines, heights):
        box = draw.textbbox((0, 0), line, font=font)
        x = (width - (box[2] - box[0])) // 2
        draw.text((x, y), line, font=font, fill=(245, 247, 250))
        y += line_height + gap
    image.save(path, format="PNG")


def _concat_escape(path):
    value = Path(path).resolve().as_posix()
    return value.replace("'", "'\\''")


def render_video(cfg, workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    audio = folder / "narration.wav"
    scenes_file = folder / "scenes.json"
    if not audio.is_file():
        raise RuntimeError("Generate narration before rendering.")
    if not scenes_file.is_file():
        raise RuntimeError("Generate the structured script before rendering.")
    data = json.loads(scenes_file.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    if not scenes:
        raise RuntimeError("The script contains no scenes.")

    ffmpeg = cfg["video"]["ffmpeg_executable"]
    if not Path(ffmpeg).is_file() and not shutil.which(ffmpeg):
        raise RuntimeError(f"FFmpeg was not found: {ffmpeg}")
    width, height = _video_dimensions(cfg, project)
    fps = int(cfg["video"]["fps"])
    if width < 320 or height < 240 or fps < 10 or fps > 60:
        raise RuntimeError("Video settings are outside supported limits.")

    audio_duration = _audio_seconds(audio)
    if audio_duration <= 0:
        raise RuntimeError("The generated narration audio is empty.")
    blocks = _timeline(data, audio_duration)
    segments = folder / "render_segments"
    segments.mkdir(exist_ok=True)
    asset_dir = folder / "assets"
    asset_dir.mkdir(exist_ok=True)
    concat_file = segments / "concat.txt"
    entries = []

    manifest_path = segments / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        manifest = {}
    progress_path = folder / "render_progress.json"
    total_segments = len(blocks)

    def save_progress(completed, current):
        temp_progress = progress_path.with_suffix(".tmp")
        temp_progress.write_text(
            json.dumps({
                "completed_segments": completed,
                "total_segments": total_segments,
                "current_segment": current,
                "status": "rendering",
            }, indent=2),
            encoding="utf-8",
        )
        temp_progress.replace(progress_path)

    for block_number, block in enumerate(blocks, 1):
        duration = max(0.5, block["duration"])
        segment = segments / f"segment_{block_number:04}.mp4"
        if block["kind"] == "scene":
            index = block["index"]
            image = next(
                (
                    candidate for candidate in (
                        asset_dir / f"scene_{index:03}.png",
                        asset_dir / f"scene_{index:03}.jpg",
                        asset_dir / f"scene_{index:03}.jpeg",
                        asset_dir / f"scene_{index:03}.webp",
                    ) if candidate.is_file()
                ),
                None,
            )
            card_title = block["scene"].get("title") or project["title"]
        else:
            image = None
            card_title = project["title"] if block["kind"] == "opening" else "Thank you for watching"

        image_digest = hashlib.sha256(image.read_bytes()).hexdigest() if image else "generated-title-card"
        fingerprint_payload = {
            "block": block,
            "title": card_title,
            "image": image_digest,
            "width": width,
            "height": height,
            "fps": fps,
            "ffmpeg": str(ffmpeg),
        }
        fingerprint = hashlib.sha256(
            json.dumps(fingerprint_payload, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        cached = manifest.get(str(block_number), {})
        if cached.get("fingerprint") == fingerprint and segment.is_file() and segment.stat().st_size > 0:
            entries.append(f"file '{_concat_escape(segment)}'")
            save_progress(block_number, block_number)
            continue

        if image is None:
            image = segments / f"card_{block_number:04}.png"
            _make_title_card(image, card_title, width, height)

        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
            f"zoompan=z='min(zoom+0.00025,1.06)':d=1:"
            f"s={width}x{height}:fps={fps},format=yuv420p"
        )
        frames = max(1, round(duration * fps))
        temporary_segment = segments / f"segment_{block_number:04}.tmp.mp4"
        if temporary_segment.exists():
            temporary_segment.unlink()
        save_progress(block_number - 1, block_number)
        subprocess.run(
            [
                ffmpeg, "-y", "-loop", "1", "-framerate", str(fps), "-i", str(image),
                "-t", f"{duration:.3f}", "-vf", vf,
                "-frames:v", str(frames), "-an",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
                "-threads", "2", "-pix_fmt", "yuv420p", str(temporary_segment),
            ],
            check=True,
            timeout=max(900, int(duration * 45)),
        )
        if not temporary_segment.is_file() or temporary_segment.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg failed to create render segment {block_number}.")
        temporary_segment.replace(segment)
        manifest[str(block_number)] = {"fingerprint": fingerprint, "file": segment.name}
        temp_manifest = manifest_path.with_suffix(".tmp")
        temp_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        temp_manifest.replace(manifest_path)
        entries.append(f"file '{_concat_escape(segment)}'")
        save_progress(block_number, block_number)

    concat_file.write_text("\n".join(entries), encoding="utf-8")
    exports = Path(workspace) / "exports"
    exports.mkdir(parents=True, exist_ok=True)
    output = exports / f"{project['id']}.mp4"
    subtitle_export = exports / f"{project['id']}.srt"
    temporary_output = exports / f"{project['id']}.tmp.mp4"
    joined = segments / "joined_video.mp4"
    if temporary_output.exists():
        temporary_output.unlink()
    subprocess.run(
        [
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-an", "-c:v", "copy", str(joined),
        ],
        check=True, timeout=max(86400, int(audio_duration * 10)),
    )
    music_file = str(cfg.get("audio", {}).get("background_music_file", "") or "").strip()
    if music_file:
        music_path = Path(music_file)
        if not music_path.is_file():
            raise RuntimeError(f"Configured background music file was not found: {music_path}")
        music_volume = float(cfg.get("audio", {}).get("music_volume", 0.12))
        if not 0 <= music_volume <= 1:
            raise RuntimeError("Background music volume must be between 0.0 and 1.0.")
        subprocess.run(
            [
                ffmpeg, "-y", "-i", str(joined), "-i", str(audio),
                "-stream_loop", "-1", "-i", str(music_path),
                "-filter_complex",
                f"[1:a]volume=1.0[voice];[2:a]volume={music_volume:.3f}[music];"
                "[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "160k", "-shortest",
                "-movflags", "+faststart", str(temporary_output),
            ],
            check=True, timeout=max(14400, int(audio_duration * 10)),
        )
    else:
        subprocess.run(
            [
                ffmpeg, "-y", "-i", str(joined), "-i", str(audio),
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "128k", "-shortest",
                "-movflags", "+faststart", str(temporary_output),
            ],
            check=True, timeout=max(14400, int(audio_duration * 10)),
        )
    if not temporary_output.is_file() or temporary_output.stat().st_size == 0:
        raise RuntimeError("FFmpeg did not create a valid MP4 file.")
    subtitles = create_subtitles(workspace, project)
    shutil.copy2(subtitles, subtitle_export)
    temporary_output.replace(output)
    shutil.rmtree(segments, ignore_errors=True)
    if progress_path.exists():
        progress_path.unlink()
    return output
