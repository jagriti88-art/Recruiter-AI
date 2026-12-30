$ErrorActionPreference = 'Stop'
$envPath = Join-Path (Get-Location) '.env'
if (Test-Path -LiteralPath $envPath) {
    Write-Host 'Existing .env retained.'
    exit 0
}
function New-PromptlySecret {
    $bytes = New-Object byte[] 32
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $generator.GetBytes($bytes) } finally { $generator.Dispose() }
    return ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}
$jwt = New-PromptlySecret
$db = New-PromptlySecret
@("JWT_SECRET=$jwt", "POSTGRES_PASSWORD=$db", "MATCH_ENGINE=sentence") | Set-Content -LiteralPath $envPath -Encoding ascii
Write-Host 'Created .env with random local secrets. Keep this file private.'
