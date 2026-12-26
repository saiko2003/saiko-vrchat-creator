# État des tests

Dernière exécution complète : 2026-12-26, Windows 10, Blender 4.5.10 LTS, Python 3.14.

## Automatisés

### Hors ligne, lancés par GitHub Actions

Exécutés à chaque changement sous Windows avec Python 3.9 et sous Ubuntu avec Python 3.13.

```powershell
python -m unittest discover -s tests
```

| Domaine | Vérifié |
| --- | --- |
| Catalogue | 109 vidéos de l'inventaire initial, doublons, filtres, champs inconnus, échappement HTML et Markdown, page sans ressource externe |
| Skill | YAML, longueur, fichiers cités, structure des modules, seuils identiques dans le JSON, le module H et l'outil Unity |
| Liens | liens et ancres internes, dans le dépôt puis dans l'archive extraite |
| Archive | intégrité, racine unique, reproductibilité, fonctionnement depuis un chemin avec espaces et accents |
| Installateur | installation, refus d'écraser, sauvegarde, mise à jour, retrait, `-WhatIf` |
| Confidentialité | chemins personnels, jetons, adresses |

### Blender, à lancer sur son PC

Prérequis : Blender 4.2 ou plus récent. Durée relevée : 17 secondes.

```powershell
python tests/run_blender_tests.py --blender "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
```

Dix tests sur des scènes synthétiques, dont une saine et une avec un défaut par objet :

- mesh sans UV, UV écrasés, texture manquante, image non assignée, matériau absent ;
- sommets sans poids, poids non normalisés, plus de quatre os, armature absente ou incomplète ;
- normales inversées ou incohérentes, échelle négative, échelle et rotation non appliquées ;
- `sil` vide, visèmes incomplets, modificateur avec shape keys, pose non neutre.

L'audit doit trouver exactement ces défauts, sur les bons objets, sans modifier le fichier ni lancer son script embarqué. Les tests couvrent aussi le générateur de tête, la paupière pendant tout le clignement, la peinture sans raccord, le mannequin, l'aller-retour FBX et les nombres de l'atelier 1.

Seule la version 4.5.10 a été essayée.

### Unity, compilation seule

```powershell
python tests/compile_unity_tool.py --unity "C:\Program Files\Unity\Hub\Editor\2022.3.22f1\Editor\Unity.exe"
```

L'outil et ses tests compilent avec le compilateur d'Unity 2022.3.22f1. Cela ne prouve pas qu'ils fonctionnent.

## Essais manuels

| Essai | Résultat |
| --- | --- |
| Rendus du renard, du motif, du mannequin et de l'atelier 1 | regardés, défauts corrigés |
| Page HTML du catalogue dans un navigateur Chromium | recherche, filtre, compteur et réinitialisation fonctionnent |
| Installation dans un projet vierge, puis Claude Code 2.1.346 | `/saiko-vrchat-creator` figure dans la liste des commandes ; la réponse n'a pas été testée |
| Liens des 109 vidéos initiales | 106 confirmés par oEmbed, 2 par leur page, 1 indisponible |

## À exécuter

| Test | Il faut | Commande |
| --- | --- | --- |
| Outil Unity dans l'éditeur | Unity 2022.3.22f1 et une licence active | `python tests/run_unity_tests.py --unity CHEMIN --fbx mannequin.fbx` |
| Outil Unity avec le vrai SDK VRChat | projet Avatar créé par VCC | menu `Tools > Saiko > Auditer l'avatar` |
| Choix du skill, [16 scénarios](../tests/evals/scenarios.json) | Claude Code connecté à un compte ; consomme son quota | `python tests/run_trigger_evals.py --write` |
| Qualité des réponses | lecture humaine des points `expected` | à la main |
| Avatar complet dans VRChat | compte VRChat autorisé à publier | `Build & Test` |
| Quest ou Android | appareil ou module Android de Unity | variante du module H |
| Blender 4.2 et 5.x, Linux, macOS | ces versions | `python tests/run_blender_tests.py` |

Les liens vidéo se contrôlent à part, car le résultat dépend du réseau : `catalog.py check`, ou le workflow manuel **Liens vidéo**.
