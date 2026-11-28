$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$port = 8766
$python = Get-Command py -ErrorAction SilentlyContinue
if ($python) { & py -3 -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10+ required'"; if ($LASTEXITCODE -ne 0) { throw 'Python 3.10+ required' } }
else { $python = Get-Command python -ErrorAction SilentlyContinue; if (-not $python) { throw 'Install Python 3.10+ from python.org first.' }; & python -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10+ required'"; if ($LASTEXITCODE -ne 0) { throw 'Python 3.10+ required' } }
Write-Host "Control room: http://127.0.0.1:$port/admin" -ForegroundColor Cyan
Write-Host "OBS broadcast: http://127.0.0.1:$port/broadcast" -ForegroundColor Cyan
Write-Host "Real match broadcast: http://127.0.0.1:$port/live" -ForegroundColor Cyan
Write-Host 'Keep this window open. Press Ctrl+C to stop.'
if ($python.Name -eq 'py.exe' -or $python.Name -eq 'py') { & py -3 server.py --port $port } else { & python server.py --port $port }
