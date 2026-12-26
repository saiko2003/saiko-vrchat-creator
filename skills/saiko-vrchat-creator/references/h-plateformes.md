# H. PC et Android/Quest

**Entrées** : avatar PC fonctionnel, rapport de l'audit Blender ou Unity.
**Résultat** : variante Android séparée, rapport avant/après, liste de tests.
**Suite** : [I. Dépannage](i-depannage.md) si un test échoue.

Par défaut, travailler pour PC. Créer la variante Android/Quest seulement si elle est demandée.

## Limites officielles

Relevées le 2026-12-26 sur [Performance Ranks](https://creators.vrchat.com/avatars/avatar-performance-ranking-system/), page mise à jour le 2026-10-21. Revérifier avant de s'engager sur un chiffre. Au-delà de la dernière valeur : Very Poor.

| Mesure | PC : Excellent / Good / Medium / Poor | Android/Quest : Excellent / Good / Medium / Poor |
| --- | --- | --- |
| Triangles | 32 000 / 70 000 / 70 000 / 70 000 | 7 500 / 10 000 / 15 000 / 20 000 |
| Mémoire de texture (Mo) | 40 / 75 / 110 / 150 | 10 / 18 / 25 / 40 |
| Skinned Meshes | 1 / 2 / 8 / 16 | 1 / 1 / 2 / 2 |
| Basic Meshes | 4 / 8 / 16 / 24 | 1 / 1 / 2 / 2 |
| Slots de matériaux | 4 / 8 / 16 / 32 | 1 / 1 / 2 / 4 |
| Os | 75 / 150 / 256 / 400 | 75 / 90 / 150 / 150 |
| PhysBones, composants | 4 / 8 / 16 / 32 | 0 / 4 / 6 / 8 |
| PhysBones, transforms | 16 / 64 / 128 / 256 | 0 / 16 / 32 / 64 |
| PhysBones, colliders | 4 / 8 / 16 / 32 | 0 / 4 / 8 / 16 |
| PhysBones, tests de collision | 32 / 128 / 256 / 512 | 0 / 16 / 32 / 64 |
| Contacts | 8 / 16 / 24 / 32 | 2 / 4 / 8 / 16 |
| Contraintes | 100 / 250 / 300 / 350 | 30 / 60 / 120 / 150 |

Taille du paquet, d'après [Avatar Size Limits](https://creators.vrchat.com/avatars/avatar-size-limits/) :

| Plateforme | Téléchargement | Décompressé |
| --- | --- | --- |
| Android | 10 Mo | 40 Mo |
| PC | 200 Mo | 500 Mo |

Ces limites de taille ne sont pas appliquées par `Build & Test` : un avatar peut fonctionner en test et être refusé à la publication.

À retenir :

- Sur mobile, l'affichage par défaut s'arrête au rang Medium. Un avatar Poor est masqué pour la plupart des gens, sauf réglage de leur part.
- Sur mobile, dépasser 8 composants PhysBone, 64 transforms, 16 colliders, 64 tests de collision ou 16 contacts retire **tous** les PhysBones et contacts, même avec « Show Avatar ».
- Viser Good sur PC, Medium est acceptable selon VRChat. Le rang ne mesure ni les shaders, ni les animations.

Si un tutoriel donne d'autres chiffres, comparer sa date avec celle de ce tableau. Voir aussi les [écarts avec d'anciens tutoriels](sources.md#écarts-avec-danciens-tutoriels).

## Estimation ou validation

| Outil | Ce qu'il sait | Ce qu'il ne sait pas |
| --- | --- | --- |
| Audit Blender | triangles évalués, slots, os, maillages | composants VRChat, mémoire compressée |
| Audit Unity du skill | idem, plus shaders, références, PhysBones comptés | mémoire de texture, tests de collision, taille du paquet |
| Panneau Builder du SDK | rang, erreurs bloquantes, taille après build | déformation, lisibilité, confort |
| Essai sur casque ou téléphone | rendu et fluidité réels | |

## Créer la variante Android

1. Dupliquer l'avatar dans la scène : `MonAvatar_Android`. Dupliquer aussi matériaux et textures.
2. **Maillages** : fusionner corps, vêtements fixes et accessoires dans Blender. Un objet pour le visage avec ses shape keys, ou un seul objet au total pour viser Good.
3. **Triangles** : supprimer dents invisibles, dessous de vêtements et mèches cachées. Dissoudre des boucles sur les zones rigides. Décimer seulement les pièces sans shape keys.
4. **Expressions protégées** : ne pas toucher aux boucles des yeux et de la bouche. Garder `Blink`, les 15 visèmes et deux ou trois expressions. Refaire le test sourire + clignement + parole après chaque réduction.
5. **Matériaux** : un atlas, un shader `VRChat/Mobile`. Remplacer la transparence.
6. **Textures** : 1024, compression ASTC dans l'onglet Android de l'import, `Generate Mip Maps` coché.
7. **Os** : supprimer les os de cheveux inutiles en transférant leurs poids au parent.
8. **PhysBones** : garder queue et oreilles, avec des limites plutôt que des colliders.
9. **Contraintes** : les contraintes Unity sont désactivées sur Android, utiliser les VRChat Constraints. Lumières, Cloth et sources audio sont absents aussi.
10. **Liaison** : panneau Builder, menu `⋮ > Add per-platform override`, choisir Android et la variante. Voir [Per-Platform Overrides](https://creators.vrchat.com/avatars/per-platform-avatar-overrides/). Utiliser le même asset Expression Parameters pour les deux versions : VRChat synchronise par position et par type, pas par nom.

## Exemple mesuré

Le renard du skill, mesuré par l'audit Blender : 10 452 triangles, 19 slots de matériaux, 12 maillages. Les triangles tiennent dans Medium sur Android, mais slots et maillages donnent Very Poor. La priorité est donc de fusionner objets et matériaux, pas de réduire les triangles.

## Tests

À cocher un par un, en notant « fait », « échec » ou « non réalisé » :

- [ ] Miroir : visage, tenues, côtés des asymétries
- [ ] Vue à la première personne : ni museau, ni mèche devant les yeux
- [ ] Accroupi, allongé, assis
- [ ] Parole, et parole pendant un sourire
- [ ] Clignement et regard
- [ ] Les huit gestes de chaque main
- [ ] Toggles, puis changement de monde
- [ ] PhysBones en marchant, en tournant, saisis par quelqu'un
- [ ] Avatar vu par une autre personne, sur PC et sur mobile
- [ ] Appareil Android réel : [Build & Test for Android](https://creators.vrchat.com/platforms/android/build-test-mobile/)

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Rose sur Quest seulement | Shader non mobile dans la variante Android |
| PhysBones absents sur Quest | Une des limites dures est dépassée |
| Tenue inversée entre PC et Quest | Ordre des paramètres différent entre les deux versions |
| Robot ou imposteur à la place de l'avatar | Pas de version Android, ou rang masqué par la personne qui regarde |
| Refus à la publication seulement | Taille du paquet au-dessus de la limite |
