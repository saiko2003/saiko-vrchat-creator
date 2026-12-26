# I. Dépannage par symptômes

**Entrées** : symptôme, plateforme, moment où il apparaît, captures ou message exact.
**Résultat** : cause confirmée, correction minimale, test de confirmation.

## Méthode

1. **Où ?** Blender, Unity en édition, Play Mode, `Build & Test`, PC, Quest, chez les autres seulement. L'endroit élimine la moitié des causes.
2. **Depuis quand ?** Comparer avec la dernière version numérotée qui marchait.
3. **Mesurer** avant de modifier : audit Blender ou Unity en lecture seule.
4. **Une correction à la fois**, sur une copie.
5. **Refaire le test** qui échouait, puis un test voisin.

## Avatar rose

| Diagnostic | Correction minimale | Confirmation |
| --- | --- | --- |
| Rose partout, y compris dans Unity : shader absent ou en erreur | Réinstaller le package du shader par VCC, ou choisir un shader présent | Plus de rose dans la vue Scene, Console sans erreur de shader |
| Rose sur Quest seulement : shader refusé sur Android | Dans la variante Android, matériaux dupliqués en `VRChat/Mobile` | `Build & Test` Android |
| Un seul élément rose : matériau manquant ou shader différent | Assigner ce matériau | Audit Unity : ni `SHADER_ROSE`, ni `MATERIAU_MANQUANT` |

Blanc ou gris n'est pas rose : c'est une texture non assignée.

## Échelle incorrecte

- **Diagnostic** : comparer à un cube d'un mètre. Regarder `Scale` sur la racine et l'export FBX.
- **Correction** : Blender, `Ctrl+A > Scale` sur armature et maillages d'une copie, export `FBX All`. Ne pas compenser par une échelle de 100 dans Unity.
- **Confirmation** : hauteur attendue, échelle (1, 1, 1), plus d'alerte `TAILLE_INHABITUELLE`.

## Bras tordus

- **Diagnostic** : `Rig > Configure`. Os rouge, mauvais os assigné, ou pose loin du T ? Avant-bras seul : os de torsion placé avant `Hand` ?
- **Correction** : `Enforce T-Pose`. Sinon, recalculer le roulis dans Blender et réexporter. Remettre `LowerArm` et `Hand` en premier enfant.
- **Confirmation** : onglet `Muscles & Settings`, curseurs `Arm Down-Up` et `Forearm Twist` sans torsion.

## Yeux décalés

- **Diagnostic** : os au centre du globe ? Axe Y vers le haut et Z vers l'avant dans Unity ? Le défaut existe-t-il avec `Eye Look` désactivé ?
- **Correction** : replacer l'os au centre de rotation, corriger le roulis, réduire les angles. Yeux plats : regard par blend shapes.
- **Confirmation** : boutons d'aperçu des directions dans `Eye Look`, puis miroir.

## Cheveux, oreilles ou queue immobiles

| Diagnostic | Correction | Confirmation |
| --- | --- | --- |
| Os présents mais maillage à 100 % sur `Head` | Peindre les poids de la chaîne | Tourner l'os à la main dans Unity |
| Composant absent, ou sur le mauvais os | `VRC Phys Bone` sur le premier os de la chaîne | Déplacer l'avatar en Play Mode |
| Os unique | `Endpoint Position` non nul | idem |
| Animation qui bloque la chaîne | Cocher `Is Animated` | idem |
| Quest seulement | Repasser sous les limites dures | Essai sur l'appareil |

## Vêtements qui traversent

- **Diagnostic** : quelle pose, quelle zone, quel os ? Comparer les poids des deux maillages au même endroit.
- **Correction** : aligner les poids, puis écarter le tissu, puis shape key qui rentre le corps. Détail et cas de la queue assise dans [D](d-vetements.md).
- **Confirmation** : la même pose, plus accroupi et bras levés.

## Menus absents

- **Diagnostic** : `Expressions` rempli dans le descripteur ? Paramètre identique, casse comprise, dans le menu, les Expression Parameters et FX ? Sous-menu assigné ?
- **Correction** : remplir le champ manquant. Ne pas recréer tout le menu.
- **Confirmation** : audit Unity sans `MENU_ABSENT`, `PARAMETRE_INCONNU`, `SOUS_MENU_ABSENT` ; menu testé en jeu.

## Visèmes perdus

- **Diagnostic** : les 15 clés existent dans Blender ? dans le FBX (aller-retour) ? dans Unity ? Le premier endroit où elles manquent donne la cause.
- **Correction** : rendre `sil` non vide ; cocher `Import BlendShapes` ; réassigner `Face Mesh`. Un modificateur appliqué par script peut avoir supprimé les clés : repartir de la version numérotée.
- **Confirmation** : parler devant un miroir, puis parler en souriant.

## Échec de build

1. Console Unity, `Clear`, relancer, lire **la première** erreur rouge.
2. Panneau `Validations` du SDK : corriger les erreurs avant les avertissements.
3. Vérifier la version de Unity et du SDK dans VCC. Deux SDK, ou un ancien `.unitypackage`, provoquent des erreurs de compilation.
4. Scripts manquants : l'audit Unity donne l'objet.
5. Tester avec l'avatar exemple officiel. S'il échoue aussi, le projet est en cause ; créer un projet VCC neuf et y importer l'avatar.
6. Seule la publication échoue : compte, rang de confiance, taille du paquet, réseau.

- **Confirmation** : `Build & Test` réussi, Console sans erreur rouge.

## Autres symptômes

| Symptôme | Première vérification |
| --- | --- |
| Trous dans le maillage | Faces inversées, alerte `NORMALES_INVERSEES` |
| Un morceau reste en arrière | Sommets sans poids |
| Expression bloquée | État sans transition de retour, ou Write Defaults mélangés |
| Avatar flou au loin | Résolution, mip maps, taille des îlots |
| Pieds qui flottent | Position des os `Foot`, `View Position` trop haute |
| Rang Very Poor inattendu | `Read/Write` décoché sur un maillage |

## Demander de l'aide

Donner la version de Unity et du SDK, la plateforme, le message exact, l'endroit, le dernier changement. Retirer les noms de compte et chemins personnels des captures. [Forum officiel](https://ask.vrchat.com/).
