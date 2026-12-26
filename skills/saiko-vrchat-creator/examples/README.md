# Exemples

| Fichier | Contenu |
| --- | --- |
| [`renard.json`](renard.json) | paramètres du renard à oreilles asymétriques |
| [`motif-asymetrique.json`](motif-asymetrique.json) | motif 3D de l'atelier 2 |
| [Atelier 1](atelier-1-tete.md) | du cube à la tête furry |
| [Atelier 2](atelier-2-texture.md) | texture asymétrique sans raccord |
| [Atelier 3](atelier-3-queue.md) | queue, PhysBones et collision |

Lancer les commandes depuis le dossier du skill. Sous Linux ou macOS, remplacer le chemin de Blender par `blender` et les `\` par `/`.

## Le renard

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\generate_animal_head.py -- --params examples\renard.json --out sortie\renard
```

![Renard généré : face, profil, trois quarts](images/renard.jpg)

Rendus réels de Blender 4.5.10. Personnage original créé pour ce projet.

## Changer un seul paramètre

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\generate_animal_head.py -- --params examples\renard.json --muzzle-width 1.45 --out sortie\renard-large
```

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\compare_views.py -- --before sortie\renard --after sortie\renard-large --out sortie\comparaison
```

![Avant, après, différences en rouge](images/comparaison-museau.jpg)

Le museau s'élargit, donc la bouche, la truffe et l'ombre des joues changent. Il recouvre aussi le bas des yeux : au-delà de 1,3, réduire `--eye-size` ou retoucher à la main.
