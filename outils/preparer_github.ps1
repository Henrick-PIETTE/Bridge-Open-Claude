# Prepare un dossier a deposer a la main sur GitHub (voir docs\publier-une-version.md).
# Usage : powershell -ExecutionPolicy Bypass -File outils\preparer_github.ps1 [-Destination <dossier>]
#
#   <Destination>\depot\    fichiers du depot (suivis par git + nouveaux non ignores),
#                           sans CLAUDE.md ; bridge.toml et opencode.json remplaces par des exemples
#   <Destination>\release\  setup + empreinte SHA-256 + notes de version (extraites du CHANGELOG)
#
# Ce script ne contient que de l'ASCII (Windows PowerShell 5.1 lit les scripts sans BOM en ANSI).

param([string]$Destination = "")

$ErrorActionPreference = "Stop"
$racine = Split-Path -Parent $PSScriptRoot
if (-not $Destination) { $Destination = Join-Path (Split-Path -Parent $racine) "Bridge-Open-Claude-GitHub" }
$marqueur = Join-Path $Destination ".prepare-par-bridge-open-claude"
$utf8 = New-Object System.Text.UTF8Encoding($false)

function Write-Texte([string]$chemin, [string]$texte) {
    [IO.File]::WriteAllText($chemin, $texte, $utf8)
}

# 1. Dossier de destination : on ne vide QUE un dossier cree par ce script
if (Test-Path $Destination) {
    if (-not (Test-Path $marqueur)) {
        throw "$Destination existe deja et n'a pas ete cree par ce script : choisir un autre -Destination."
    }
    Remove-Item -Recurse -Force (Join-Path $Destination "depot"), (Join-Path $Destination "release") -ErrorAction SilentlyContinue
}
$depot = Join-Path $Destination "depot"
$release = Join-Path $Destination "release"
New-Item -ItemType Directory -Force $depot, $release | Out-Null
Write-Texte $marqueur "Dossier genere par outils\preparer_github.ps1 (peut etre vide et regenere)."

# 2. Fichiers du depot
Push-Location $racine
try {
    $fichiers = git -c core.quotepath=off ls-files --cached --others --exclude-standard
    if ($LASTEXITCODE -ne 0) { throw "git ls-files a echoue" }
} finally { Pop-Location }

$exclus = @("CLAUDE.md")
$copies = 0
foreach ($f in $fichiers) {
    if ($exclus -contains $f) { continue }
    $source = Join-Path $racine $f
    if (-not (Test-Path $source -PathType Leaf)) { continue }   # supprime mais pas encore commite
    $cible = Join-Path $depot $f
    New-Item -ItemType Directory -Force (Split-Path -Parent $cible) | Out-Null
    Copy-Item $source $cible
    $copies++
}

# 3. Reglages de developpement -> exemples sans chemin personnel
$toml = Join-Path $depot "bridge.toml"
if (Test-Path $toml) {
    $t = [IO.File]::ReadAllText($toml, $utf8)
    $t = [regex]::Replace($t, "(?m)^dossier_par_defaut\s*=.*$", "dossier_par_defaut = 'D:\MonProjet'")
    Write-Texte $toml $t
}
$oc = Join-Path $depot "opencode.json"
if (Test-Path $oc) {
    $t = [IO.File]::ReadAllText($oc, $utf8)
    $t = [regex]::Replace($t, '"command":\s*\[[^\]]*\]',
        '"command": ["C:\\chemin\\vers\\Bridge-Open-Claude\\dist\\bridge-open-claude\\bridge-open-claude.exe"]')
    Write-Texte $oc $t
}
Write-Host "depot   : $copies fichiers -> $depot"

# 4. Recherche de traces personnelles
$traces = @($env:USERNAME, $racine, (Split-Path -Parent $racine)) | Where-Object { $_ } | Select-Object -Unique
# (LICENSE exclu : le nom de l'auteur y figure volontairement)
$alertes = Get-ChildItem -Recurse -File $depot | Where-Object { $_.Name -ne "LICENSE" } | Select-String -SimpleMatch -Pattern $traces -List
foreach ($a in $alertes) {
    Write-Warning ("trace personnelle possible : {0} (ligne {1}) : {2}" -f
        $a.Path.Substring($depot.Length + 1), $a.LineNumber, $a.Line.Trim())
}

# 5. Release : setup, empreinte, notes de version
$version = (& (Join-Path $racine ".venv\Scripts\python.exe") (Join-Path $racine "outils\version_info.py")).Trim()
$setup = Join-Path $racine "dist\BridgeOpenClaude-Setup-$version.exe"
if (Test-Path $setup) {
    Copy-Item $setup $release
    $hash = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
    Write-Texte (Join-Path $release "BridgeOpenClaude-Setup-$version.exe.sha256.txt") `
        "$hash  BridgeOpenClaude-Setup-$version.exe`n"
    Write-Host "release : setup $version (SHA-256 $hash)"
} else {
    Write-Warning "setup absent ($setup) : lancer build.ps1 d'abord."
}

$changelog = [IO.File]::ReadAllText((Join-Path $racine "CHANGELOG.md"), $utf8)
$m = [regex]::Match($changelog, "(?ms)^## \[" + [regex]::Escape($version) + "\][^\n]*\n(.*?)(?=^## |\z)")
if ($m.Success) {
    # liens relatifs (docs/...) : inutilisables dans une release -> texte simple
    $notes = $m.Groups[1].Value.Trim() -replace "\[([^\]]+)\]\((?!https?:)[^)]*\)", '$1'
    Write-Texte (Join-Path $release "notes-de-version.md") ($notes + "`n")
    Write-Host "release : notes-de-version.md"
} else {
    Write-Warning "section [$version] absente de CHANGELOG.md"
}

Write-Host ""
Write-Host "Pret : $Destination"
