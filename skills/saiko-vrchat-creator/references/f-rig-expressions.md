# F. Armature, poids et expressions

**Entrées** : corps, tête et vêtements finis en forme, échelles appliquées.
**Résultat** : `06-rig.blend`, puis `export.fbx` vérifié par aller-retour.
**Suite** : [G. Unity](g-unity.md).

## Armature humanoïde

Hiérarchie minimale, d'après les exigences de rig de VRChat :

```text
Hips
├─ Spine ─ Chest ─┬─ Neck ─ Head ─ (Eye.L, Eye.R, Jaw, oreilles, cheveux)
│                 ├─ Shoulder.L ─ UpperArm.L ─ LowerArm.L ─ Hand.L ─ doigts
│                 └─ Shoulder.R ─ …
├─ UpperLeg.L ─ LowerLeg.L ─ Foot.L ─ Toe.L
├─ UpperLeg.R ─ …
└─ Tail_01 ─ Tail_02 ─ …
```

- `Hips` est l'ancêtre de tous les os humanoïdes.
- Épaules et cou sont enfants directs de la poitrine.
- `LowerArm` est le premier enfant de `UpperArm`, `Hand` de `LowerArm`. Même règle pour les jambes. Placer les os de torsion après.
- Doigts et orteils sont facultatifs. Les orteils améliorent les pas.
- Queue, oreilles et cheveux ne sont pas des os humanoïdes : ils pourront recevoir des PhysBones.

`make_rigged_mannequin.py` crée cette armature, prête à être ajustée.

### Placer et orienter

1. `Shift+A > Armature`. Activer `In Front` et la symétrie X. Nommer les os d'un côté `.L`, puis `Armature > Symmetrize`.
2. Articulations au centre du volume, sauf le coude et le genou, un peu vers l'extérieur du pli.
3. Pose en T, paumes vers le bas. Coudes et genoux très légèrement pliés dans leur sens naturel.
4. `Edit Mode > A > Armature > Bone Roll > Recalculate Roll > Global +Y Axis` (Recalculer le roulis > Axe +Y global) : même référence pour tous.
5. Os des yeux : la page VRChat demande dans Unity un axe Y vers le haut et Z vers l'avant.
6. Échelle et rotation de l'armature et des maillages appliquées avec `Ctrl+A`.

## Poids

1. Sélectionner les maillages, puis l'armature. `Ctrl+P > With Automatic Weights`.
2. Tête : tous les sommets du crâne à 100 % sur `Head`. Dents hautes et yeux aussi.
3. En `Weight Paint` (Peinture de poids), activer `Auto Normalize`. Tester une pose, corriger, recommencer.
4. Limiter à quatre os par sommet, puis `Normalize All`.
5. `Weights > Mirror` seulement si le maillage est symétrique.

Si les poids automatiques échouent (`Bone Heat Weighting failed`) : fusionner les sommets doublés, recalculer les normales, séparer les pièces fermées, ou transférer depuis un corps simple.

## Shape keys

Créer les clés **après** la topologie finale. Un modificateur autre qu'`Armature` n'est pas appliqué à l'export sur un maillage à shape keys. Préparer une copie d'export avec `Mirror` et `Subdivision` appliqués avant de créer les clés.

| Groupe | Clés |
| --- | --- |
| Yeux | `Blink`, `Blink.L`, `Blink.R`, `Happy`, `Wide`, `Angry` |
| Regard, sans os d'yeux | `LookUp`, `LookDown`, `LookLeft`, `LookRight` |
| Bouche | `Smile`, `Sad`, `Open`, `Fang` |
| Parole | `vrc.v_sil`, `vrc.v_pp`, `vrc.v_ff`, `vrc.v_th`, `vrc.v_dd`, `vrc.v_kk`, `vrc.v_ch`, `vrc.v_ss`, `vrc.v_nn`, `vrc.v_rr`, `vrc.v_aa`, `vrc.v_e`, `vrc.v_ih`, `vrc.v_oh`, `vrc.v_ou` |

**Visèmes rapides.** Sculpter trois formes : `aa` (ouverte), `oh` (arrondie), `ch` (étirée, dents proches). Régler les curseurs pour un mélange, puis `New Shape from Mix` (Nouvelle forme depuis le mélange). `pp` ferme les lèvres, `ff` pose les dents sur la lèvre du bas. Pour `sil`, déplacer un seul sommet de façon imperceptible : Unity supprime les clés vides.

### Test des combinaisons

Mettre ensemble `Smile` = 1, `Blink` = 1 et `vrc.v_aa` = 1. Les déplacements s'additionnent. Vérifier que :

- les paupières ne se croisent pas quand `Happy` et `Blink` sont actifs ;
- les coins des lèvres ne traversent ni les dents ni les joues ;
- `Blink` à 0,5 ne laisse pas voir l'œil à travers la paupière.

Solutions : ne pas bouger les paupières dans `Smile` ; créer une clé corrective ; dans Unity, couper `Blink` pendant `Happy` avec `VRC Animator Tracking Control` ou une transition dédiée.

## Export et aller-retour FBX

Réglages de `File > Export > FBX`, conformes à la capture publiée par VRChat :

| Réglage | Valeur |
| --- | --- |
| Limit to | `Selected Objects`, types `Armature` et `Mesh` |
| Scale | 1.00 |
| Apply Scalings | `FBX All` (Tout FBX) |
| Forward / Up | `-Z Forward` / `Y Up` |
| Apply Unit, Use Space Transform | cochés |
| Apply Transform | décoché |
| Add Leaf Bones | décoché, réglage du skill |

Contrôle automatique, sans modifier le fichier source :

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --disable-autoexec avatar.blend --python scripts\blender\fbx_roundtrip.py -- --collection Avatar --out sortie\fbx
```

Le rapport compare sommets, os, parents, groupes, shape keys, matériaux et dimensions. Il ne remplace pas l'import dans Unity.

## Contrôles visuels

Six poses : T, bras baissés, bras levés, assis, accroupi, torse tourné. Puis poing fermé, tête inclinée, queue en S.

## Erreurs courantes

| Symptôme | Correction |
| --- | --- |
| Sommets qui restent sur place | Sommets sans poids : l'audit donne leur nombre par objet |
| Bras tordu dans Unity | Roulis différents ou pose de repos pliée : recalculer, réexporter, reconfigurer Humanoid |
| Shape keys absentes du FBX | Modificateur appliqué après coup, ou `Import BlendShapes` décoché dans Unity |
| Visème `sil` disparu | Clé vide : déplacer un sommet de façon imperceptible |
| Modèle 100 fois trop petit ou trop grand | `Apply Scalings` différent de `FBX All`, ou échelle non appliquée |
