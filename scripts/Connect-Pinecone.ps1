# API key is read without echo, inherited only by the local Python process and cleared afterward.
# No secret is saved to a source file, report, argument list or shell history.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$reportPath = Join-Path $projectRoot 'data\public\pinecone-connection.json'
New-Item -ItemType Directory -Path (Split-Path -Parent $reportPath) -Force | Out-Null
'{"status":"awaiting_secret","live_passed":false}' | Set-Content -LiteralPath $reportPath -Encoding utf8
$Host.UI.RawUI.WindowTitle = 'TP Compass - hidden Pinecone key entry'
Write-Host 'Stage 1/4: enter your existing Pinecone API key here, NOT in chat.'
Write-Host 'Input is hidden. The key stays only in this terminal process and its Python child.'
Write-Host 'The helper creates/reuses tp-compass-mvp: dense 1024, cosine, local embeddings.'
Write-Host 'It will preserve existing data and stop rather than upgrade your plan or enable extras.'
$previousKey = $env:PINECONE_API_KEY
$secret = $null
try {
    $secret = Read-Host 'Pinecone API key (hidden)' -AsSecureString
    $env:PINECONE_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    & $pythonPath -u -m tp_compass.connect_pinecone
    $helperExit = $LASTEXITCODE
    $report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
    if ($report.index_verified -and $report.index.host) {
        $env:PINECONE_INDEX_HOST = $report.index.host
        [Environment]::SetEnvironmentVariable('PINECONE_INDEX_HOST', $report.index.host, 'User')
        Write-Host 'Non-secret index host configured in the user environment.'
    }
    if ($helperExit -eq 0) { Write-Host 'Done. Return to Codex; verification results are saved without the key.' }
    else { Write-Host 'The helper stopped safely. Return to Codex for the actual results.' }
} catch {
    Write-Host 'Setup stopped. No key value is displayed. Return to Codex.'
} finally {
    $env:PINECONE_API_KEY = $previousKey
    $previousKey = $null
    if ($null -ne $secret) { $secret.Dispose() }
    Remove-Variable secret -ErrorAction SilentlyContinue
}
Read-Host 'Press Enter to close this setup window'
