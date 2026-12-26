# Sources

Pages consultées le 2026-12-26. En cas de désaccord, la page officielle du jour prime sur ce skill.

## VRChat

| Sujet | Page |
| --- | --- |
| Premier avatar, export FBX, descripteur, visèmes | [Creating Your First Avatar](https://creators.vrchat.com/avatars/creating-your-first-avatar/) |
| Rangs et limites mobiles | [Performance Ranks](https://creators.vrchat.com/avatars/avatar-performance-ranking-system/) |
| Taille des paquets | [Avatar Size Limits](https://creators.vrchat.com/avatars/avatar-size-limits/) |
| Armature | [Rig Requirements](https://creators.vrchat.com/avatars/rig-requirements/), que VRChat signale comme en partie ancienne |
| Version de Unity | [Current Unity Version](https://creators.vrchat.com/sdk/upgrade/current-unity-version/) |
| Couches et Write Defaults | [Playable Layers](https://creators.vrchat.com/avatars/playable-layers/), [Avatars](https://creators.vrchat.com/avatars/) |
| Paramètres, 256 bits | [Animator Parameters](https://creators.vrchat.com/avatars/animator-parameters/) |
| Menus, huit contrôles | [Expressions Menu](https://creators.vrchat.com/avatars/expression-menu-and-controls/) |
| PhysBones | [PhysBones](https://creators.vrchat.com/common-components/physbones/) |
| Contacts | [Contacts](https://creators.vrchat.com/common-components/contacts/) |
| Shaders et composants Android | [Android Content Limitations](https://creators.vrchat.com/platforms/android/quest-content-limitations/) |
| Variante par plateforme | [Per-Platform Overrides](https://creators.vrchat.com/avatars/per-platform-avatar-overrides/) |
| Creator Companion | [Getting Started](https://vcc.docs.vrchat.com/guides/getting-started) |

## Blender

[Shape Keys](https://docs.blender.org/manual/en/latest/animation/shape_keys/introduction.html) · [Coutures UV](https://docs.blender.org/manual/en/latest/modeling/meshes/uv/unwrapping/seams.html) · [Weight Paint](https://docs.blender.org/manual/en/latest/sculpt_paint/weight_paint/editing.html) · [Data Transfer](https://docs.blender.org/manual/en/latest/modeling/modifiers/modify/data_transfer.html) · [Retopologie](https://docs.blender.org/manual/en/latest/modeling/meshes/retopology.html) · [Peinture de texture](https://docs.blender.org/manual/en/latest/sculpt_paint/texture_paint/introduction.html) · [Baking](https://docs.blender.org/manual/en/latest/render/cycles/baking.html) · [FBX](https://docs.blender.org/manual/en/latest/files/import_export/fbx.html) · [Ligne de commande](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html) · [API Python](https://docs.blender.org/api/current/)

Pour le corps complet et la topologie : [Stylized Character Workflow](https://studio.blender.org/training/stylized-character-workflow/), Blender Studio, en partie gratuit. Page trouvée et accessible, cours non suivi.

## Unity 2022.3

[Onglet Rig](https://docs.unity3d.com/2022.3/Documentation/Manual/FBXImporter-Rig.html) · [Configurer l'Avatar](https://docs.unity3d.com/2022.3/Documentation/Manual/ConfiguringtheAvatar.html) · [Animator Controller](https://docs.unity3d.com/2022.3/Documentation/Manual/class-AnimatorController.html)

## Écarts avec d'anciens tutoriels

| Dans un ancien tutoriel | Aujourd'hui |
| --- | --- |
| SDK2, `VRC_AvatarDescriptor` 2.0, gestes par Override Controller | SDK3 : Playable Layers, menus, paramètres. SDK2 est obsolète d'après VRChat |
| « Assigner pouce, index et majeur, sinon pas d'IK » | Avertissement propre au SDK2. Doigts facultatifs en SDK3 |
| « Laisser `UpperChest` vide » | Exigence du SDK2 seulement |
| Dynamic Bones | PhysBones. Dynamic Bones est désactivé sur Android/Quest |
| Contraintes Unity | VRChat Constraints. Celles de Unity sont désactivées sur Android/Quest |
| Unity 2019 ou SDK en `.unitypackage` | Unity 2022.3.22f1 et packages gérés par VCC |
| Deux envois manuels pour PC et Quest | Possible, mais `Per-platform override` évite les manipulations |
| Limites chiffrées sans date | [Tableau daté](h-plateformes.md#limites-officielles) |

Les valeurs marquées « réglage du skill » ou « point de départ » viennent de ce projet, pas d'une source officielle.
