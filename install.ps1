# Sets up the helper for Firefox on Windows and packs the extension. Safe to run
# again: that also updates yt-dlp. Needs no admin rights.
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

function Test-Python($command, $arguments) {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) { return $false }
    & $command @arguments -c "import sys; sys.exit(sys.version_info < (3, 10))"
    return $LASTEXITCODE -eq 0
}

$venv = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venv)) {
    if (Test-Python "python" @()) { & python -m venv .venv }
    elseif (Test-Python "py" @("-3")) { & py -3 -m venv .venv }
    else { throw "Python 3.10 or newer is needed: https://www.python.org/downloads/" }
    if ($LASTEXITCODE -ne 0) { throw "Couldn't create a virtual environment." }
}

Write-Host "Installing yt-dlp into $PSScriptRoot\.venv"
& $venv -m pip install --quiet --disable-pip-version-check --upgrade yt-dlp
if ($LASTEXITCODE -ne 0) { throw "Couldn't install yt-dlp." }
& $venv register.py
if ($LASTEXITCODE -ne 0) { throw "Couldn't register the helper." }

$config = Join-Path $HOME ".config\video-summary\config.json"
if (-not (Get-Command claude -ErrorAction SilentlyContinue) -and -not (Test-Path -LiteralPath $config)) {
    Write-Host "Claude Code was not found: choose another model provider as described in README.md."
}
