# Publica el sistema desde esta PC con un tunel temporal de Cloudflare.
# Uso:  npm run tunel      (Ctrl+C para cerrar)
# Usa una base de demostracion aparte (backend\tunel.sqlite3); no toca db.sqlite3.
# Archivo en ASCII a proposito: PowerShell 5.1 lee mal las tildes sin BOM.
$ErrorActionPreference = 'Stop'

$raiz = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $raiz 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
$puerto = 8002

# 1. Buscar cloudflared (winget lo instala en Program Files y el PATH se refresca al reabrir la terminal).
$comando = Get-Command cloudflared -ErrorAction SilentlyContinue
$candidatos = @()
if ($comando) { $candidatos += $comando.Source }
$candidatos += "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe", "$env:ProgramFiles\cloudflared\cloudflared.exe"
$cloudflared = $candidatos | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $cloudflared) {
    Write-Host 'Falta cloudflared. Instalalo con:  winget install --id Cloudflare.cloudflared' -ForegroundColor Yellow
    exit 1
}
if (Get-NetTCPConnection -LocalPort $puerto -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "El puerto $puerto ya esta en uso. Cierra el tunel anterior." -ForegroundColor Yellow
    exit 1
}

function New-Clave([int]$bytes) {
    $datos = New-Object byte[] $bytes
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($datos)
    $rng.Dispose()
    return [BitConverter]::ToString($datos).Replace('-', '').ToLower()
}

# 2. Clave de los usuarios de demostracion: se crea una vez y queda solo en esta PC.
$base = Join-Path $backend 'tunel.sqlite3'
$archivoClave = Join-Path $backend 'tunel.clave'
if (-not (Test-Path $archivoClave)) {
    if (Test-Path $base) { Remove-Item $base -Confirm:$false }  # sin su clave, esa base demo no sirve
    Set-Content -Path $archivoClave -Value (New-Clave 8) -Encoding ascii
}
$clave = (Get-Content $archivoClave -TotalCount 1).Trim()

# 3. Modo produccion, solo para este proceso.
$env:RENDER_EXTERNAL_HOSTNAME = ''
$env:DATABASE_URL = ''
$env:DJANGO_DEBUG = '0'
$env:DJANGO_SECRET_KEY = New-Clave 32
$env:DJANGO_ALLOWED_HOSTS = '.trycloudflare.com,localhost,127.0.0.1'
$env:DJANGO_CSRF_ORIGENES = 'https://*.trycloudflare.com'
$env:DJANGO_DB_PATH = $base
$env:DJANGO_PRIVATE_MEDIA = Join-Path $backend 'almacen_tunel'
$env:DEMO_PASSWORD = $clave
$env:PYTHONUTF8 = '1'

$servidor = $null
Push-Location $backend
try {
    foreach ($paso in 'collectstatic --noinput -v 0', 'migrate --noinput -v 0', 'cargar_demo --si-vacia') {
        & $python manage.py $paso.Split(' ')
        if ($LASTEXITCODE -ne 0) { throw "Fallo: manage.py $paso" }
    }
    $opciones = '-m', 'waitress', "--listen=127.0.0.1:$puerto", '--threads=8',
        '--trusted-proxy=127.0.0.1', '--trusted-proxy-headers=x-forwarded-proto', 'config.wsgi:application'
    $servidor = Start-Process $python -ArgumentList $opciones -NoNewWindow -PassThru

    Write-Host ''
    Write-Host 'Usuarios:   demo-admin (panel)  y  demo-inquilino (portal)' -ForegroundColor Green
    Write-Host "Contrasena: $clave" -ForegroundColor Green
    Write-Host 'Enlace:     el que termina en trycloudflare.com, aqui abajo. Ctrl+C para cerrar.' -ForegroundColor Green
    Write-Host ''
    & $cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:$puerto"
}
finally {
    # El python.exe de un venv abre otro proceso hijo: se cierran los dos.
    if ($servidor -and -not $servidor.HasExited) { taskkill /PID $servidor.Id /T /F | Out-Null }
    Pop-Location
}
