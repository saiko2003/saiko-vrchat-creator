# Contribuer

Les issues et pull requests sont bienvenues en français ou en anglais.

## Préparer

Python 3.10 ou plus récent, et `pip install pyyaml`.

```powershell
python -m unittest discover -s tests
```

Ces tests n'utilisent pas le réseau. Ceux de Blender et de Unity sont à part : prérequis et commandes dans [docs/TESTS.md](docs/TESTS.md).

## Proposer une vidéo

Le plus simple : l'issue **Proposer une vidéo**. Pour une pull request :

1. Vérifier que l'identifiant n'est pas déjà dans [`videos.json`](skills/saiko-vrchat-creator/assets/catalog/videos.json).
2. Ouvrir la page. Relever titre, chaîne, langue, durée et chapitres **sans rien inventer**. Un champ inconnu vaut `null`.
3. Copier une entrée existante et la remplir. `origin` vaut `contribution`. Les champs `*_basis` disent d'où vient l'information : titre, page, chapitres.
4. Laisser `watched` à `false`, sauf si vous avez regardé la vidéo entière.
5. Régénérer, puis tester :

```powershell
python skills/saiko-vrchat-creator/scripts/catalog/catalog.py validate
```

```powershell
python skills/saiko-vrchat-creator/scripts/catalog/catalog.py build
```

Refusés : liens raccourcis ou de suivi, rediffusions sans droit, avatars extraits, transcriptions intégrales, vidéos ajoutées pour leur seule promotion. Signaler tout lien avec l'auteur.

## Modifier le skill

- Une seule source : `skills/saiko-vrchat-creator/`. Tout ce que le skill utilise doit rester dans ce dossier.
- `SKILL.md` reste sous 250 lignes. Le détail va dans `references/`.
- Un seuil VRChat change : modifier `assets/limits.json`, le tableau du module H et `SaikoAvatarAudit.cs`. Un test compare les trois.
- Un script Blender écrit seulement dans un dossier `--out` neuf ou vide. L'audit reste en lecture seule.
- Images : rendus réels, dont vous avez les droits, sans métadonnées personnelles.
- Dire dans la pull request ce qui n'a pas été testé.

## Publier une version

1. Mettre à jour `version` dans `SKILL.md` et le [journal](CHANGELOG.md).
2. Lancer tous les tests disponibles, puis `python tools/build_release.py`.
3. Joindre à la version le ZIP et le fichier `.sha256` de `dist/`.

En contribuant, vous acceptez que votre apport soit publié sous [licence MIT](LICENSE).
