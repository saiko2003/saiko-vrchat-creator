# Atelier 3. Une queue de Blender à Unity avec PhysBones

**But** : une queue articulée qui bouge, s'anime et ne traverse pas le corps.
**Départ** : un mannequin humanoïde généré, avec queue à 7 os et FBX prêt.
**Résultat** : un avatar d'essai dans Unity, testé localement.

> État des tests : la partie Blender et l'aller-retour FBX sont vérifiés. La partie Unity suit la documentation VRChat mais n'a pas encore été exécutée de bout en bout par l'auteur. Signaler tout écart.

## 1. Générer le point de départ

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python scripts\blender\make_rigged_mannequin.py -- --out sortie\mannequin
```

![Mannequin au repos puis en pose assise](images/mannequin.jpg)

**Résultat attendu** : 28 os, dont `Tail_01` à `Tail_07`, et `mannequin.fbx`.

## 2. Comprendre la queue dans Blender

1. Ouvrir `mannequin.blend`. Sélectionner l'armature, `Pose Mode`.
2. Tourner `Tail_01`, puis `Tail_04` : la courbure reste douce. Remettre à zéro avec `Alt+R`.
3. Sélectionner `Queue`, `Weight Paint`. Chaque os a un dégradé qui recouvre celui du voisin.
4. `Tail_01` est enfant de `Hips` et n'est pas un os humanoïde : condition nécessaire pour un PhysBone.

**Pour sa propre queue** : 5 à 8 os, une boucle d'arêtes par os et une entre deux, os au centre du volume. Séparer la queue en objet distinct n'est pas obligatoire.

## 3. Vérifier l'export

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --disable-autoexec sortie\mannequin\mannequin.blend --python scripts\blender\fbx_roundtrip.py -- --collection Mannequin --out sortie\mannequin-fbx
```

**Résultat attendu** : `0 différence(s)`.

## 4. Importer dans Unity

1. VCC : nouveau projet `Avatars`. Glisser `mannequin.fbx` dans `Assets/Mannequin/`.
2. Onglet `Model` : cocher `Read/Write`, `Apply`.
3. Onglet `Rig` : `Humanoid`, `Apply`, `Configure`. Tous les os principaux sont verts. Les os `Tail_` n'apparaissent pas : c'est normal.
4. Glisser le modèle dans la scène à (0, 0, 0). Hauteur attendue : environ 1,60 m.
5. `Add Component > VRC Avatar Descriptor`. `View Position` au milieu de la tête, légèrement en avant.

## 5. Ajouter le mouvement

1. Déplier `Armature > Hips`. Sélectionner **`Tail_01`**. `Add Component > VRC Phys Bone`.
2. Laisser `Root Transform` vide : le composant part de l'objet qui le porte.
3. Régler `Pull` 0,2 ; `Spring` 0,4 ; `Gravity` 0,1 ; `Immobile` 0,1.
4. `Collision > Radius` 0,05.
5. Entrer en Play Mode. Déplacer l'avatar dans la vue Scene : la queue suit avec retard, puis revient. La saisir à la souris dans la vue Game.

## 6. Empêcher la queue de traverser

**D'abord une limite**, peu coûteuse : `Limits > Limit Type > Angle`, `Max Angle` 60.

**Puis un collider**, si la queue entre encore dans les jambes :

1. Sur `Hips`, objet enfant vide `Collider_Hanches`. `Add Component > VRC Phys Bone Collider`.
2. `Shape Type > Capsule`, `Radius` 0,12, `Height` 0,35, posé horizontalement sur le bassin.
3. Le collider ne doit **pas** englober `Tail_01`, sinon la queue est repoussée en permanence.
4. Sur `Tail_01`, ajouter ce collider à la liste `Colliders`.
5. Play Mode : pousser la queue vers l'avant. Elle glisse sur la capsule.

## 7. Animer un battement de queue

1. Sur le PhysBone, cocher **`Is Animated`**. Sans cela, l'animation est ignorée.
2. Fenêtre `Animation`, clip `Queue_Bat`, une seconde, en boucle. Enregistrer la rotation de `Tail_01` et `Tail_03` : gauche, droite, gauche. Première et dernière clés identiques.
3. Clip `Queue_Repos`, une image, rotations de départ.
4. Contrôleur **Gesture** (les transformations ne vont pas dans FX), couche `Queue`, poids 1, `Avatar Mask` limité aux os de la queue.
5. Paramètre `Bool` `Queue/Bat` : `Repos → Bat` si vrai, retour si faux. Menu et Expression Parameters comme dans le [module G](../references/g-unity.md#5-un-toggle-complet--le-sweat).
6. Partir d'une copie du contrôleur Gesture d'exemple du SDK pour garder les poses des mains.

## 8. Contrôler

- `Tools > Saiko > Auditer l'avatar` : pas d'alerte `PHYSBONE_`.
- `Build & Test Your Avatar` : marcher, tourner, s'asseoir, s'accroupir, activer le battement puis l'arrêter.
- Budget : 1 composant, 7 transforms environ, 1 collider. Compatible avec le rang Good sur Android d'après les [limites datées](../references/h-plateformes.md). Le nombre de tests de collision affiché par le SDK fait foi.

## Variantes

- Queue lourde : `Gravity` 0,3, `Pull` 0,15. Queue raide : `Pull` 0,5, limite 25°.
- Queue courte : `--tail-bones 4`.
- Réaction à la saisie : `Parameter` = `Queue`, puis transition sur `Queue_IsGrabbed`.
- Oreilles : même méthode, limite 20°, sans collider.

## Exercice de dépannage

Déplacer le PhysBone de `Tail_01` vers `Hips` et lancer Play Mode. Observer, puis lancer l'audit. Que se passe-t-il ?

<details>
<summary>Solution</summary>

`Hips` est un os humanoïde. Le PhysBone entre en conflit avec l'IK et affecte toute la hiérarchie. La documentation VRChat l'interdit explicitement. L'audit affiche `PHYSBONE_SUR_OS_HUMANOIDE`. Correction : supprimer le composant et le remettre sur `Tail_01`.

</details>

## Vidéos en complément

L'atelier se termine sans elles. Contenu décrit d'après les chapitres publiés, non visionné.

- [Avatar Dynamics - PhysBones](https://www.youtube.com/watch?v=PTTnWUkswkU&t=30s), forces, limites, collision, en anglais, 2022.
- [Animate Ears and Tails](https://www.youtube.com/watch?v=EpPjjtcDNdo&t=1166s), animations de queue et couche Gesture, en anglais.
- [Tail/Ear grab with animation](https://www.youtube.com/watch?v=Iulnm99J_F0&t=111s), réaction à la saisie, en anglais.
