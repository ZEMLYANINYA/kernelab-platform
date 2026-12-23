#requires -Version 7
# Write .env with independent random secrets. Refuses to overwrite.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root '.env'
if (Test-Path $target) { throw '.env already exists; delete it yourself to regenerate.' }
$lines = Get-Content (Join-Path $root '.env.example') | ForEach-Object {
    if ($_ -match '=$') {
        $bytes = [System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32)
        $_ + [System.Convert]::ToHexString($bytes).ToLowerInvariant()
    } else { $_ }
}
Set-Content -Path $target -Value $lines -Encoding utf8NoBOM
Write-Output 'Wrote .env'
