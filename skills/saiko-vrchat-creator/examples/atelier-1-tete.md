# Atelier 1. Du cube à la tête furry

**But** : une tête avec museau, oreilles et yeux qui clignent, modelée à la main.
**Départ** : Blender 4.5, `File > New > General`. Aucun fichier à télécharger.
**Durée indicative** : une à deux heures pour un premier essai.

![Résultat de l'atelier 1 : face, trois quarts, yeux fermés](images/atelier-1.jpg)

Cette image vient des étapes ci-dessous, rejouées par un script de test. Les nombres annoncés sont mesurés dans Blender 4.5.10.

## Étapes

### 1. Le crâne

1. Supprimer la lumière et la caméra si elles gênent. Sélectionner le cube. Panneau `F9` ou `N` : taille **0,30 m**, position (0, 0, 0).
2. Modificateur `Subdivision Surface` (Surface de subdivision), niveau **2**. L'appliquer avec `Ctrl+A` sur le modificateur.

**Résultat** : 96 faces carrées, hauteur 0,252 m. Activer `Viewport Overlays > Statistics` pour lire le nombre de faces.

### 2. La symétrie

1. Vue de face (`1`), rayons X (`Alt+Z`). `Tab`, mode faces (`3` du clavier principal).
2. Sélectionner la moitié à gauche de l'écran (X négatif), soit **48 faces**. `X > Faces`.
3. Modificateur `Mirror` (Miroir), axe X, `Clipping` coché.

**Résultat** : la tête paraît entière, mais seule la moitié est éditable.

### 3. Le museau

1. Le personnage regarde vers -Y. Sélectionner sur la demi-tête les **4 faces** avant situées sous la ligne du milieu : deux colonnes, deux rangées.
2. `E`, `Y`, `-0.05`, `Entrée`. Réduire à environ 75 % avec `S`, puis ramener les sommets centraux sur X = 0 (`Clipping` les retient).
3. Recommencer : `E`, `Y`, `-0.045`, puis réduire à 70 %.
4. Ajouter un second `Subdivision Surface`, niveau 1, sans l'appliquer. `Object > Shade Smooth`.

**Résultat** : pointe du museau vers Y = -0,22. En vue de profil (`3` du pavé numérique), un museau conique. Pas de faces au milieu du museau : l'extrusion n'en crée pas quand `Mirror` et `Clipping` sont actifs.

### 4. L'œil et les paupières

1. `Shift+A > Mesh > UV Sphere` : 24 segments, 12 anneaux, rayon **0,032**, position (0,05 ; -0,088 ; 0,035), rotation X 90°.
2. Deux matériaux : blanc, puis noir sur les anneaux avant pour la pupille.
3. **Paupière haute** : nouvelle UV Sphere au même endroit, rayon **0,0346** (8 % de plus), sans rotation. Supprimer la moitié basse.
4. Curseur 3D au centre de l'œil, pivot `3D Cursor`. En `Edit Mode`, `A`, `R`, `X`, faire tourner de **35°** pour ouvrir l'œil vers le haut.
5. `Object Data > Shape Keys` (Clés de forme) : `+` pour `Basis`, `+` pour `Blink`. Sur `Blink`, en `Edit Mode`, faire tourner de 35° en sens inverse.
6. **Paupière basse** : même méthode, moitié haute supprimée, angles opposés.
7. Sur l'œil et les paupières, `Mirror` avec la tête comme `Mirror Object`.

**Résultat** : `Blink` à 1 ferme l'œil. À **0,5**, les paupières restent devant le globe.

### 5. Oreilles et truffe

1. Cône à 8 côtés, rayon 0,045, hauteur 0,13, position (0,065 ; 0,01 ; 0,15), rotation Y 16°. L'aplatir en Y à 45 %. `Mirror` avec la tête pour objet.
2. Truffe : UV Sphere de rayon 0,017 à la pointe du museau.
3. Enregistrer sous `02-tete.blend`.

## Vérifier

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --disable-autoexec 02-tete.blend --python scripts\blender\audit_scene.py -- --out sortie\audit-atelier1
```

Alertes attendues et normales ici : UV hors sujet à ce stade, bords ouverts des paupières et de la demi-tête avec `Mirror`, modificateurs actifs avec shape keys. À corriger : toute alerte `NORMALES_`.

## Variantes

- **Chat** : une seule extrusion du museau, 0,03 m, réduite à 85 %. Oreilles plus larges, écartées de 25°.
- **Loup** : museau de 0,06 puis 0,06 m, réduction à 80 %. Yeux plus petits.
- **Asymétrie** : appliquer `Mirror` sur l'oreille, puis plier la pointe d'une seule.
- **Yeux expressifs** : ajouter `Happy` (paupière basse remontée) et `Wide` (deux paupières écartées de 10° de plus).
- **Version rapide** : `generate_animal_head.py` donne une tête plus poussée à comparer avec la sienne.

## Exercice de dépannage

Refaire l'œil avec **une seule** paupière qui descend de 70°. `Blink` à 0 et à 1 semble correct. Mettre 0,5 : l'œil traverse la paupière. Pourquoi ?

<details>
<summary>Solution</summary>

Une shape key déplace chaque sommet en ligne droite, pas sur un arc. À mi-course, la paupière passe à 1,08 × cos(35°) = 0,88 fois le rayon de l'œil : elle est à l'intérieur. Avec deux paupières de 35°, on obtient 1,08 × cos(17,5°) = 1,03 : elle reste dehors. Autres solutions : paupière plus écartée, ou clé intermédiaire à 0,5.

</details>

## Vidéos en complément

L'atelier se termine sans elles. Contenu décrit d'après les chapitres publiés, non visionné.

- [Simple Avatar Creation (From Scratch!)](https://www.youtube.com/watch?v=_iDQ4fyFBcs&t=312s), chapitre « Modeling », en anglais.
- [How I Made This 3D Furry Avatar](https://www.youtube.com/watch?v=n5IGTFDMOv0&t=11s), création de la base, démonstration.
- [How to Make Hands (and some extras)](https://www.youtube.com/watch?v=MPEi9e5dpm8&t=4558s), dents et langue, en anglais.

**Suite** : [atelier 2](atelier-2-texture.md), ou module [B. Tête](../references/b-tete.md) pour la bouche ouvrante.
