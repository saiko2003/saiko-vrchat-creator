# G. Unity, SDK VRChat, menus et PhysBones

**Entrées** : `export.fbx`, textures, compte VRChat.
**Résultat** : projet Unity avec avatar testé localement par `Build & Test`.
**Suite** : [H. Plateformes](h-plateformes.md).
**Pratique** : [atelier 3](../examples/atelier-3-queue.md).

L'éditeur Unity 2022.3 et le SDK sont en anglais : les noms de menus restent en anglais. Aucune publication sans accord explicite de la personne.

## 1. Projet

1. Installer [VRChat Creator Companion](https://vcc.docs.vrchat.com/guides/getting-started) (VCC). Il installe Unity.
2. Version de Unity : **2022.3.22f1**, d'après la page VRChat relevée le 2026-12-26. Ne pas la mettre à jour, même si Unity Hub affiche une alerte : la page VRChat explique pourquoi.
3. VCC : `Create New Project > Avatars`. Vérifier la présence de `VRChat SDK - Avatars`.
4. Essayer d'abord l'exemple officiel : `VRChat SDK > Samples > Avatar Dynamics Robot Avatar`.

## 2. Import du FBX

1. Créer `Assets/MonAvatar/` avec `Modeles`, `Textures`, `Materiaux`, `Animations`, `Menus`.
2. Glisser le FBX et les textures.
3. FBX, onglet `Model` : `Import BlendShapes` et `Read/Write` cochés. Sans `Read/Write`, le rang passe à Very Poor.
4. Onglet `Rig` : `Animation Type > Humanoid`, `Avatar Definition > Create From This Model`, `Apply`, puis `Configure`.
5. Vérifier chaque os. `Chest`, `Neck` et les épaules sont facultatifs dans Unity mais demandés par VRChat. Retirer `Jaw` s'il a été assigné à un os de cheveux ou de museau.
6. `Pose > Enforce T-Pose`, `Apply`, `Done`.
7. Onglet `Materials` : `Extract Materials`, puis assigner shaders et textures.

## 3. Descripteur

1. Glisser le FBX dans la scène à (0, 0, 0). Comparer avec un cube d'un mètre.
2. `Add Component > VRC Avatar Descriptor` sur la racine.
3. `View Position > Edit` : entre les yeux. Avec une tête très grosse, la placer plus près d'une tête de taille normale, pour éviter que les pieds se lèvent.
4. `LipSync > Auto Detect!`, mode `Viseme Blend Shape`, 15 visèmes assignés.
5. `Eye Look > Enable` : os des yeux, angles modestes (10 à 15° pour des yeux stylisés). Paupières : `Blendshapes`, clé `Blink`.
6. Lancer `Tools > Saiko > Auditer l'avatar` (voir [outils](outils.md)).

## 4. Couches

| Couche | Usage |
| --- | --- |
| Base | locomotion |
| Additive | respiration, os humanoïdes |
| Gesture | mains, queue et oreilles animées. Transformations seulement |
| Action | emotes complètes |
| FX | visages, matériaux, objets activés, tout ce qui n'est pas une transformation |

Un contrôleur distinct par couche. Animer une shape key hors de FX ne se voit pas dans le miroir.

**Write Defaults** : choisir On ou Off et rester cohérent sur tout l'avatar. Les exemples VRChat utilisent Off. Avec Off, chaque état doit contenir une animation qui fixe toutes les propriétés de sa couche.

## 5. Un toggle complet : le sweat

But : activer et retirer le sweat, avec retour exact à l'état initial.

1. **Paramètres.** `Assets > Create > VRChat > Avatars > Expression Parameters`. Ajouter `Tenue/Sweat`, type `Bool`, `Default` coché si le sweat est porté au départ, `Saved` et `Synced` cochés.
2. **Animations.** Sélectionner l'avatar, fenêtre `Animation`, créer deux clips d'une image :
   - `Sweat_On` : objet `Sweat` actif = 1, shape key `Corps_reduit_sweat` = 100 ;
   - `Sweat_Off` : objet `Sweat` actif = 0, shape key `Corps_reduit_sweat` = 0.
   Les deux clips écrivent les **mêmes** propriétés. C'est ce qui garantit le retour.
3. **Contrôleur FX.** Ajouter le paramètre `Tenue/Sweat` en `Bool`, même casse. Nouvelle couche `Sweat`, **Weight = 1**.
4. **États.** `Off` avec `Sweat_Off`, `On` avec `Sweat_On`. État par défaut = valeur `Default` du paramètre.
5. **Transitions.** `Off → On` si `Tenue/Sweat` est `true`, `On → Off` si `false`. Décocher `Has Exit Time`, durée 0.
6. **Menu.** `Create > VRChat > Avatars > Expressions Menu`. `Add Control`, type `Toggle`, paramètre `Tenue/Sweat`. Huit contrôles au maximum par menu.
7. **Descripteur.** `Playable Layers > FX`, puis `Expressions > Menu` et `Parameters`.
8. **Test.** Activer, désactiver, activer. Changer d'avatar et revenir. Regarder dans un miroir. Demander à une deuxième personne de confirmer la synchronisation.

**Changement de tenue** : un seul `Int` `Tenue/Numero`, un état par tenue, chaque clip fixe l'état de *toutes* les tenues. Un `Int` coûte 8 bits par défaut, un `Bool` 1 bit, pour 256 bits synchronisés au total.

**Expressions par gestes** : paramètres intégrés `GestureLeft` et `GestureRight` (0 à 7), sans les ajouter aux Expression Parameters. Pour un visage qui ferme déjà les yeux, ajouter à l'état `VRC Animator Tracking Control` avec `Eyes & Eyelid > Animation`, et un retour à `Tracking` dans l'état neutre.

## 6. PhysBones, colliders et contacts

1. Ajouter `VRC Phys Bone` sur le premier os de la queue, de l'oreille ou de la mèche. Jamais sur `Hips`, `Head` ou un autre os humanoïde.
2. Un os seul demande un `Endpoint Position`.
3. Limiter d'abord avec `Limits`, bien moins coûteux qu'un collider.
4. Ajouter un `VRC Phys Bone Collider` seulement si la limite ne suffit pas, puis le placer dans la liste `Colliders`.

Points de départ à ajuster à l'œil, réglages du skill et non valeurs officielles :

| Partie | Pull | Spring | Gravity | Limite | Rayon |
| --- | --- | --- | --- | --- | --- |
| Oreille | 0,5 | 0,3 | 0 | Angle 20° | 0,02 m |
| Mèche | 0,3 | 0,3 | 0,1 | Angle 45° | 0,02 m |
| Queue | 0,2 | 0,4 | 0,1 | Angle 60° | 0,05 m |

Pour animer une chaîne qui porte aussi un PhysBone, cocher `Is Animated`. Pour une réaction à la saisie, renseigner `Parameter` : `Queue_IsGrabbed` devient disponible dans l'animateur, sans paramètre synchronisé.

**Contacts** : `VRC Contact Sender` et `VRC Contact Receiver` détectent par exemple une main sur la tête. Au moins un `Collision Tags` commun des deux côtés, forme courte, paramètre local.

## 7. Options non destructives

| Outil | Intérêt | Remarque |
| --- | --- | --- |
| [Modular Avatar](https://modular-avatar.nadena.dev/docs/intro) | fusionne armatures, menus et contrôleurs au build | gratuit, dépôt VCC |
| [VRCFury](https://vrcfury.com/) | toggles et liaisons de vêtements | gratuit, dépôt VCC |
| [Av3Emulator](https://github.com/lyuma/Av3Emulator) | teste menus et paramètres en Play Mode | gratuit |

Choisir un seul outil pour une même tâche. Faire un premier toggle à la main aide à dépanner les suivants.

## 8. Tester sans publier

`VRChat SDK > Show Control Panel > Builder`. Lire `Validations`. Choisir `Build & Test Your Avatar`. L'avatar apparaît dans « SDK Test Avatars », visible seulement par soi. Le rang « New User » n'est nécessaire que pour publier.

La publication (`Build & Publish`) reste une décision de la personne, après vérification du nom, de la visibilité, des avertissements de contenu et des droits.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Le menu change, rien ne bouge | Poids de la couche à 0, ou casse différente entre les trois endroits |
| Le sweat ne revient pas | Les deux clips n'écrivent pas les mêmes propriétés, ou Write Defaults mélangés |
| Fonctionne chez soi, pas chez les autres | `Synced` décoché |
| La queue animée ne bouge pas | `Is Animated` décoché, ou masque de la couche Gesture |
| Panneau SDK vide | Erreur rouge dans la Console : la corriger d'abord |
