param([switch]$VerifyApplication)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$Host.UI.RawUI.WindowTitle = 'TP Compass - local policy workspace'
$env:LANGSMITH_TRACING = 'false'
$env:LANGCHAIN_TRACING_V2 = 'false'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
$env:PINECONE_INDEX_HOST = [Environment]::GetEnvironmentVariable('PINECONE_INDEX_HOST', 'User')
Write-Host 'TP Compass stays on this computer at http://127.0.0.1:8501.'
Write-Host 'Policies and SQLite stay in account-restricted LocalAppData, outside OneDrive.'
Write-Host 'Only generic public-source research queries reach Pinecone. Model work remains local.'
$previousKey = $env:PINECONE_API_KEY
$secret = $null
try {
    $secret = Read-Host 'Existing Pinecone API key (hidden; never paste in chat)' -AsSecureString
    $env:PINECONE_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    if ($VerifyApplication) {
        Write-Host 'Running targeted checks and the fictional-policy workflow. Progress is saved privately.'
        & $pythonPath -u -m tp_compass.verify_application
        Write-Host ('Application verification exited: ' + $LASTEXITCODE)
    }
    Write-Host 'Opening the local workspace. Keep this terminal open; press Ctrl+C to stop.'
    $agentFlag = if ($VerifyApplication) { 'true' } else { 'false' }
    & $pythonPath -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --server.enableAgentApi=$agentFlag --browser.gatherUsageStats=false
} finally {
    $env:PINECONE_API_KEY = $previousKey
    $previousKey = $null
    if ($null -ne $secret) { $secret.Dispose() }
    Remove-Variable secret -ErrorAction SilentlyContinue
}
