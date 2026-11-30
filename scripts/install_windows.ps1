$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Refresh-Path {
  $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
  $user = [Environment]::GetEnvironmentVariable("Path", "User")
  $env:Path = "$machine;$user"
}
function Require-Winget {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw "Windows Package Manager (winget) was not found. Install/update 'App Installer' from Microsoft Store, then run INSTALL.bat again."
  }
}
function Download-File([string]$Url, [string]$Path) {
  if (-not (Test-Path $Path)) {
    New-Item -ItemType Directory -Force -Path (Split-Path $Path) | Out-Null
    $TemporaryPath = "$Path.download"
    if (Test-Path $TemporaryPath) { Remove-Item $TemporaryPath -Force }
    Write-Host "Downloading $(Split-Path $Path -Leaf)..."
    Invoke-WebRequest -Uri $Url -OutFile $TemporaryPath -UseBasicParsing
    if (-not (Test-Path $TemporaryPath) -or (Get-Item $TemporaryPath).Length -lt 1024) {
      throw "Download was incomplete or invalid: $Url"
    }
    Move-Item $TemporaryPath $Path -Force
  }
}
try {
  Write-Host "=== You-AI-Studio | one-click local installer ===" -ForegroundColor Cyan
  Write-Host "This installs local tools only. No cloud account or paid API is used."
  $Python = $null
  if (Get-Command py -ErrorAction SilentlyContinue) {
    try { & py -3.11 --version *> $null; if ($LASTEXITCODE -eq 0) { $Python = "py -3.11" } } catch {}
  }
  if (-not $Python -and (Get-Command python -ErrorAction SilentlyContinue)) {
    try { & python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,11) else 1)" *> $null; if ($LASTEXITCODE -eq 0) { $Python = "python" } } catch {}
  }
  if (-not $Python) {
    Require-Winget
    Write-Host "Installing Python 3.11..."
    winget install --id Python.Python.3.11 --exact --scope user --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "Python installation failed. Install Python 3.11 and run INSTALL.bat again." }
    Refresh-Path
    if (Get-Command py -ErrorAction SilentlyContinue) {
      try { & py -3.11 --version *> $null; if ($LASTEXITCODE -eq 0) { $Python = "py -3.11" } } catch {}
    }
    if (-not $Python -and (Get-Command python -ErrorAction SilentlyContinue)) {
      try { & python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,11) else 1)" *> $null; if ($LASTEXITCODE -eq 0) { $Python = "python" } } catch {}
    }
  }
  if (-not $Python) { throw "Python 3.11 was not detected after installation. Restart Windows once, then run INSTALL.bat again." }

  $Workspace = "F:\YouTubeAIStudio"
  if (-not (Test-Path "F:\")) { $Workspace = Join-Path $env:USERPROFILE "YouTubeAIStudio" }
  $Models = Join-Path $Workspace "models"
  $VoiceDir = Join-Path $Models "piper"
  New-Item -ItemType Directory -Force -Path $Workspace,$Models,$VoiceDir | Out-Null

  $VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating isolated Python environment..."
    if ($Python -eq "py -3.11") { & py -3.11 -m venv .venv } else { & $Python -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Python environment." }
  }
  $VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  Write-Host "Installing application packages..."
  & $VenvPython -m pip install --upgrade pip
  if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
  & $VenvPython -m pip install -r requirements.txt piper-tts
  if ($LASTEXITCODE -ne 0) { throw "Python package installation failed." }
  $Piper = Join-Path $RepoRoot ".venv\Scripts\piper.exe"
  if (-not (Test-Path $Piper)) { throw "Piper TTS command was not installed into the virtual environment." }

  $Ffmpeg = Join-Path $Models "ffmpeg\bin\ffmpeg.exe"
  if (-not (Test-Path $Ffmpeg)) {
    $Zip = Join-Path $env:TEMP "you-ai-studio-ffmpeg.zip"
    Download-File "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" $Zip
    $Extract = Join-Path $env:TEMP "you-ai-studio-ffmpeg"
    if (Test-Path $Extract) { Remove-Item $Extract -Recurse -Force }
    Expand-Archive -Path $Zip -DestinationPath $Extract -Force
    $Found = Get-ChildItem $Extract -Filter ffmpeg.exe -Recurse | Select-Object -First 1
    if (-not $Found) { throw "FFmpeg download did not contain ffmpeg.exe." }
    $FfmpegDir = Join-Path $Models "ffmpeg"
    New-Item -ItemType Directory -Force -Path $FfmpegDir | Out-Null
    Copy-Item $Found.Directory.FullName $FfmpegDir -Recurse -Force
    $Ffmpeg = Get-ChildItem $FfmpegDir -Filter ffmpeg.exe -Recurse | Select-Object -First 1 -ExpandProperty FullName
  }

  $Ollama = (Get-Command ollama -ErrorAction SilentlyContinue).Source
  if (-not $Ollama) {
    $Candidate = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
    if (Test-Path $Candidate) { $Ollama = $Candidate }
  }
  if (-not $Ollama) {
    Require-Winget
    Write-Host "Installing Ollama..."
    winget install --id Ollama.Ollama --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "Ollama installation failed. Install Ollama and run INSTALL.bat again." }
    Refresh-Path
    $Ollama = (Get-Command ollama -ErrorAction SilentlyContinue).Source
    if (-not $Ollama) {
      $Candidate = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
      if (Test-Path $Candidate) { $Ollama = $Candidate }
    }
  }
  if (-not $Ollama) { throw "Ollama was installed but its command was not found. Restart Windows once and run INSTALL.bat again." }
  $OllamaDirectory = Split-Path $Ollama
  $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
  if (($UserPath -split ";") -notcontains $OllamaDirectory) {
    [Environment]::SetEnvironmentVariable("Path", "$UserPath;$OllamaDirectory", "User")
  }
  $env:Path = "$env:Path;$OllamaDirectory"

  $VoiceBase = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
  $HindiModel = Join-Path $VoiceDir "hi_IN-pratham-medium.onnx"
  $HindiJson = "$HindiModel.json"
  Download-File "$VoiceBase/hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx" $HindiModel
  Download-File "$VoiceBase/hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx.json" $HindiJson
  $EnglishModel = Join-Path $VoiceDir "en_US-lessac-medium.onnx"
  Download-File "$VoiceBase/en/en_US/lessac/medium/en_US-lessac-medium.onnx" $EnglishModel
  Download-File "$VoiceBase/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json" "$EnglishModel.json"

  Write-Host "Downloading a small language model suitable for 8 GB RAM..."
  $OllamaOutput = & $Ollama list 2>&1
  if ($LASTEXITCODE -ne 0) {
    Start-Process -FilePath $Ollama -ArgumentList "serve" -WindowStyle Hidden
    $ServerReady = $false
    for ($Attempt = 0; $Attempt -lt 30; $Attempt++) {
      try { Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null; $ServerReady = $true; break } catch { Start-Sleep -Seconds 2 }
    }
    if (-not $ServerReady) { throw "Ollama service did not start. Restart Windows and run INSTALL.bat again." }
  }
  & $Ollama pull qwen2.5:1.5b
  if ($LASTEXITCODE -ne 0) { throw "The local AI model could not be downloaded. Check your internet connection and rerun INSTALL.bat." }
  & $Ollama show qwen2.5:1.5b *> $null
  if ($LASTEXITCODE -ne 0) { throw "Ollama did not confirm the installed Qwen model." }
  & $Ffmpeg -version *> $null
  if ($LASTEXITCODE -ne 0) { throw "FFmpeg failed its startup check." }
  if (-not (Test-Path $HindiModel) -or -not (Test-Path "$HindiModel.json")) { throw "Hindi Piper voice files are incomplete." }
  if (-not (Test-Path $EnglishModel) -or -not (Test-Path "$EnglishModel.json")) { throw "English Piper voice files are incomplete." }

  if (-not (Test-Path "config.yaml")) { Copy-Item "config.example.yaml" "config.yaml" }
  $env:STUDIO_WORKSPACE = $Workspace
  $env:STUDIO_PIPER_MODEL = $HindiModel
  $env:STUDIO_ENGLISH_MODEL = $EnglishModel
  $env:STUDIO_FFMPEG = $Ffmpeg
  @'
from pathlib import Path
import os, yaml
p = Path("config.yaml")
cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
cfg.setdefault("workspace", {})["root"] = os.environ["STUDIO_WORKSPACE"]
cfg.setdefault("ai", {})["ollama_model"] = "qwen2.5:1.5b"
cfg.setdefault("voice", {})["piper_executable"] = str(Path(".venv/Scripts/piper.exe").resolve())
cfg["voice"]["piper_model"] = os.environ["STUDIO_PIPER_MODEL"]
cfg["voice"]["models"] = {"Hindi": os.environ["STUDIO_PIPER_MODEL"], "English": os.environ["STUDIO_ENGLISH_MODEL"]}
cfg.setdefault("video", {})["ffmpeg_executable"] = os.environ["STUDIO_FFMPEG"]
cfg.setdefault("visuals", {})["enabled"] = False
cfg.setdefault("youtube", {})["enabled"] = False
cfg.setdefault("scheduler", {})["enabled"] = False
p.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
'@ | & .\.venv\Scripts\python.exe -
  if ($LASTEXITCODE -ne 0) { throw "Could not write local configuration." }
  & $VenvPython -m compileall -q app.py studio tests
  if ($LASTEXITCODE -ne 0) { throw "Application Python syntax check failed." }
  & $VenvPython -m unittest discover -s tests -v
  if ($LASTEXITCODE -ne 0) { throw "Application self-tests failed. Review the test output above." }
  $env:STUDIO_HINDI_MODEL = $HindiModel
  $env:STUDIO_ENGLISH_MODEL = $EnglishModel
  $env:STUDIO_PIPER_EXE = $Piper
  $env:STUDIO_FFMPEG = $Ffmpeg
  & $VenvPython scripts\smoke_test.py
  if ($LASTEXITCODE -ne 0) { throw "Local runtime smoke test failed. Review the output above." }

  try {
    $StartupFolder = [Environment]::GetFolderPath("Startup")
    if ($StartupFolder) {
      $ShortcutPath = Join-Path $StartupFolder "You-AI-Studio.lnk"
      $Shell = New-Object -ComObject WScript.Shell
      $Shortcut = $Shell.CreateShortcut($ShortcutPath)
      $Shortcut.TargetPath = Join-Path $RepoRoot "START.bat"
      $Shortcut.WorkingDirectory = $RepoRoot
      $Shortcut.WindowStyle = 7
      $Shortcut.Description = "Start local You-AI-Studio and its daily production scheduler"
      $Shortcut.Save()
      Write-Host "Automatic startup shortcut created. Remove it from the Startup folder to disable auto-start."
    }
  }
  catch {
    Write-Warning "Could not create the optional Windows startup shortcut: $($_.Exception.Message)"
  }

  Write-Host ""
  Write-Host "INSTALLATION COMPLETE" -ForegroundColor Green
  Write-Host "Workspace: $Workspace"
  Write-Host "Hindi and English offline voices installed."
  Write-Host "AI model: qwen2.5:1.5b (small-memory profile)"
  Write-Host "Double-click START.bat whenever you want to open the studio."
  Read-Host "Press Enter to close"
}
catch {
  Write-Host ""
  Write-Host "INSTALLATION STOPPED: $($_.Exception.Message)" -ForegroundColor Red
  Read-Host "Fix the item above, then run INSTALL.bat again"
  exit 1
}
