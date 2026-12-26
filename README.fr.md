# Saiko VRChat Creator

[English](README.md) · **Français**

Un skill pour [Claude Code](https://code.claude.com/docs/en/skills) qui vous aide à fabriquer votre propre avatar VRChat, de la référence jusqu'à Unity : tête, corps, textures, vêtements, rig, expressions, menus et version Quest. Les bases payantes ne sont pas nécessaires.

![Tête de renard aux oreilles asymétriques, générée par le skill](skills/saiko-vrchat-creator/examples/images/renard.jpg)

*Rendus réels de Blender 4.5, produits par une seule commande. C'est un volume de départ : bouche ouvrante, dents et rig restent à faire. [Reproduire cet exemple](skills/saiko-vrchat-creator/examples/README.md)*

> Préversion 0.1.0. Projet communautaire indépendant, sans lien avec VRChat, Unity, Blender ou Anthropic.

## Installer

Il faut [Claude Code](https://code.claude.com/docs/en/setup). Blender 4.2 ou plus récent est conseillé, il est gratuit. Python 3.9+ sert au catalogue vidéo. Unity vient plus tard.

1. Télécharger le ZIP :

```powershell
Invoke-WebRequest "https://github.com/saiko2003/saiko-vrchat-creator/releases/download/v0.1.0/saiko-vrchat-creator-v0.1.0.zip" -OutFile "$HOME\Downloads\saiko-vrchat-creator.zip"
```

2. Extraire :

```powershell
Expand-Archive -LiteralPath "$HOME\Downloads\saiko-vrchat-creator.zip" -DestinationPath "$HOME\Downloads\saiko-installation"
```

3. Installer pour tous vos projets :

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\Downloads\saiko-installation\saiko-vrchat-creator\scripts\install.ps1" -User
```

Pour un seul projet, remplacer `-User` par `-Project "C:\Chemin\du projet"`. Ouvrir ensuite une nouvelle session Claude Code et taper `/saiko-vrchat-creator`.

**À la main**, sous Windows, macOS ou Linux : copier le dossier `saiko-vrchat-creator` du ZIP dans `~/.claude/skills/`, ou dans `.claude/skills/` d'un projet. Le fichier doit se trouver à `skills/saiko-vrchat-creator/SKILL.md`.

**Mettre à jour** : même commande avec `-Update`. L'ancienne version est gardée dans `.claude\skills-sauvegardes\`. **Désinstaller** : `-Uninstall`. **Simuler** : `-WhatIf`.

## Trois demandes à essayer

```text
Construis la tête de mon personnage furry d'après cette image et montre-moi le résultat dans Blender.
```

```text
Vérifie mon-avatar.blend avant l'export FBX, sans rien modifier.
```

```text
Pourquoi mon avatar est rose sur Quest ?
```

Vous pouvez aussi écrire en anglais, ou avec vos mots. Le skill a trois conduites : **guidé**, une étape à la fois ; **exécution**, toujours sur une copie ; **audit**, en lecture seule.

## Ce qui a été testé

| Fonction | État |
| --- | --- |
| Tête animale paramétrable et trois vues | testé, Blender 4.5.10 |
| Audit d'un `.blend` en lecture seule | testé sur une scène saine et 19 objets défectueux |
| Motif asymétrique sans raccord visible | testé, écart mesuré aux coutures |
| Mannequin riggé avec queue, aller-retour FBX | testé, Blender 4.5.10 |
| Catalogue de 115 vidéos, filtres et page hors ligne | testé |
| Installateur PowerShell | testé, chemins avec espaces et accents |
| Audit dans Unity | **compilé seulement**, jamais exécuté dans l'éditeur |
| Choix automatique du skill, qualité des réponses | **pas encore mesuré** |
| Avatar complet envoyé dans VRChat | **pas encore testé** |

Détail et commandes : [docs/TESTS.md](docs/TESTS.md).

## Guides

- **[Débuter, ou aller vite](skills/saiko-vrchat-creator/references/parcours.md)** : l'ordre des étapes, avec le fichier obtenu à chacune
- Ateliers : [du cube à la tête](skills/saiko-vrchat-creator/examples/atelier-1-tete.md) · [texture sans raccord](skills/saiko-vrchat-creator/examples/atelier-2-texture.md) · [queue et PhysBones](skills/saiko-vrchat-creator/examples/atelier-3-queue.md)
- Modules : [référence](skills/saiko-vrchat-creator/references/a-reference.md) · [tête](skills/saiko-vrchat-creator/references/b-tete.md) · [corps](skills/saiko-vrchat-creator/references/c-corps.md) · [vêtements](skills/saiko-vrchat-creator/references/d-vetements.md) · [textures](skills/saiko-vrchat-creator/references/e-uv-textures.md) · [rig et expressions](skills/saiko-vrchat-creator/references/f-rig-expressions.md) · [Unity](skills/saiko-vrchat-creator/references/g-unity.md) · [PC et Quest](skills/saiko-vrchat-creator/references/h-plateformes.md)
- [Dépannage par symptôme](skills/saiko-vrchat-creator/references/i-depannage.md) · [Outils gratuits et payants](skills/saiko-vrchat-creator/references/outils.md) · [Menus Blender en français](skills/saiko-vrchat-creator/references/glossaire.md)
- [Catalogue vidéo](skills/saiko-vrchat-creator/references/videos.md), ou `assets/catalog/catalogue.html` dans le dossier installé, avec recherche et filtres

## Limites

- Le générateur convient aux canidés, félins et animaux à museau. Pour un humain, un style anime ou un oiseau, le skill guide la modélisation.
- Les rangs calculés dans Blender sont des estimations. Le SDK VRChat fait foi.
- Les seuils VRChat ont été relevés le 26 décembre 2026 et peuvent changer.
- Les vidéos ont été classées d'après leur titre ou leur page. Aucune n'a été visionnée.
- Seuls Windows 10 et Blender 4.5.10 ont été essayés pour la 3D.

## En cas de problème

| Symptôme | Solution |
| --- | --- |
| `/saiko-vrchat-creator` n'apparaît pas | ouvrir une nouvelle session ; vérifier que `SKILL.md` n'est pas dans un dossier en double |
| `install.ps1` est bloqué | utiliser la commande complète avec `-ExecutionPolicy Bypass`, ou copier le dossier à la main |
| « le dossier n'est pas vide » | choisir un autre `--out` : les scripts n'écrasent rien |
| Claude ne trouve pas Blender | lui donner le chemin de `blender.exe` |
| Un problème sur l'avatar | [dépannage par symptôme](skills/saiko-vrchat-creator/references/i-depannage.md) |

Pour vérifier le téléchargement, comparer cette somme au fichier `.sha256` de la [version](https://github.com/saiko2003/saiko-vrchat-creator/releases/tag/v0.1.0) :

```powershell
Get-FileHash "$HOME\Downloads\saiko-vrchat-creator.zip" -Algorithm SHA256
```

## Participer

[Contribuer et proposer une vidéo](CONTRIBUTING.md) · [Sécurité](SECURITY.md) · [Journal](CHANGELOG.md) · [Crédits](CREDITS.md)

[Licence MIT](LICENSE) pour les contributions originales uniquement. Vidéos, logiciels, documentations et marques cités restent à leurs propriétaires.
