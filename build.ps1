# Compile Bridge-Open-Claude.
# Usage :  powershell -ExecutionPolicy Bypass -File build.ps1 [-SansTests] [-SansInstallateur]
# Resultats :
#   dist\bridge-open-claude\                 (bridge-open-claude.exe + bridge-open-claude-config.exe)
#   dist\BridgeOpenClaude-Setup-x.y.z.exe    (installateur, si Inno Setup 6 est installe)

param([switch]$SansTests, [switch]$SansInstallateur)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$sortie = Join-Path $PSScriptRoot "dist\bridge-open-claude"
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# 1. Environnement isole avec les versions figees
if (-not (Test-Path $python)) {
    Write-Host "Creation de l'environnement .venv (Python 3.14)..."
    py -3.14 -m venv .venv
    if (-not $?) { throw "Impossible de creer .venv (Python 3.14 installe ?)" }
}
& $python -m pip install --quiet --upgrade pip
& $python -m pip install --quiet -r requirements-lock.txt -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Echec de l'installation des dependances" }

# 2. Tests (faux claude : ne coute rien)
if (-not $SansTests) {
    & $python -m pytest
    if ($LASTEXITCODE -ne 0) { throw "Les tests echouent : compilation annulee" }
}

# 3. On garde le bridge.toml deja personnalise dans dist (PyInstaller vide le dossier)
$configSauvee = $null
if (Test-Path "$sortie\bridge.toml") {
    $configSauvee = Join-Path $env:TEMP "bridge.toml.sauvegarde"
    Copy-Item "$sortie\bridge.toml" $configSauvee -Force
}

# 4. Compilation des deux executables (voir bridge-open-claude.spec)
$version = (& $python outils\version_info.py).Trim()
& $python -m PyInstaller --noconfirm --clean bridge-open-claude.spec
if ($LASTEXITCODE -ne 0) { throw "Echec de PyInstaller" }

if ($configSauvee) {
    Copy-Item $configSauvee "$sortie\bridge.toml" -Force
    Remove-Item $configSauvee
    Write-Host "bridge.toml existant conserve dans dist."
}

# Guides en HTML (livres avec le setup, raccourcis du menu Demarrer)
& $python outils\docs_html.py "$sortie\docs" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Echec de la conversion des guides en HTML" }
Write-Host "OK : $sortie (version $version)"

# 5. Installateur
if (-not $SansInstallateur) {
    $iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
              "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
              "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $iscc) {
        Write-Warning "Inno Setup 6 introuvable : installateur non genere (winget install JRSoftware.InnoSetup)."
    } else {
        & $iscc /Q "/DVersion=$version" installer.iss
        if ($LASTEXITCODE -ne 0) { throw "Echec d'Inno Setup" }
        Write-Host "OK : dist\BridgeOpenClaude-Setup-$version.exe"
    }
}
