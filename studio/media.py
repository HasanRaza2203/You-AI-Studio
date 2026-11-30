from pathlib import Path
import json
import subprocess
import shutil

def _escape(value):
    return str(value).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")

def create_subtitles(workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    data = json.loads((folder / "scenes.json").read_text(encoding="utf-8"))
    cues, clock = [], 0.0
    def stamp(t):
        ms = int(max(0, t) * 1000)
        h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    blocks = []
    if data.get("opening_hook"): blocks.append((data["opening_hook"], 8))
    blocks.extend((s.get("narration", ""), int(s.get("duration_seconds", 30))) for s in data.get("scenes", []))
    if data.get("closing"): blocks.append((data["closing"], 8))
    for text, duration in blocks:
        words, chunks, line = str(text).split(), [], ""
        for word in words:
            if len(line) + len(word) + 1 > 42 and line:
                chunks.append(line); line = word
            else: line = (line + " " + word).strip()
        if line: chunks.append(line)
        each = max(2.0, duration / max(1, len(chunks)))
        for chunk in chunks:
            cues.append(f"{len(cues)+1}\n{stamp(clock)} --> {stamp(clock+each)}\n{chunk}\n")
            clock += each
    out = folder / "subtitles.srt"
    out.write_text("\n".join(cues), encoding="utf-8")
    return out

def render_video(cfg, workspace, project):
    folder = Path(workspace) / "projects" / project["id"]
    audio, scenes_file = folder / "narration.wav", folder / "scenes.json"
    if not audio.exists(): raise RuntimeError("Generate narration before rendering.")
    if not scenes_file.exists(): raise RuntimeError("Generate the structured script first.")
    scenes = json.loads(scenes_file.read_text(encoding="utf-8")).get("scenes", [])
    if not scenes: raise RuntimeError("No scenes available.")
    ffmpeg = cfg["video"]["ffmpeg_executable"]
    w, h, fps = int(cfg["video"]["width"]), int(cfg["video"]["height"]), int(cfg["video"]["fps"])
    segments = folder / "render_segments"; segments.mkdir(exist_ok=True)
    concat = segments / "concat.txt"; entries = []
    for i, scene in enumerate(scenes, 1):
        asset_dir = folder / "assets"
        image = next((p for p in (asset_dir / f"scene_{i:03}.png", asset_dir / f"scene_{i:03}.jpg",
                                   asset_dir / f"scene_{i:03}.jpeg", asset_dir / f"scene_{i:03}.webp") if p.exists()), None)
        seconds = max(5, int(scene.get("duration_seconds", 30)))
        segment = segments / f"segment_{i:03}.mp4"
        if image:
            source = ["-loop", "1", "-i", str(image)]
            vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0004,1.08)':d={seconds*fps}:s={w}x{h}:fps={fps},format=yuv420p"
        else:
            source = ["-f", "lavfi", "-i", f"color=c=0x17212b:s={w}x{h}:r={fps}"]
            vf = f"drawtext=text='{_escape(scene.get('title','Documentary'))}':fontcolor=white:fontsize=44:x=(w-text_w)/2:y=(h-text_h)/2,format=yuv420p"
        subprocess.run([ffmpeg, "-y", *source, "-t", str(seconds), "-vf", vf,
                        "-an", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(segment)],
                       check=True, timeout=max(1800, seconds*30))
        entries.append(f"file '{segment.as_posix()}'")
    concat.write_text("\n".join(entries), encoding="utf-8")
    exports = Path(workspace) / "exports"; exports.mkdir(parents=True, exist_ok=True)
    output = exports / f"{project['id']}.mp4"
    subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-i", str(audio),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(output)],
                   check=True, timeout=14400)
    shutil.copy2(create_subtitles(workspace, project), exports / f"{project['id']}.srt")
    return output
