$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
function Run([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $exe $arguments" }
}
# Separate environment, so teammates' existing .venv is not altered.
if (-not (Test-Path '.venv-r2\Scripts\python.exe')) {
    Run 'py' @('-3.11', '-m', 'venv', '.venv-r2')
}
$python = Join-Path $projectRoot '.venv-r2\Scripts\python.exe'
Run $python @('-m', 'pip', 'install', '--upgrade', 'pip')
Run $python @('-m', 'pip', 'install', 'torch==2.7.1', '--index-url', 'https://download.pytorch.org/whl/cu128')
Run $python @('-m', 'pip', 'install', '-r', 'requirements.txt')
Run $python @('-c', 'from src.baseline.train_t5 import gpu_check; gpu_check()')
Run $python @('-m', 'pytest', '-q', 'tests/baseline')
Write-Host 'CUDA environment ready. Use .venv-r2\Scripts\python.exe for all commands.'
