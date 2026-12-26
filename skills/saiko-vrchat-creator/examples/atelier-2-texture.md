# Atelier 2. Du patron de couleur à la texture sans raccord

**But** : peindre un motif asymétrique qui traverse une couture UV sans coupure visible.
**Départ** : un buste d'exercice généré, avec coutures sur les deux flancs.
**Résultat** : une texture 1024, une mesure de l'écart aux coutures, des rendus.

## 1. Voir le problème

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\paint_pattern.py -- --method uv --out sortie\motif-casse
```

Le motif est dessiné à plat sur l'image, comme dans un logiciel 2D.

![Motif peint à plat : coupures aux flancs](images/motif-uv.jpg)

Ouvrir `sortie\motif-casse\rendus\dos.png` : les taches s'arrêtent net aux flancs, et le ventre clair apparaît aussi dans le dos. Le programme annonce un écart de couleur maximal proche de **0,37** aux coutures.

## 2. Lire le patron

Ouvrir `sortie\motif-casse\textures\guide_uv.png`. Moitié gauche : dos. Moitié droite : ventre. Le bord d'un îlot correspond au même endroit du corps que le bord de l'autre, mais ils sont éloignés sur l'image.

`damier.png` sert à contrôler les proportions : le plaquer sur le buste et vérifier que les carreaux restent proches du carré.

## 3. Définir le motif sur le corps

[`motif-asymetrique.json`](motif-asymetrique.json) décrit des volumes, en mètres, dans l'espace du corps :

| Forme | Effet |
| --- | --- |
| `ellipsoid` centrée devant | ventre clair |
| `ellipsoid` à X = +0,14 | tache sur l'épaule gauche du personnage |
| `ellipsoid` à X = -0,13 | petite tache à la hanche droite |
| `band` sur l'axe z | encolure sombre |

`softness` règle la douceur du bord, `wobble` son irrégularité.

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\paint_pattern.py -- --out sortie\motif
```

![Motif défini en 3D : taches continues autour des flancs](images/motif-3d.jpg)

**Résultat attendu** : deux écarts maximaux inférieurs à **0,01**, taches continues entre face et dos.

Pourquoi : chaque pixel reçoit la couleur de son point du corps. Les deux côtés d'une couture sont le même point, donc la même couleur.

## 4. Continuer à la main

1. Ouvrir `sortie\motif\motif.blend`. Passer en `Texture Paint` (Peinture de texture).
2. Désactiver `Symmetry X`.
3. Peindre deux tons de touffes, une plus sombre et une plus claire, dans le sens du poil. Traverser la couture **sur le modèle**, pas dans l'image.
4. `Image > Save As`, nouveau nom : `T_Motif_v02.png`.
5. Tourner autour du buste, puis dézoomer jusqu'à le voir en petit : aucune ligne ne doit apparaître.

## Sur son propre corps

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --disable-autoexec 04-corps.blend --python scripts\blender\paint_pattern.py -- --object Corps --pattern mon-motif.json --size 2048 --out sortie\corps-motif
```

Copier `motif-asymetrique.json`, puis adapter les centres : dans Blender, placer le curseur 3D sur la zone et lire sa position (`N > View`). Le fichier `.blend` d'origine n'est pas modifié.

## Variantes

- Chaussette : `band` sur z, entre le sol et la cheville.
- Rayures : plusieurs `band` étroites, `wobble` à 0,2.
- Miroir partiel : deux ellipsoïdes à X opposés, avec des rayons différents.

## Exercice de dépannage

Relancer l'étape 3 avec `--margin 0 --out sortie\motif-sans-marge`. Comparer les deux profils : une ligne orange traverse la tache sombre et l'encolure. Le programme annonce pourtant un écart **entre les deux côtés** de 0,002, mais un écart **avec le motif exact** de 0,58. D'où vient la ligne, et pourquoi la première mesure ne la voit-elle pas ?

![Avec marge, puis sans marge](images/motif-sans-marge.jpg)

<details>
<summary>Solution</summary>

L'affichage mélange chaque pixel avec ses voisins. Au bord d'un îlot, sans marge, ce voisin a la couleur de fond. De loin, Unity utilise une image réduite et le mélange s'aggrave. La marge prolonge la bonne couleur hors de l'îlot. Prévoir 8 px en 1024, 16 px en 2048.

Les deux îlots sont symétriques : ils se trompent de la même façon, donc leur différence reste nulle. Une mesure rassurante ne remplace pas un regard sur le rendu.

</details>

## Vidéos en complément

L'atelier se termine sans elles. Contenu décrit d'après les chapitres publiés, non visionné.

- [Faire les textures simples de son avatar](https://www.youtube.com/watch?v=UkCYb2gYWyg&t=426s), « Texture Blender », en français.
- [How to Texture Paint](https://www.youtube.com/watch?v=t0cJuVhO0dw&t=234s), peinture sur un cube puis sur le corps, en anglais.
- [UV Unwrap & Texture Paint Hands](https://www.youtube.com/watch?v=yVQyTophhac&t=19s), dépliage d'une main, en anglais.

**Suite** : [atelier 3](atelier-3-queue.md) ou module [E. Textures](../references/e-uv-textures.md).
