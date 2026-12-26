# A. Lire la référence et poser le volume

**Entrées** : une ou plusieurs vues du personnage, taille voulue en jeu, plateforme.
**Résultat** : une fiche de lecture, un guide de proportions, un volume simple `01-volume.blend`.
**Suite** : [B. Tête](b-tete.md).

## 1. Fiche de lecture

Remplir ce tableau avant d'ouvrir Blender. Ne pas transformer une supposition en fait.

| Élément | Visible sur la vue | Hypothèse à confirmer |
| --- | --- | --- |
| Silhouette | contour reconnaissable en noir uni | |
| Proportions | nombre de têtes, longueur bras, jambes, queue | |
| Tête | museau, joues, oreilles, forme des yeux | arrière du crâne |
| Pattes | nombre de doigts, coussinets, plantigrade ou digitigrade | dessous des pattes |
| Palette | codes #RRGGBB relevés dans les zones sans ombre | |
| Asymétries | tache, oreille pliée, mèche, bijou, avec le côté | motif au dos |
| Vêtements | couches, épaisseur, fermetures | intérieur, dos |

« Gauche » désigne toujours la gauche du personnage. Dans Blender, il regarde vers -Y : sa gauche est en +X, donc à droite sur la vue de face.

Avec une seule vue, choisir l'hypothèse la plus simple pour les zones cachées : dos de la couleur principale, forme symétrique. La noter et la garder dans un objet, un calque ou une shape key séparés pour pouvoir changer d'avis. Une vue de trois quarts ne donne pas de mesure exacte : s'en servir pour contrôler, pas pour tracer.

## 2. Guide de proportions

1. Mesurer la hauteur de tête en pixels sur la vue de face, du menton au sommet du crâne, sans les oreilles.
2. Diviser la hauteur totale par cette valeur : c'est le nombre de têtes. Un personnage stylisé fait souvent entre 3 et 6 têtes.
3. Fixer la taille en jeu, par exemple 1,50 m sans les oreilles. Hauteur de tête en mètres = 1,50 / nombre de têtes.
4. Relever en fraction de tête : largeur du crâne, longueur du museau, écart des yeux, hauteur des oreilles, épaules, hanches, coude, genou, base et longueur de la queue.

Pour un script, la valeur de `--head-height` est la hauteur du crâne en mètres.

## 3. Images de référence dans Blender

1. Vue de face : pavé numérique `1`. `Add > Image > Reference` (Ajouter > Image > Référence), choisir l'image.
2. Vue de profil : pavé numérique `3`. Ajouter la vue de profil. Le `1` avec `Ctrl` donne le dos.
3. Aligner sommet du crâne et menton des deux images sur les mêmes hauteurs Z.
4. Dans les propriétés de l'image, baisser l'opacité et choisir l'affichage en vue orthographique seulement.
5. Reculer les images derrière le modèle, puis verrouiller leur sélection.

Si les deux dessins ne concordent pas, garder la face pour les largeurs et le profil pour les profondeurs. Signaler l'écart.

## 4. Volume simple

Un cube, une sphère ou un cylindre par masse : crâne, museau, cou, cage thoracique, bassin, segments de membres, pattes, queue. Pas de détail. Pour une tête animale, le script donne un volume éditable :

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\generate_animal_head.py -- --params examples\renard.json --out sortie\renard
```

## 5. Contrôles visuels

- En aplat noir (`Viewport Shading > Solid > Color > Single`), le personnage reste reconnaissable.
- Superposer rendu et référence aux mêmes cadrages orthographiques : face, puis profil. Noter les écarts en fraction de tête.
- Regarder de trois quarts : c'est là qu'un museau plat ou un crâne trop étroit se voit.
- Ne pas passer aux détails tant qu'une masse s'écarte de plus d'un dixième de tête.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Bonne face, profil faux | Corriger la profondeur dans la vue `3`, sans toucher aux largeurs |
| Tête énorme une fois dans Unity | Appliquer l'échelle avec `Ctrl+A > Scale` (Appliquer > Échelle) et vérifier la taille en mètres |
| Couleurs ternes | Les relever hors des ombres du dessin ; affichage `Standard` dans Color Management |
| Asymétrie du mauvais côté | Relire la convention de côté ci-dessus |
