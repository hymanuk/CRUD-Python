# Setup satu langkah (Windows PowerShell 5.1 / 7+):
#   pasang Python venv + dependensi, lalu buat shortcut Desktop & Start Menu.
# Jalankan:  powershell -ExecutionPolicy Bypass -File .\setup.ps1
# Opsi:      -NoLaunch (jangan buka aplikasi di akhir)   -Remove (hapus shortcut)
param([switch]$NoLaunch, [switch]$Remove)
$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot
$Name = 'Catatan Penjualan'
$desktop = [Environment]::GetFolderPath('Desktop')
$startMenu = [Environment]::GetFolderPath('Programs')
$links = @((Join-Path $desktop "$Name.lnk"), (Join-Path $startMenu "$Name.lnk"))

if ($Remove) {
    $links | ForEach-Object { if (Test-Path $_) { Remove-Item $_ -Force; Write-Host "Dihapus: $_" } }
    exit 0
}

# 1. Python
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) {
    Write-Host 'Python belum terpasang. Mencoba memasang lewat winget...'
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    Write-Host 'Tutup jendela ini, buka lagi, lalu jalankan setup sekali lagi.'
    exit 1
}

# 2. Virtual environment + dependensi
Write-Host '[1/3] Menyiapkan virtual environment...'
if (-not (Test-Path '.venv\Scripts\python.exe')) { & $py.Source -m venv .venv }
Write-Host '[2/3] Memasang paket...'
& .\.venv\Scripts\python.exe -m pip install --upgrade pip --quiet
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { throw 'Gagal memasang paket (periksa koneksi internet).' }
$ErrorActionPreference = 'Continue'
& .\.venv\Scripts\python.exe -c "import tkinter" 2>&1 | Out-Null
$tkOk = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = 'Stop'
if (-not $tkOk) { Write-Warning 'Tkinter tidak ditemukan. Pasang ulang Python dari python.org (centang "tcl/tk").' }

# 3. Shortcut (pythonw = tanpa jendela hitam)
Write-Host '[3/3] Membuat shortcut...'
$shell = New-Object -ComObject WScript.Shell
foreach ($lnk in $links) {
    $s = $shell.CreateShortcut($lnk)
    $s.TargetPath = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
    $s.Arguments = '"' + (Join-Path $PSScriptRoot 'src\main.py') + '"'
    $s.WorkingDirectory = Join-Path $PSScriptRoot 'src'
    $s.IconLocation = (Join-Path $PSScriptRoot 'assets\icon.ico') + ',0'
    $s.Description = 'Catatan Penjualan Harian'
    $s.Save()
}
Write-Host ''
Write-Host "Selesai! Shortcut '$Name' ada di Desktop dan Start Menu."
if (-not $NoLaunch) { Start-Process $links[0] }
