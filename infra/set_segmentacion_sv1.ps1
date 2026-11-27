# set_segmentacion_sv1.ps1
# F-074: enciende o apaga EN CALIENTE la segmentacion de PDF multipagina de sv1
# (un documento por albaran, decidido por Gemini). NO lo ejecuta ningun agente.
#
#   . .\00_vars.ps1
#   . .\00_capps_vars.ps1
#   .\set_segmentacion_sv1.ps1                        # enciende con gemini-4-argon (D7)
#   .\set_segmentacion_sv1.ps1 -Modelo gemini-3.7-flash
#   .\set_segmentacion_sv1.ps1 -Apagar                # vuelve al troceo por paginas
#
# Encender: secreto de la app gemini-key -> secreto YA existente GEMINI-API-KEY
# de Key Vault (el de sv2 y sv5; no se crea ninguno), GEMINI_API_KEY=secretref,
# SEGMENTACION_ENABLED=true y SEGMENTACION_MODELO. Cada cambio crea una revision
# nueva (modo SINGLE). Despues RELEE la app y ensena los valores; de la clave
# solo dice a que secreto apunta, NUNCA su valor.
param(
    [switch] $Apagar,
    [string] $Modelo = "gemini-4-argon"
)

$ErrorActionPreference = "Continue"
$env:AZURE_CORE_ONLY_SHOW_ERRORS = "true"

if (-not $Global:APPS) { . (Join-Path $PSScriptRoot "00_vars.ps1") }
if (-not $Global:MI_ID -or -not $Global:KV_URI) { throw "Falta `$MI_ID o `$KV_URI. Haz:  . .\00_capps_vars.ps1" }
$RG = [string]$Global:RG
$App = [string]$Global:APPS["sv1"]
$fallos = @()

az containerapp revision set-mode -n $App -g $RG --mode single | Out-Null
if ($Apagar) {
    $vars = @("SEGMENTACION_ENABLED=false")
} else {
    if (-not $Modelo.Trim()) { throw "-Modelo vacio." }
    $ref = "keyvaultref:$($Global:KV_URI)/secrets/GEMINI-API-KEY,identityref:$($Global:MI_ID)"
    Write-Host "`n-> $App : secreto gemini-key -> Key Vault GEMINI-API-KEY" -ForegroundColor Cyan
    az containerapp secret set -n $App -g $RG --secrets "gemini-key=$ref" | Out-Null
    if ($LASTEXITCODE -ne 0) { $fallos += "secret set (exit $LASTEXITCODE)" }
    $vars = @("GEMINI_API_KEY=secretref:gemini-key", "SEGMENTACION_ENABLED=true", "SEGMENTACION_MODELO=$Modelo")
}
Write-Host "-> $App : $($vars -join '  ')" -ForegroundColor Cyan
az containerapp update -n $App -g $RG --set-env-vars @vars | Out-Null
if ($LASTEXITCODE -ne 0) { $fallos += "update (exit $LASTEXITCODE)" }

function Leer($campo, $nombre) {
    az containerapp show -n $App -g $RG `
        --query "properties.template.containers[0].env[?name=='$nombre'].$campo | [0]" -o tsv 2>$null
}
Write-Host "`nComprobacion (lo que quedo en $App):" -ForegroundColor Yellow
$activa = Leer "value" "SEGMENTACION_ENABLED"
$modeloLeido = Leer "value" "SEGMENTACION_MODELO"
$secreto = Leer "secretRef" "GEMINI_API_KEY"
Write-Host "  SEGMENTACION_ENABLED = '$activa'"
Write-Host "  SEGMENTACION_MODELO  = '$modeloLeido'"
Write-Host "  GEMINI_API_KEY       -> secreto '$secreto' (valor no se ensena)"
$esperada = if ($Apagar) { "false" } else { "true" }
if ($activa -ne $esperada) { $fallos += "SEGMENTACION_ENABLED='$activa' (esperado '$esperada')" }
if (-not $Apagar) {
    if ($modeloLeido -ne $Modelo) { $fallos += "SEGMENTACION_MODELO='$modeloLeido' (esperado '$Modelo')" }
    if ($secreto -ne "gemini-key") { $fallos += "GEMINI_API_KEY no apunta a gemini-key" }
    Write-Host "  En el log de sv1, al arrancar: 'segmentacion=ACTIVA modelo=$Modelo'." -ForegroundColor DarkGray
}
if ($fallos.Count) { Write-Host "`nREVISAR: $($fallos -join ', ')" -ForegroundColor Red; exit 1 }
$texto = if ($Apagar) { "apagada" } else { "encendida" }
Write-Host "`nSegmentacion de sv1 $texto." -ForegroundColor Green
