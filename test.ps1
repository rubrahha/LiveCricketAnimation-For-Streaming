$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 -m unittest discover -s tests -v } else { & python -m unittest discover -s tests -v }
if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
