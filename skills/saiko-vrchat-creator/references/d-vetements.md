# D. Sweat et accessoires

**Entrées** : corps validé en déformation, armature du module F ou provisoire.
**Résultat** : `04-tenue-edition.blend` (modificateurs conservés) et `04-tenue-export.blend` (copie préparée).
**Suite** : [E. Textures](e-uv-textures.md), puis [G. Unity](g-unity.md) pour le toggle.

## Fabriquer un sweat

1. Dupliquer dans un nouvel objet les faces du torse et des bras : en `Edit Mode`, `Shift+D`, puis `P > Selection`.
2. Élargir avec `Alt+S` de 8 à 20 mm. Supprimer les détails du corps qui se voient sous le tissu.
3. Tirer l'ourlet et les poignets. Fermer les bords avec deux boucles serrées.
4. Ajouter `Solidify` (Solidifier), 3 à 6 mm. L'épaisseur ne sert qu'aux bords visibles : pour économiser, extruder seulement l'encolure, l'ourlet et les poignets vers l'intérieur.
5. Capuche : demi-sphère ouverte, épaisse, posée derrière le cou. La raccorder à l'encolure.
6. Plis : quelques-uns, dessinés aux coudes, aux aisselles et à la taille. Les autres se peignent.

Ordre conseillé des modificateurs dans la version éditable : `Mirror`, `Solidify`, `Subdivision Surface`, `Armature`.

## Transférer les poids

1. Vêtement et corps dans la même pose de repos, échelles appliquées.
2. Sélectionner le vêtement. Ajouter `Data Transfer` (Transfert de données). Source : le corps.
3. Cocher `Vertex Data > Vertex Groups`. Mapping : `Nearest Face Interpolated`.
4. `Generate Data Layers`, puis appliquer le modificateur sur la copie.
5. Ajouter `Armature`, vers la même armature que le corps.
6. `Weight Paint > Weights > Limit Total` à 4, puis `Normalize All` (Tout normaliser).

Corriger ensuite à la main : les faces entre les jambes copient souvent la jambe opposée, et les manches larges copient le torse.

L'extension gratuite [Robust Weight Transfer](https://github.com/sentfromspacevr/robust-weight-transfer) peut mieux gérer les vêtements amples. Elle est tierce : lire sa page avant de l'installer.

Accessoire rigide (boucle, collier, lunettes) : 100 % du poids sur un seul os.

## Supprimer les intersections

Dans cet ordre, car chaque étape coûte moins que la suivante :

1. **Poids identiques** au corps dans la zone qui traverse. C'est la cause la plus fréquente.
2. **Distance** : écarter localement le tissu avec `Alt+S`.
3. **Cacher le corps** : une shape key `Corps_reduit_sweat` rentre la peau de 5 à 10 mm sous le tissu. L'activer dans le même toggle que le sweat.
4. **Supprimer les faces** cachées, seulement si le vêtement ne s'enlève jamais.
5. **Shape key corrective** sur le vêtement pour une pose précise.

### Cas : la queue traverse le sweat en position assise

1. Reproduire : pose assise, cuisses à 90°, dans Blender puis dans Unity.
2. Regarder qui bouge. La queue suit `Hips`. Si le bas du sweat suit `Spine` ou les cuisses, les deux s'écartent.
3. Donner au tissu situé autour de la base de la queue le même poids `Hips` que la queue.
4. Ouvrir ou relever l'ourlet dans une shape key, ou découper un passage pour la queue.
5. Dans Unity, limiter l'angle du PhysBone vers le haut (`Limits`) avant d'ajouter un collider : la documentation VRChat indique que les limites coûtent bien moins cher.
6. Confirmer : assis, accroupi, penché en avant, queue au repos et en mouvement.

## Contrôles visuels

Tester la tenue dans six poses : T, bras baissés, bras levés, assis, accroupi, torse tourné. Faire une capture de face et de dos pour chacune. Vérifier aussi les shape keys de morphologie du corps : le vêtement doit posséder les mêmes, au même nom.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Vêtement resté en pose T | Pas de modificateur `Armature`, ou noms de groupes différents des os |
| Bord noir ou transparent dans Unity | Bord sans épaisseur vu de l'intérieur : extruder vers l'intérieur |
| Sweat qui gonfle à l'épaule | Trop de poids sur `UpperArm` : lisser vers `Shoulder` et `Chest` |
| Tout traverse après un changement de morphologie | Transférer les shape keys du corps ou les recréer sur le vêtement |
