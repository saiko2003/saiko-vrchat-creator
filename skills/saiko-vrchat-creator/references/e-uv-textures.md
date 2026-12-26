# E. UV, peinture et textures

**Entrées** : maillages finis en forme. Déplier avant de créer les variantes.
**Résultat** : `05-textures.blend`, dossier `textures/` en PNG, version PC et éventuelle version Android.
**Suite** : [F. Rig](f-rig-expressions.md), puis [G. Unity](g-unity.md).
**Pratique** : [atelier 2](../examples/atelier-2-texture.md).

## Déplier

1. `Edit Mode`, sélection d'arêtes. Placer les coutures là où l'œil va peu : arrière du crâne, intérieur des bras et des jambes, dessous de la queue, derrière les oreilles.
2. `UV > Mark Seam` (Marquer les coutures).
3. `A`, puis `U > Unwrap` (Déplier).
4. Dans l'éditeur UV : `UV > Average Islands Scale` (Moyenner les tailles d'îlots), puis `Pack Islands` (Empiler les îlots) avec une marge.
5. Agrandir ensuite le visage et les yeux, qui méritent plus de pixels.

**Damier.** Créer une image `Generated > UV Grid`, ou prendre `damier.png` produit par `paint_pattern.py`. Les carreaux doivent rester carrés et de taille proche. Des rectangles étirés demandent une couture de plus.

**Superposer ou non.** Deux bras identiques peuvent partager le même îlot et doubler la précision. Toute zone asymétrique doit avoir son propre îlot. Décider avant de peindre.

## Marge

Un îlot peint au ras de son bord laisse apparaître une ligne à la couture, surtout de loin quand Unity utilise une version réduite de l'image. Étendre la couleur au-delà du bord : 8 px en 1024, 16 px en 2048, 32 px en 4096 sont des points de départ. Laisser au moins le double entre deux îlots.

## Peindre

1. **Aplats** : une couleur par zone, codes de la référence. Vérifier la silhouette des motifs avant l'ombrage.
2. **Peinture 3D** : `Texture Paint` (Peinture de texture). Peindre à travers les coutures sur le modèle, pas sur l'image. Régler la marge `Seam Bleed`.
3. **Motif asymétrique** : désactiver la symétrie de la brosse. Pour un motif net, le définir dans l'espace 3D avec `paint_pattern.py`.
4. **Fourrure stylisée** : trois passes. Masse moyenne ; mèches plus sombres en touffes dans le sens du poil ; quelques mèches claires. Le sens part du museau vers l'arrière et suit les membres vers le bas. Éviter les poils un par un.
5. **Ombres peintes** : légères, sous le menton, entre les doigts, dans l'oreille.

Enregistrer l'image (`Image > Save As`) : Blender ne la garde pas automatiquement avec le `.blend`.

Outils gratuits : Blender, Krita. Substance Painter est payant et facultatif.

## Baking et normales

Le baking transfère le détail d'un modèle dense vers une texture du modèle léger. Moteur Cycles, `Render Properties > Bake` (Précalculer) :

1. Sélectionner le dense, puis le léger en dernier. Cocher `Selected to Active`.
2. Sur le matériau du léger, créer un nœud `Image Texture` et le garder sélectionné.
3. Type `Normal`, espace `Tangent`. Régler `Extrusion` jusqu'à la disparition des trous.
4. Occlusion ambiante : type `Ambient Occlusion`, image séparée.

Pour un style cartoon, une couleur bien peinte suffit souvent. Une normal map double presque la mémoire de texture de la zone.

## Espace de couleur

| Texture | Blender | Unity |
| --- | --- | --- |
| Couleur, émission | sRGB | sRGB coché |
| Normale | Non-Color (Non-couleur) | type `Normal map` |
| Masque, rugosité, occlusion | Non-Color | sRGB décoché |

Blender et Unity utilisent des normales OpenGL (Y+). Une carte DirectX semble éclairée à l'envers : inverser son canal vert.

## Atlas et matériaux par plateforme

Un atlas réunit plusieurs objets dans une image et un matériau. Mettre ensemble ce qui partage le même shader. Garder séparés le transparent et l'opaque.

- **PC** : 1 à 4 matériaux, texture principale en 2048. Choisir le shader (Poiyomi, lilToon, Standard) avant de préparer les masques.
- **Android/Quest** : un matériau si possible, 1024 pour commencer, shader sous `VRChat/Mobile`. `Toon Standard` accepte normales, masques et émission. Pas de transparence sur un avatar : remplacer les cils et mèches transparentes par de la géométrie ou de la peinture.

La mémoire se juge sur la texture compressée dans Unity, pas sur le poids du PNG.

## Contrôles visuels

- Damier régulier sur le visage, les mains et la queue.
- Tour complet du modèle : aucune ligne claire aux coutures, de près puis de loin.
- Vérifier le côté des asymétries sur le modèle, pas sur l'image.
- Même rendu dans Unity avec un éclairage neutre.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Motif coupé à la couture | Peindre en 3D ou utiliser `paint_pattern.py` |
| Fine ligne à la couture | Augmenter la marge |
| Motif en double de l'autre côté | Îlots superposés ou `Mirror` appliqué après le dépliage : séparer les îlots |
| Texture floue au visage | Agrandir son îlot avant d'augmenter la résolution |
| Texture noire au baking | Mauvais nœud image actif, ou faces inversées |
