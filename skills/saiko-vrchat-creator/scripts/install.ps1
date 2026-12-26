<#
.SYNOPSIS
Installe, met à jour ou retire le skill saiko-vrchat-creator pour Claude Code.

.DESCRIPTION
Copie le dossier du skill dans .claude/skills/ d'un projet (-Project) ou du compte (-User).
Aucun réseau, aucun droit administrateur. Rien n'est écrasé en silence : une installation présente
demande -Update, qui sauvegarde d'abord l'ancienne version dans .claude/skills-sauvegardes/.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -User
.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -Project "C:\Mes projets\Avatar été"
.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -User -Update
.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -User -Uninstall
.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -User -WhatIf
#>
[CmdletBinding(SupportsShouldProcess = $true, DefaultParameterSetName = 'User')]
param(
    [Parameter(ParameterSetName = 'Project', Mandatory = $true)][string]$Project,
    [Parameter(ParameterSetName = 'User', Mandatory = $true)][switch]$User,
    [switch]$Update,
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'
$SkillName = 'saiko-vrchat-creator'
$ManifestName = '.saiko-manifest.json'

function Fail([string]$Message) {
    [Console]::Error.WriteLine("ERREUR : $Message")
    exit 2
}

function Get-Files([string]$Root) {
    $base = (Get-Item -LiteralPath $Root -Force).FullName.TrimEnd('\', '/')
    $files = @{}
    Get-ChildItem -LiteralPath $base -Recurse -Force -File |
        Where-Object { $_.Name -ne $ManifestName -and $_.FullName -notmatch '[\\/]__pycache__[\\/]' } |
        ForEach-Object {
            $relative = $_.FullName.Substring($base.Length + 1).Replace('\', '/')
            $files[$relative] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    return $files
}

# Fichiers ajoutés, modifiés ou supprimés depuis l'installation. $null si l'état d'origine est inconnu.
function Get-LocalChanges([string]$Root) {
    $manifest = Join-Path $Root $ManifestName
    if (-not (Test-Path -LiteralPath $manifest)) { return $null }
    $known = @{}
    (Get-Content -LiteralPath $manifest -Raw -Encoding UTF8 | ConvertFrom-Json).files.PSObject.Properties |
        ForEach-Object { $known[$_.Name] = $_.Value }
    $now = Get-Files $Root
    $changes = @($now.Keys | Where-Object { $known[$_] -ne $now[$_] }) + @($known.Keys | Where-Object { -not $now.ContainsKey($_) })
    return , $changes
}

function Move-ToBackup([string]$Root, [string]$ClaudeDir) {
    # Hors de skills/, sinon Claude Code chargerait la sauvegarde comme un second skill.
    $folder = Join-Path $ClaudeDir 'skills-sauvegardes'
    New-Item -ItemType Directory -Path $folder -Force | Out-Null
    $backup = Join-Path $folder ("$SkillName-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
    Move-Item -LiteralPath $Root -Destination $backup
    return $backup
}

$source = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath (Join-Path $source 'SKILL.md'))) { Fail "SKILL.md introuvable à côté du dossier scripts. Garder le dossier $SkillName entier." }

if ($PSCmdlet.ParameterSetName -eq 'Project') {
    if (-not (Test-Path -LiteralPath $Project -PathType Container)) { Fail "le projet « $Project » n'existe pas." }
    $claude = Join-Path (Get-Item -LiteralPath $Project -Force).FullName '.claude'
}
elseif ($env:CLAUDE_CONFIG_DIR) { $claude = $env:CLAUDE_CONFIG_DIR }
elseif ($env:USERPROFILE) { $claude = Join-Path $env:USERPROFILE '.claude' }
else { $claude = Join-Path $HOME '.claude' }
$skills = Join-Path $claude 'skills'
$target = Join-Path $skills $SkillName

$exists = Test-Path -LiteralPath $target
if ($exists) {
    $item = Get-Item -LiteralPath $target -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { Fail "« $target » est un lien. Le retirer à la main pour ne pas toucher à sa cible." }
    $skillFile = Join-Path $target 'SKILL.md'
    if (-not (Test-Path -LiteralPath $skillFile) -or -not (Select-String -LiteralPath $skillFile -Pattern "^name:\s*$SkillName\s*$" -Quiet)) {
        Fail "« $target » existe mais ne contient pas ce skill. Rien n'a été modifié."
    }
    if ($item.FullName.TrimEnd('\', '/') -eq (Get-Item -LiteralPath $source).FullName.TrimEnd('\', '/')) {
        Fail 'ce script est lancé depuis la copie installée. Le lancer depuis le dossier téléchargé.'
    }
}

if ($Uninstall) {
    if (-not $exists) { Write-Output "Rien à retirer : « $target » n'existe pas."; exit 0 }
    $changes = Get-LocalChanges $target
    if ($null -eq $changes -or $changes.Count -gt 0) {
        if ($PSCmdlet.ShouldProcess($target, 'Déplacer vers les sauvegardes, car le dossier contient des fichiers personnels')) {
            $backup = Move-ToBackup $target $claude
            Write-Output "Skill retiré. Des fichiers avaient été ajoutés ou modifiés : copie conservée dans « $backup »."
        }
    }
    elseif ($PSCmdlet.ShouldProcess($target, 'Supprimer le skill installé')) {
        Remove-Item -LiteralPath $target -Recurse -Force
        Write-Output "Skill retiré de « $target »."
    }
    exit 0
}

if ($exists -and -not $Update) { Fail "le skill est déjà installé dans « $target ». Ajouter -Update pour le remplacer, avec sauvegarde." }
if (-not $exists -and $Update) { Write-Output 'Aucune version installée : installation simple.' }
if (-not $PSCmdlet.ShouldProcess($target, 'Installer le skill')) { exit 0 }

# Copie complète dans un dossier voisin, puis renommage : pas d'installation à moitié faite.
New-Item -ItemType Directory -Path $skills -Force | Out-Null
$staging = Join-Path $claude (".saiko-installation-" + [Guid]::NewGuid().ToString('N'))
$backup = $null
try {
    New-Item -ItemType Directory -Path $staging | Out-Null
    Get-ChildItem -LiteralPath $source -Force | Where-Object { $_.Name -ne $ManifestName } |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $staging -Recurse -Force }
    Get-ChildItem -LiteralPath $staging -Recurse -Directory -Force | Where-Object { $_.Name -eq '__pycache__' } |
        ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force }
    $manifest = @{ skill = $SkillName; files = (Get-Files $staging) } | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText((Join-Path $staging $ManifestName), $manifest, (New-Object Text.UTF8Encoding $false))
    if ($exists) { $backup = Move-ToBackup $target $claude }
    Move-Item -LiteralPath $staging -Destination $target
}
catch {
    $reason = $_.Exception.Message
    if ($backup -and -not (Test-Path -LiteralPath $target)) { Move-Item -LiteralPath $backup -Destination $target }
    Fail "installation interrompue, état précédent conservé. $reason"
}
finally {
    if (Test-Path -LiteralPath $staging) { Remove-Item -LiteralPath $staging -Recurse -Force }
}
if ($backup) { Write-Output "Ancienne version sauvegardée dans « $backup »." }
Write-Output "Skill installé dans « $target »."
Write-Output "Dans Claude Code, taper /$SkillName ou décrire l'avatar à créer."
exit 0
