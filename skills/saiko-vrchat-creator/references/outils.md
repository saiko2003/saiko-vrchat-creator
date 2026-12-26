# Outils du skill

Remplacer `BLENDER` par le chemin de l'exécutable, par exemple `& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"` dans PowerShell. Lancer depuis le dossier du skill, ou donner des chemins complets. Ajouter `--help` après `--` affiche l'aide.

Tous les scripts exigent un dossier `--out` neuf ou vide et n'écrasent rien.

| Script | Rôle | Modifie la source |
| --- | --- | --- |
| `scripts/blender/generate_animal_head.py` | tête stylisée paramétrable, texture, 3 vues | non, nouveau fichier |
| `scripts/blender/compare_views.py` | planche avant, après, différences | non |
| `scripts/blender/audit_scene.py` | audit JSON et Markdown | non, empreinte vérifiée |
| `scripts/blender/paint_pattern.py` | motif 3D sans raccord, guide UV, damier | non, travaille sur une copie |
| `scripts/blender/make_rigged_mannequin.py` | armature humanoïde, queue, FBX | non, nouveau fichier |
| `scripts/blender/fbx_roundtrip.py` | export FBX, réimport, comparaison | non |
| `scripts/catalog/catalog.py` | filtrer et générer le catalogue vidéo | seulement l'index avec `build` |
| `assets/unity/Editor/SaikoAvatarAudit.cs` | audit Unity | non |

## Commandes

```text
BLENDER -b --factory-startup --python scripts/blender/generate_animal_head.py -- --params examples/renard.json --out sortie/renard
BLENDER -b --disable-autoexec avatar.blend --python scripts/blender/audit_scene.py -- --collection Avatar --out sortie/audit
BLENDER -b --disable-autoexec avatar.blend --python scripts/blender/fbx_roundtrip.py -- --collection Avatar --out sortie/fbx
python scripts/catalog/catalog.py filter --step E --language fr --limit 3
```

- `--disable-autoexec` est obligatoire pour tout fichier reçu : il bloque les scripts embarqués.
- `--engine CYCLES` permet un rendu sans GPU, plus lent. `--no-render` évite les rendus.
- Dans une session Blender ouverte, `Scripting > Open > Run Script` ne transmet pas d'options. Préférer la ligne de commande.

## Audit Blender

Codes de sortie : 0 rapport écrit, 2 commande incorrecte, 3 seuil `--fail-on` atteint, 4 données changées pendant l'audit.

Lire la colonne « Faux positif possible » avant de corriger. Limites connues :

- os humanoïdes reconnus par leur nom anglais ; Unity peut les accepter sous un autre nom ;
- bords ouverts normaux sur paupières, cheveux et vêtements ;
- maillage évalué avec les réglages de la vue, pas ceux du rendu ;
- îlots UV superposés et déformations en pose non contrôlés.

## Audit Unity

1. Copier `SaikoAvatarAudit.cs` dans `Assets/Editor/` du projet Unity. Rien d'autre à installer.
2. Sélectionner la racine de l'avatar.
3. `Tools > Saiko > Auditer l'avatar`. Boutons `Copier` et `Enregistrer…` pour le rapport.
4. Pour retirer l'outil, supprimer le fichier.

Sans SDK, il contrôle rig, références, matériaux et maillages, et le signale. Il ne lance ni build, ni envoi. État des tests : compilé contre Unity 2022.3.22f1. Exécution et comportement avec le vrai SDK à confirmer.

## Catalogue

Ouvrir `assets/catalog/catalogue.html` dans un navigateur : recherche, filtres, hors ligne. Sans Python, lire [videos.md](videos.md).

Prérequis : Python 3.9 ou plus récent. Blender contient son propre Python : `BLENDER -b --python` n'est pas nécessaire pour le catalogue.

## Autres logiciels

| Gratuit | Usage |
| --- | --- |
| Blender | modélisation, UV, peinture, rig |
| Krita | peinture 2D |
| Unity Personal, VCC, SDK VRChat | assemblage et test |
| Modular Avatar, VRCFury, Av3Emulator | assemblage non destructif, essai |

| Payant, facultatif | Usage | Alternative gratuite |
| --- | --- | --- |
| Substance Painter | textures par matériaux | peinture Blender, Krita |
| Marvelous Designer | vêtements simulés | modélisation, sculpture Blender |
| ZBrush | sculpture | mode Sculpt de Blender |
| Auto-Rig Pro | rig | armature du skill, Rigify adapté |

Vérifier prix et licences sur les sites des éditeurs.
