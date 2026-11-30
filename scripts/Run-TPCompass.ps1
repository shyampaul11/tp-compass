param(
    [switch]$VerifyMilestone,
    [ValidateSet('published', 'draft', 'both')]
    [string]$Scope = 'published'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$Host.UI.RawUI.WindowTitle = 'TP Compass - hybrid retrieval hidden key entry'
Write-Host 'One configuration: Pinecone dense + managed BM25, RRF, local CPU reranking, local Qwen.'
Write-Host 'The existing tp-compass-mvp is preserved. No hosted embedding/reranking or plan upgrade.'
$previousKey = $env:PINECONE_API_KEY
$secret = $null
try {
    $secret = Read-Host 'Pinecone API key (hidden; never paste into chat)' -AsSecureString
    $env:PINECONE_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    $env:PINECONE_INDEX_HOST = [Environment]::GetEnvironmentVariable('PINECONE_INDEX_HOST', 'User')
    if ($VerifyMilestone) {
        & $pythonPath -u -m tp_compass.hybrid_run
    } else {
        & $pythonPath -u -m tp_compass.milestone2 ask --scope $Scope
    }
    $helperExit = $LASTEXITCODE
    @{ exit_code = $helperExit; finished_utc = [DateTime]::UtcNow.ToString('o') } |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $projectRoot 'data\hybrid\helper-status.json') -Encoding utf8
    Write-Host "Finished with exit code $helperExit. Return to Codex for results."
} catch {
    Write-Host 'Stopped safely; no secret value is displayed. Return to Codex.'
} finally {
    $env:PINECONE_API_KEY = $previousKey
    $previousKey = $null
    if ($null -ne $secret) { $secret.Dispose() }
    Remove-Variable secret -ErrorAction SilentlyContinue
}
Read-Host 'Press Enter to close this window'
