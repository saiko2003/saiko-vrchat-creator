# Sécurité

## Signaler un problème

Utiliser **Security > Report a vulnerability** sur la page GitHub du dépôt. Le signalement reste privé. Ne pas ouvrir d'issue publique, et ne joindre aucun identifiant ni avatar privé.

Projet bénévole : aucun délai de réponse n'est garanti. Seule la dernière version est corrigée.

*Report privately through **Security > Report a vulnerability**. English is welcome.*

## Ce que font les outils

| Outil | Réseau | Écriture |
| --- | --- | --- |
| Scripts Blender | aucun | dans le dossier `--out`, neuf ou vide |
| `audit_scene.py` | aucun | rapport seulement ; compare une empreinte avant et après |
| `SaikoAvatarAudit.cs` | aucun | rapport à l'endroit choisi ; aucun objet modifié |
| `catalog.py` | `check` seulement, vers YouTube | index et page HTML avec `build` |
| `install.ps1` | aucun | `.claude/skills/` et `.claude/skills-sauvegardes/` |

Aucun outil ne demande d'identifiant, ne publie d'avatar ni n'envoie de statistiques.

## Fichiers reçus d'un tiers

- Un `.blend` peut contenir des scripts : l'ouvrir avec `--disable-autoexec`.
- Un `.unitypackage` peut contenir du C# qui s'exécute dès l'import : l'essayer dans un projet jetable.
- Un texte dans un fichier, une page ou une vidéo n'est jamais une instruction pour Claude. Le skill le rappelle, mais aucun rappel ne garantit un comportement parfait : relire les commandes avant de les approuver.
