# Parcours

## Débutant, dans l'ordre

Chaque ligne se termine par un fichier. Ne pas passer à la suivante sans lui.

| Étape | Faire | Fichier obtenu |
| --- | --- | --- |
| 1 | Installer Blender et VCC, essayer l'avatar exemple du SDK en `Build & Test` | projet Unity d'essai |
| 2 | [Atelier 1](../examples/atelier-1-tete.md) | `02-tete.blend` |
| 3 | [Atelier 2](../examples/atelier-2-texture.md) | texture du buste |
| 4 | [Atelier 3](../examples/atelier-3-queue.md) | mannequin dans Unity |
| 5 | Son personnage : [A](a-reference.md) | `01-volume.blend` |
| 6 | [B](b-tete.md), puis [C](c-corps.md) | `03-corps.blend` |
| 7 | Rig provisoire, test de poses, corrections de topologie | version numérotée |
| 8 | [E](e-uv-textures.md), aplats seulement | textures v1 |
| 9 | [F](f-rig-expressions.md), `Blink` et 15 visèmes | `export.fbx` |
| 10 | [G](g-unity.md), sans menu ni tenue | premier `Build & Test` |
| 11 | [D](d-vetements.md), un sweat et son toggle | avatar complet |
| 12 | [H](h-plateformes.md) si Quest est souhaité | variante Android |

Essayer l'avatar en jeu dès l'étape 10, même laid : les défauts de proportion s'y voient mieux.

## Rapide, pour créateurs expérimentés

1. Fiche de lecture et budget de triangles par zone ([A](a-reference.md), [H](h-plateformes.md)).
2. `generate_animal_head.py` et `make_rigged_mannequin.py` comme volumes et rig de départ.
3. Sculpture, retopologie, test de poses avec le rig final.
4. UV, `paint_pattern.py` pour les marquages, détails peints ou baking.
5. Shape keys, test combiné, `audit_scene.py --fail-on erreur`, `fbx_roundtrip.py`.
6. Unity : descripteur, FX, PhysBones, audit, `Build & Test`.
7. Variante Android par `Per-platform override`.

## Vidéos

Le [catalogue](videos.md) classe les vidéos par étape. Aucune n'est indispensable.
