# Jalankan aplikasi - Windows PowerShell. Tambah --cli untuk mode terminal.
Set-Location -Path $PSScriptRoot
$venv = '.\.venv\Scripts\python.exe'
if (Test-Path $venv) { $py = $venv }
else {
    $c = Get-Command python -ErrorAction SilentlyContinue
    if (-not $c) { Write-Host 'Python tidak ditemukan. Jalankan setup.ps1 dulu.'; exit 1 }
    $py = $c.Source
}
& $py .\src\main.py @args
