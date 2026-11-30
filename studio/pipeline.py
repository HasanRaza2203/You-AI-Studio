from pathlib import Path
import json
import re
import subprocess
import shutil
import requests


def _save_meta(folder, changes):
    meta_path = folder / "project.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.update(changes)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def _invalidate_exports(workspace, project):
    exports = Path(workspace) / "exports"
    for extension in ("mp4", "srt"):
        old_file = exports / f"{project['id']}.{extension}"
        if old_file.exists():
            old_file.unlink()


def _split_source_script(text, max_words=110):
    sentences = re.split(r"(?<=[.!?।])\s+", str(text).strip())
    chunks, current, count = [], [], 0
    for sentence in sentences:
        words = sentence.split()
        if not words:
            continue
        if len(words) > max_words:
            if current:
                chunks.append(" ".join(current))
                current, count = [], 0
            for start in range(0, len(words), max_words):
                chunks.append(" ".join(words[start:start + max_words]))
            continue
        if current and count + len(words) > max_words:
            chunks.append(" ".join(current))
            current, count = [], 0
        current.append(sentence)
        count += len(words)
    if current:
        chunks.append(" ".join(current))
    return chunks


def generate_script(cfg, workspace, project):
    """Build scripts in small local-model sections and checkpoint every section."""
    source_script = str(project.get("source_script") or "").strip()
    folder = Path(workspace) / "projects" / project["id"]
    (folder / "scenes").mkdir(parents=True, exist_ok=True)
    (folder / "assets").mkdir(parents=True, exist_ok=True)

    if source_script:
        chunks = _split_source_script(source_script)
        character_bible = project.get("character_bible", "").strip()
        scenes = []
        for index, narration in enumerate(chunks, 1):
            words = narration.split()
            title = " ".join(words[:8]).strip(" ,.!?।")
            visual_prompt = (
                f"Documentary scene for {project['topic']}. Illustrate this narration faithfully: "
                f"{narration[:320]}. Keep all recurring character appearances consistent. "
                f"Character reference notes: {character_bible or 'Use a consistent documentary visual style.'}"
            )
            scenes.append({
                "title": title or f"Scene {index}",
                "narration": narration,
                "visual_prompt": visual_prompt,
                "on_screen_text": " ".join(words[:8]),
                "duration_seconds": max(5, round(len(words) / 130 * 60)),
            })
        data = {
            "opening_hook": "",
            "research_checklist": [
                "Verify factual claims, names, dates and figures in the supplied script before publishing."
            ],
            "scenes": scenes,
            "closing": "",
        }
    else:
        meta_path = folder / "project.json"
        try:
            project_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            project_meta = {}
        existing_path = folder / "scenes.json"
        if project_meta.get("script_generation_complete") is False and existing_path.is_file():
            try:
                existing = json.loads(existing_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                existing = {}
        else:
            existing = {}
        scenes = list(existing.get("scenes", []))
        opening_hook = str(existing.get("opening_hook") or "").strip()
        research_checks = list(existing.get("research_checklist", []))
        closing = str(existing.get("closing") or "").strip()
        total_words = len(opening_hook.split()) + sum(
            len(str(scene.get("narration", "")).split()) for scene in scenes
        )
        target_words = max(130, int(project["target_minutes"]) * 130)
        url = cfg["ai"]["ollama_url"].rstrip("/") + "/api/generate"

        while total_words < target_words:
            chunk_target = min(390, target_words - total_words)
            previous_context = " ".join(
                str(scene.get("narration", "")) for scene in scenes[-4:]
            )[-2400:]
            prompt = f"""Write the next continuous section of a documentary script in {project['language']}.
Title: {project['title']}
Research brief: {project['topic']}
Overall requested length: about {project['target_minutes']} minutes.
Write approximately {chunk_target} new narration words in this section.
Character continuity notes: {project.get('character_bible', '') or 'No named recurring characters supplied.'}
Previously written context (continue after this; do not repeat it):
{previous_context or '[This is the opening section.]'}
Return ONLY valid JSON:
{{
 "opening_hook": "a short spoken hook only if this is the first section; otherwise an empty string",
 "research_checklist": ["claims that require independent verification"],
 "scenes": [
  {{"title":"scene title","narration":"new spoken narration, not a recap",
    "visual_prompt":"detailed visual direction for a still image",
    "on_screen_text":"short readable caption","duration_seconds":45}}
 ],
 "closing": "leave empty unless this section completes the requested script"
}}
Continue the story or explanation in a logical sequence. Do not repeat previous narration.
Use enough scenes to reach the requested new-word target. Keep narration natural and ready for text-to-speech.
Do not invent dates, quotations, sources, financial figures or statistics. Mark uncertain statements [VERIFY].
Do not claim live research was performed. Keep recurring character descriptions identical across relevant visual prompts."""
            response = requests.post(
                url,
                json={
                    "model": cfg["ai"]["ollama_model"],
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.45, "num_ctx": 4096, "num_predict": 3072},
                },
                timeout=cfg["ai"]["timeout_seconds"],
            )
            response.raise_for_status()
            raw = response.json().get("response", "").strip()
            try:
                part = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    "The local model did not return valid JSON for the next script section. "
                    "Your previous sections are saved; retry to continue."
                ) from exc
            part_scenes = part.get("scenes", [])
            if not isinstance(part_scenes, list) or not part_scenes:
                raise RuntimeError(
                    "The local model returned no scenes for the next section. "
                    "Your previous sections are saved; retry to continue."
                )
            added_words = 0
            for scene_index, scene in enumerate(part_scenes, len(scenes) + 1):
                if not isinstance(scene, dict):
                    continue
                narration = str(scene.get("narration") or "").strip()
                if not narration:
                    continue
                scene["title"] = str(scene.get("title") or f"Scene {scene_index}").strip()
                scene["narration"] = narration
                scene["visual_prompt"] = str(scene.get("visual_prompt") or "").strip()
                scene["on_screen_text"] = str(scene.get("on_screen_text") or "").strip()
                scene["duration_seconds"] = max(5, min(600, int(scene.get("duration_seconds", 30))))
                scenes.append(scene)
                added_words += len(narration.split())
            if added_words <= 0:
                raise RuntimeError(
                    "The local model returned an empty script section. "
                    "Your previous sections are saved; retry with a clearer topic."
                )
            if not opening_hook:
                opening_hook = str(part.get("opening_hook") or "").strip()
            for item in part.get("research_checklist", []):
                if str(item).strip() and str(item) not in research_checks:
                    research_checks.append(str(item))
            closing = str(part.get("closing") or closing).strip()
            total_words = len(opening_hook.split()) + sum(
                len(str(scene.get("narration", "")).split()) for scene in scenes
            )

            checkpoint = {
                "opening_hook": opening_hook,
                "research_checklist": research_checks,
                "scenes": scenes,
                "closing": "",
            }
            (folder / "scenes.json").write_text(
                json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            checkpoint_narration = "\n\n".join(
                [opening_hook] + [str(scene["narration"]) for scene in scenes]
            ).strip()
            (folder / "narration.txt").write_text(checkpoint_narration, encoding="utf-8")
            _save_meta(folder, {
                "status": "script_generation_in_progress",
                "script_generation_complete": False,
                "scene_count": len(scenes),
                "narration_word_count": total_words,
                "estimated_script_minutes": round(total_words / 130, 1),
            })

        data = {
            "opening_hook": opening_hook,
            "research_checklist": research_checks,
            "scenes": scenes,
            "closing": closing,
        }

    try:
        scenes = data.get("scenes", [])
        if not isinstance(scenes, list) or not scenes:
            raise ValueError("The model returned no scenes.")
        data["opening_hook"] = str(data.get("opening_hook") or "").strip()
        data["closing"] = str(data.get("closing") or "").strip()
        checks = data.get("research_checklist", [])
        if not isinstance(checks, list):
            raise ValueError("Research checklist must be a list.")
        data["research_checklist"] = [str(item) for item in checks if str(item).strip()]
        for index, scene in enumerate(scenes, 1):
            if not isinstance(scene, dict):
                raise ValueError("A scene was not a JSON object.")
            scene["title"] = str(scene.get("title") or f"Scene {index}").strip()
            scene["narration"] = str(scene.get("narration") or "").strip()
            scene["visual_prompt"] = str(scene.get("visual_prompt") or "").strip()
            scene["on_screen_text"] = str(scene.get("on_screen_text") or "").strip()
            scene["duration_seconds"] = max(5, min(600, int(scene.get("duration_seconds", 30))))
            if not scene["narration"]:
                raise ValueError(f"Scene {index} has no narration.")
    except (ValueError, TypeError, AttributeError) as exc:
        raise RuntimeError(
            "The local model did not return a valid scene script. Try again with a shorter topic brief."
        ) from exc

    (folder / "scenes.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    narration_parts = [data.get("opening_hook", "")]
    narration_parts.extend(scene.get("narration", "") for scene in scenes)
    narration_parts.append(data.get("closing", ""))
    narration = "\n\n".join(
        part.strip() for part in narration_parts if isinstance(part, str) and part.strip()
    )
    if not narration:
        raise RuntimeError("The model returned an empty narration.")
    (folder / "narration.txt").write_text(narration, encoding="utf-8")
    stale_audio = folder / "narration.wav"
    if stale_audio.exists():
        stale_audio.unlink()
    _invalidate_exports(workspace, project)

    markdown = [f"# {project['title']}", "", "## Research checks"]
    markdown.extend(f"- [ ] {item}" for item in data.get("research_checklist", []))
    markdown.extend(["", "## Script", "", data.get("opening_hook", "")])
    for index, scene in enumerate(scenes, 1):
        markdown.extend([
            "", f"### {index}. {scene['title']}", "", scene["narration"],
            "", f"**Visual direction:** {scene['visual_prompt']}",
            f"**On-screen text:** {scene['on_screen_text']}",
            f"**Estimated duration:** {scene['duration_seconds']} seconds",
        ])
    markdown.extend(["", "## Closing", "", data.get("closing", "")])
    (folder / "script.md").write_text("\n".join(markdown), encoding="utf-8")
    estimated_minutes = round(len(narration.split()) / 130, 1)
    _save_meta(
        folder,
        {
            "status": "script_ready",
            "script_generation_complete": True,
            "scene_count": len(scenes),
            "narration_word_count": len(narration.split()),
            "estimated_script_minutes": estimated_minutes,
        },
    )
    return folder / "script.md"


def _split_narration(text, max_chars=1200):
    """Split arbitrarily long narration into small, resumable Piper jobs."""
    words = str(text or "").split()
    chunks, current = [], []
    current_length = 0
    for word in words:
        extra = len(word) + (1 if current else 0)
        if current and current_length + extra > max_chars:
            chunks.append(" ".join(current))
            current, current_length = [], 0
        current.append(word)
        current_length += len(word) + (1 if len(current) > 1 else 0)
    if current:
        chunks.append(" ".join(current))
    return chunks


def _valid_wave(path):
    import wave
    try:
        with wave.open(str(path), "rb") as wav:
            return wav.getnframes() > 0 and wav.getnchannels() > 0
    except (OSError, wave.Error, EOFError):
        return False


def generate_voice(cfg, workspace, project):
    """Synthesize long narration in resumable chunks, then join losslessly as PCM WAV."""
    import hashlib
    import wave

    folder = Path(workspace) / "projects" / project["id"]
    narration_file = folder / "narration.txt"
    if not narration_file.is_file():
        raise RuntimeError("Generate the structured script first.")
    voice_settings = cfg["voice"]
    model_map = voice_settings.get("models", {})
    model = model_map.get(project.get("language", "")) or voice_settings.get("piper_model", "")
    if not model or not Path(model).is_file():
        raise RuntimeError(
            f"No Piper voice model is configured for {project.get('language', 'this language')}. "
            "Open Settings and select an installed ONNX voice model."
        )
    executable = voice_settings["piper_executable"]
    if not Path(executable).is_file() and not shutil.which(executable):
        raise RuntimeError(f"Piper executable was not found: {executable}")
    narration = narration_file.read_text(encoding="utf-8")
    chunks = _split_narration(narration)
    if not chunks:
        raise RuntimeError("The narration file is empty.")

    segment_dir = folder / "voice_segments"
    segment_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = segment_dir / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        manifest = {}
    model_path = Path(model)
    model_stat = model_path.stat()
    model_identity = f"{model_path.resolve()}:{model_stat.st_size}:{model_stat.st_mtime_ns}"
    chunk_records = []

    for index, chunk in enumerate(chunks, 1):
        digest = hashlib.sha256((model_identity + "\\0" + chunk).encode("utf-8")).hexdigest()
        output_chunk = segment_dir / f"chunk_{index:06}.wav"
        cached = manifest.get(str(index), {})
        if cached.get("sha256") != digest or not _valid_wave(output_chunk):
            temporary = segment_dir / f"chunk_{index:06}.tmp.wav"
            if temporary.exists():
                temporary.unlink()
            subprocess.run(
                [executable, "--model", str(model_path), "--output_file", str(temporary)],
                input=chunk,
                text=True,
                encoding="utf-8",
                check=True,
                timeout=86400,
            )
            if not _valid_wave(temporary):
                raise RuntimeError(f"Piper did not create valid audio for narration chunk {index}.")
            temporary.replace(output_chunk)
            manifest[str(index)] = {"sha256": digest, "file": output_chunk.name}
            temp_manifest = manifest_path.with_suffix(".tmp")
            temp_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            temp_manifest.replace(manifest_path)
        chunk_records.append(output_chunk)

    output = folder / "narration.wav"
    temporary_output = folder / "narration.tmp.wav"
    with wave.open(str(chunk_records[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(temporary_output), "wb") as combined:
        combined.setparams(params)
        for index, chunk_path in enumerate(chunk_records, 1):
            with wave.open(str(chunk_path), "rb") as part:
                if (part.getnchannels(), part.getsampwidth(), part.getframerate(), part.getcomptype()) != (
                    params.nchannels, params.sampwidth, params.framerate, params.comptype
                ):
                    raise RuntimeError(
                        f"Piper audio format changed at chunk {index}; cannot safely join narration."
                    )
                while True:
                    frames = part.readframes(65536)
                    if not frames:
                        break
                    combined.writeframes(frames)
    if not _valid_wave(temporary_output):
        raise RuntimeError("The combined narration WAV is invalid.")
    temporary_output.replace(output)
    shutil.rmtree(segment_dir, ignore_errors=True)
    _invalidate_exports(workspace, project)
    _save_meta(folder, {"status": "voice_ready", "voice_chunks": len(chunks)})
    return output
