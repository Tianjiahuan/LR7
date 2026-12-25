param(
    [Parameter(Mandatory=$true)][string]$ModelPath,
    [Parameter(Mandatory=$true)][string]$ServerPath,
    [int[]]$Tasks
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$model = (Resolve-Path -LiteralPath $ModelPath).Path
$server = (Resolve-Path -LiteralPath $ServerPath).Path
$sha = (Get-FileHash -LiteralPath $model -Algorithm SHA256).Hash.ToLower()
if ($sha -ne '2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e') {
    throw 'Model hash differs from the frozen LR7 manifest.'
}
New-Item -ItemType Directory -Force runs | Out-Null
# Start-Process accepts one command line; quote model path (may contain spaces).
$arguments = '-m "' + $model + '" --alias Qwen/Qwen3-4B-Instruct-2507 --host 127.0.0.1 --port 8080 -ngl 0 -c 16384 -np 1 -t 6 -tb 7 --poll 0 --poll-batch 0 --cache-ram 2048 --no-kv-unified --cache-prompt --jinja'
$p = Start-Process -FilePath $server -ArgumentList $arguments -NoNewWindow -PassThru -RedirectStandardOutput runs/server.stdout.log -RedirectStandardError runs/server.stderr.log
try {
    $ready = $false
    for ($n=0; $n -lt 90; $n++) {
        if ($p.HasExited) { throw 'llama-server exited before health check.' }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8080/health' -TimeoutSec 3
            if ($response.StatusCode -eq 200) { $ready=$true; break }
        } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw 'Model server did not become ready.' }
    if ($Tasks.Count -gt 0) {
        & python batch.py --group formal --tasks @Tasks
    } else {
        & python eval.py --version all --runs 3
    }
    if ($LASTEXITCODE -ne 0) { throw 'Evaluation interrupted; completed episodes remain saved.' }
} finally {
    if (-not $p.HasExited) { Stop-Process -Id $p.Id }
}
& python dashboard.py
& python checkpoint.py
& python audit_traces.py
