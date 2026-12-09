# Publica el Worker y los archivos estaticos en Cloudflare.
# Uso:  npm run publicar      (antes: npx wrangler login, una sola vez)
# Archivo en ASCII a proposito: PowerShell 5.1 lee mal las tildes sin BOM.
$ErrorActionPreference = 'Stop'

$raiz = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $raiz 'backend'
$publico = Join-Path $PSScriptRoot 'public\static'

$configuracion = Get-Content (Join-Path $PSScriptRoot 'wrangler.jsonc') -Raw
if ($configuracion -match 'CAMBIAR\.onrender\.com') {
    Write-Host 'Falta poner la URL de Render en ORIGEN, dentro de cloudflare\wrangler.jsonc' -ForegroundColor Yellow
    exit 1
}

# Los nombres llevan la misma huella que calcula Django en Render: por eso DEBUG apagado.
$env:DJANGO_DEBUG = '0'
$env:DJANGO_SECRET_KEY = 'solo-para-collectstatic'
$env:DJANGO_STATIC_ROOT = $publico
Push-Location $backend
try { & '.\.venv\Scripts\python.exe' manage.py collectstatic --noinput --clear -v 0 } finally { Pop-Location }
if ($LASTEXITCODE -ne 0) { throw 'Fallo collectstatic' }
# Cloudflare comprime solo; estas copias no hacen falta.
Get-ChildItem $publico -Recurse -Include *.gz, *.br | Remove-Item -Confirm:$false

Push-Location $PSScriptRoot
try { npx wrangler deploy } finally { Pop-Location }
exit $LASTEXITCODE
