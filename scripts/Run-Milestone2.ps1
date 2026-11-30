param(
    [ValidateSet('run', 'ingest', 'evaluate', 'compare', 'ask')]
    [string]$Action = 'run',
    [ValidateSet('published', 'draft', 'both')]
    [string]$Scope = 'published'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$statusPath = Join-Path $projectRoot 'data\chapter-vii\helper-status.json'
$Host.UI.RawUI.WindowTitle = 'TP Compass - Milestone 2 hidden key entry'
Write-Host 'Milestone 2: existing index only; public Chapter VII sources only.'
Write-Host 'Enter the key here, never in chat. No paid judges, OpenAI or policy upload.'
$previousKey = $env:PINECONE_API_KEY
$secret = $null
try {
    $secret = Read-Host 'Pinecone API key (hidden)' -AsSecureString
    $env:PINECONE_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    $env:PINECONE_INDEX_HOST = [Environment]::GetEnvironmentVariable('PINECONE_INDEX_HOST', 'User')
    if ($Action -eq 'ask') {
        & $pythonPath -u -m tp_compass.milestone2 ask --scope $Scope
    } else {
        & $pythonPath -u -m tp_compass.milestone2 $Action
    }
    $helperExit = $LASTEXITCODE
    @{ action = $Action; exit_code = $helperExit; finished_utc = [DateTime]::UtcNow.ToString('o') } |
        ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding utf8
    Write-Host "Finished with exit code $helperExit. Return to Codex for results."
} catch {
    Write-Host 'Stopped safely. No secret value is displayed. Return to Codex.'
} finally {
    $env:PINECONE_API_KEY = $previousKey
    $previousKey = $null
    if ($null -ne $secret) { $secret.Dispose() }
    Remove-Variable secret -ErrorAction SilentlyContinue
}
Read-Host 'Press Enter to close this window'
