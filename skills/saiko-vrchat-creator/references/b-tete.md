# B. Construire la tête

**Entrées** : volume du module A, images de référence alignées.
**Résultat** : `02-tete.blend`, tête en quads avec yeux, paupières, bouche ouvrante, dents, langue et oreilles.
**Suite** : [C. Corps](c-corps.md), ou [E. Textures](e-uv-textures.md) pour un buste seul.
**Pratique** : [atelier 1](../examples/atelier-1-tete.md).

## Principe : des boucles autour de ce qui bouge

Une expression déforme bien quand les arêtes tournent autour des orifices. Prévoir :

- trois boucles concentriques au minimum autour de chaque œil ;
- trois boucles autour des lèvres, dont une à l'intérieur ;
- une boucle qui part de l'aile du nez, contourne la bouche et passe sous le menton ;
- des quads dans ces zones. Placer les sommets à cinq arêtes sur le crâne ou la joue, loin des plis.

## Opérations

1. **Base.** `Shift+A > Mesh > Cube`. Ajouter `Subdivision Surface` niveau 2, puis l'appliquer : le cube devient une sphère en quads. Supprimer la moitié en X négatif. Ajouter `Mirror` (Miroir) sur X, cocher `Clipping` et `Merge`.
2. **Crâne.** En vue de face puis de profil, placer les sommets sur la silhouette avec `G` et l'édition proportionnelle (`O`).
3. **Museau.** Sélectionner les faces avant sous la ligne des yeux. `E` pour extruder vers -Y, `S` pour rétrécir. Deux ou trois extrusions courtes valent mieux qu'une longue. Ajouter une boucle (`Ctrl+R`) à la base du museau, une à mi-longueur.
4. **Yeux.** Créer d'abord les globes : une `UV Sphere` par œil, pôle vers l'avant. Sur la tête, `I` (Inset Faces, Incruster les faces) deux fois sur les faces de l'œil, supprimer le centre, puis poser le bord sur le globe avec l'aimantation `Face Project` ou `Shrinkwrap`.
5. **Paupières.** Extruder le bord vers l'intérieur sur 2 à 4 mm : l'épaisseur évite un trou visible. Garder deux boucles serrées sur le bord.
6. **Bouche.** Tracer la fente avec une boucle existante, incruster, supprimer les faces de la fente. Extruder les lèvres vers l'intérieur, puis agrandir en poche fermée. Modeler la bouche légèrement ouverte (3 à 5 mm) facilite les visèmes.
7. **Dents et langue.** Dents : une rangée haute et une basse, simples et séparées. Crocs : cônes à 6 côtés. Langue : cube allongé, 3 à 5 boucles en longueur. Les garder dans des objets distincts jusqu'au rig.
8. **Oreilles.** Partir d'un anneau de la tête ou d'un plan subdivisé. Base large, face avant creusée, pointe fermée. Trois boucles en hauteur au minimum si l'oreille doit bouger. Une oreille asymétrique se fait après application du miroir, ou dans un objet séparé.
9. **Finition.** Appliquer `Mirror` seulement une fois la symétrie validée. Puis `Mesh > Normals > Recalculate Outside` (`Shift+N`, Recalculer à l'extérieur).

## Trois variantes

| Point | Humain | Anime | Furry |
| --- | --- | --- | --- |
| Profil | nez, lèvres, arcade marqués | nez et lèvres presque plats | museau, truffe, stop entre front et museau |
| Yeux | globes sphériques dans l'orbite | grands, peu bombés, souvent un plan courbe | sphères aplaties orientées vers l'extérieur |
| Bouche | boucles complètes des lèvres | fente fine, coins mobiles | coins loin sur le côté, suivent le museau |
| Oreilles | cartilage simplifié | souvent cachées | mobiles, avec os dédiés |
| Contrôle utile | profil | trois quarts, la face trompe | profil et trois quarts |

Un œil aplati ne peut pas tourner comme une sphère : le centre de rotation est au centre de la sphère d'origine. Prévoir un iris qui glisse par shape key, ou limiter l'angle du regard.

## Contrôles visuels

- Silhouette : comparer face et profil à la référence.
- `Viewport Overlays > Face Orientation` (Orientation des faces) : tout l'extérieur en bleu.
- Fermeture des yeux : créer une shape key `Blink` et tester 0, **0,5** et 1. À mi-course, une paupière traverse souvent le globe, car chaque sommet se déplace en ligne droite et non sur un arc. Écarter un peu plus la paupière ou partager la course entre haut et bas.
- Bouche ouverte en grand : l'intérieur reste fermé, sans voir l'arrière du crâne.
- Rotation lente en trois quarts : pas de bosse à la jonction du museau.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Trou au milieu du visage | `Clipping` désactivé : replacer les sommets centraux à X = 0, puis `Merge by Distance` |
| Museau pincé | Trop peu de boucles à la base : en ajouter une et adoucir |
| Regard divergent | Aligner les pupilles sur un point devant le visage, pas sur l'axe du globe |
| Trous dans Unity, rien dans Blender | Faces inversées : `Recalculate Outside`. L'audit les signale |
| Sourcils ou truffe flottants | Les poser avec `Shrinkwrap`, puis appliquer sur une copie |

## Ce que fait le script

`generate_animal_head.py` produit crâne, museau, oreilles, yeux, paupières avec `Blink`, `Happy`, `Wide`, truffe, trait de bouche et mèches. Il ne crée **ni bouche ouvrante, ni dents, ni langue**. Les étapes 6 et 7 restent manuelles. Les parties sont des objets séparés, plus faciles à modifier et à remplacer.
