# On Windows, only the provisioning user on this machine can decrypt the initial password.
param([switch]$Show)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Join-Path $PSScriptRoot '..')
try {
    $store = Join-Path (Get-Location) 'data/private'
    $file = Join-Path $store 'initial.dpapi'
    if ($Show) {
        $secret = Get-Content -LiteralPath $file -Raw | ConvertTo-SecureString
        (New-Object System.Net.NetworkCredential('admin', $secret)).Password
        return
    }
    if ((Test-Path -LiteralPath "$store/admin.json") -or (Test-Path -LiteralPath $file)) {
        throw 'Already configured. Use python -m dashboard.admin_auth to rotate.'
    }
    [void][System.IO.Directory]::CreateDirectory($store)
    $bytes = New-Object byte[] 24
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    $password = [Convert]::ToBase64String($bytes)
    $protected = ConvertFrom-SecureString (ConvertTo-SecureString $password -AsPlainText -Force)
    [System.IO.File]::WriteAllText($file, $protected)
    $password | python -c "import sys; from dashboard.admin_auth import provision; provision(sys.stdin.readline().strip())"
    if ($LASTEXITCODE -ne 0) {
        Remove-Item -LiteralPath $file
        throw 'Account provisioning failed'
    }
    Write-Output 'Admin initialized. Use -Show in a private terminal to view the initial password.'
} finally {
    Pop-Location
}
