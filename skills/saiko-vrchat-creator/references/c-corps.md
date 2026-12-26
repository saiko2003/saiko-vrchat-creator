# C. Corps, pattes, cheveux et queue

**Entrées** : tête du module B, guide de proportions.
**Résultat** : `03-corps.blend`, corps complet en pose T ou A, cheveux et queue séparés.
**Suite** : [D. Vêtements](d-vetements.md) ou [E. Textures](e-uv-textures.md).

## Deux méthodes

- **Modélisation directe** : peu de polygones dès le départ. Conseillée pour un premier avatar stylisé.
- **Sculpture puis retopologie** : plus libre, plus longue. `Sculpt Mode` avec `Remesh > Voxel` (Remaillage), puis reconstruction en quads. Le maillage sculpté ne va jamais dans VRChat.

## Opérations

1. **Torse.** Cube, `Mirror`, 8 à 12 colonnes au total. Boucles : cou, sous les bras, taille, bassin. Laisser trois boucles à la taille pour la flexion.
2. **Épaules.** Le trou du bras se place sur le côté du torse, légèrement vers le haut. 8 côtés pour un bras stylisé suffisent souvent. Relier avec `Bridge Edge Loops` (Relier les boucles d'arêtes).
3. **Bras et coudes.** Trois boucles au coude, plus serrées du côté extérieur. Plier très légèrement le coude vers l'arrière : la pose de repos guide l'IK.
4. **Mains ou pattes avant.** Un doigt = cylindre à 6 côtés, trois boucles par articulation. Compter les doigts de la référence : trois doigts et un pouce peuvent s'assigner à l'index, au majeur, à l'annulaire et au pouce. Garder la paume en quads.
5. **Coussinets.** Incruster les faces du dessous, extruder de 2 à 5 mm, arrondir. Sur Android, les peindre plutôt que les modeler.
6. **Jambes.**
   - *Plantigrade* : hanche, genou, cheville, pied au sol. Trois boucles au genou, plus une réserve à la fesse.
   - *Digitigrade* : même squelette humanoïde, car Unity n'accepte que cuisse, tibia, pied et orteils. Le « talon » haut est la cheville, le métatarse devient le pied. Exagérer d'abord la forme du maillage et garder les os proches d'une jambe humaine. Tester accroupi et assis avant d'habiller.
7. **Queue.** Tube à 8 ou 10 côtés, une boucle par os prévu et une entre deux. Base plus large que la zone d'attache pour cacher la jonction. Objet séparé pour l'instant.
8. **Cheveux.** Une courbe `Bezier` avec un profil en biseau donne une mèche. Convertir en maillage (`Object > Convert > Mesh`), supprimer les faces côté crâne. Commencer par 8 à 15 grosses mèches. Une mèche mobile demande 3 à 5 anneaux.
9. **Fourrure stylisée.** Mèches triangulaires fermées aux ruptures de silhouette : joues, poitrine, coudes, pointe de queue. Le reste se peint. Le système de poils Blender ne s'exporte pas vers VRChat.

## Symétrie et sculpture

Garder `Mirror` jusqu'à la fin de la forme. En sculpture, activer `Symmetry X`. Pour réparer une symétrie perdue : `Mesh > Symmetrize` (Symétriser), **avant** les shape keys. Faire ensuite les asymétries, sur une version numérotée.

Brosses utiles : `Grab` pour la silhouette, `Clay Strips` pour les masses, `Smooth` avec `Shift`, `Crease` pour les plis.

## Retopologie

1. Nouveau maillage avec `Mirror` et `Shrinkwrap` vers la sculpture.
2. Aimantation `Face Project`, dessin au `Poly Build` ou par extrusion.
3. Tracer d'abord les boucles des articulations, des yeux et de la bouche. Remplir ensuite.
4. Densité : visage et mains d'abord, dos et cuisses en dernier.

Un repère de départ, à ajuster : visage 35 %, corps 30 %, mains et pieds 15 %, cheveux et queue 20 % du budget de triangles. Les plafonds officiels datés sont dans [H](h-plateformes.md).

## Tester les déformations tout de suite

Ne pas attendre le rig final. Une armature provisoire et `With Automatic Weights` suffisent.

| Zone | Pose | À regarder |
| --- | --- | --- |
| Coude, genou | 120° | volume conservé, pas de pli traversant |
| Hanche | cuisse à 90° | fesse, aine, base de la queue |
| Épaule | bras le long du corps, puis levé | aisselle, clavicule |
| Doigts | poing | trois boucles lisibles par articulation |
| Queue | courbe en S | section qui s'aplatit |

`make_rigged_mannequin.py` fournit une pose assise comparable.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Coude « en paille pincée » | Ajouter une boucle de chaque côté du pli, lisser les poids |
| Jambe digitigrade tordue dans Unity | Rapprocher la rotule de l'axe hanche-cheville, plier le genou vers l'avant au repos |
| Trop de triangles | Baisser les niveaux de subdivision, puis dissoudre des boucles sur les zones rigides. `Decimate` détruit les boucles et les shape keys |
| Cheveux plats | Varier longueur et direction, garder deux ou trois mèches dominantes |
