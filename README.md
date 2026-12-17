<img src="assets/logo_wdiy.svg" alt="workshop-diy" height="80">

# skill-kit-atelier — le kit workshop-diy d'un projet

**powered by [workshop-diy.org](https://workshop-diy.org)**

Un skill pour [Claude Code](https://claude.com/claude-code). À partir d'un projet maker (un dépôt GitHub : robot, carte ESP32, micro:bit…), il fabrique tout le kit pour l'annoncer et animer un atelier d'une journée avec des enfants dès 12 ans :

- des **teasers** pour les réseaux (X, Bluesky, LinkedIn) ;
- un **teaser enfants** : post pour les parents, story, message WhatsApp, affiche ;
- un **carnet de missions** pour les enfants, avec badges, labos et quiz ;
- un **guide de l'animateur** : déroulé, préparation, matériel, dépannage ;
- **18 vidéos 9:16 de 20 s** : 2 vidéos × 3 langues × 3 versions (musique douce, musique + voix d'homme, voix seule) ;
- tout en **français, anglais et arabe**, chaque document en `.md` et `.html`, avec le logo, le titre du projet et « powered by workshop-diy.org » partout ;
- une page d'accueil du kit, la publication sur GitHub Pages et le lien depuis le dépôt du projet ;
- sur demande, un **post sur la page Facebook Workshop Diy** et son partage dans les groupes.

Exemple de kit produit : **[Robot quadrupède](https://abourdim.github.io/workshop-diy-kits/quadruped-robot/)** (sources : [workshop-diy-kits](https://github.com/abourdim/workshop-diy-kits)).

## Installer

```
git clone https://github.com/abourdim/skill-kit-atelier ~/.claude/skills/skill-kit-atelier
```

Ensuite, dans Claude Code :

```
/skill-kit-atelier https://github.com/abourdim/<ton-projet>
```

ou en langage courant : « Fais le kit atelier complet pour https://github.com/abourdim/<ton-projet> ». Claude demande ton accord avant de publier quoi que ce soit (GitHub, Facebook).

## Ce qu'il faut sur la machine

- Google Chrome ou Chromium (sinon, indique son chemin dans `CHROME=`), Node 22 ou plus, ffmpeg ;
- Python 3 avec `numpy`, `scipy` et `markdown` ;
- pour les voix : `piper-tts` (français et anglais, hors ligne) et `edge-tts` (arabe, voix Microsoft Hamed, en ligne : usage non officiel, à vérifier avant un usage commercial) ;
- les modèles Piper `fr_FR-tom-medium` et `en_US-ryan-medium` ([rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices)), dans le dossier `PIPER_MODELS` ou dans `~/.local/share/piper-voices`.

## Contenu

| Fichier | Rôle |
|---|---|
| `SKILL.md` | Les règles de la maison et le déroulé, de la lecture du dépôt à Facebook |
| `references/content.md` | Ce que contient chaque document du kit |
| `references/video.md` | Le format des vidéos (5 plans calés sur la musique) et l'écriture des voix |
| `references/publish.md` | GitHub Pages, liens entre dépôts, post et partages Facebook |
| `scripts/make_video.py` | Une vidéo complète en 3 versions, à partir d'un petit fichier de réglages JSON |
| `scripts/md2html.py` | Page HTML aux couleurs workshop-diy, avec sélecteur de langue FR / EN / عربي |
| `scripts/music.py`, `scripts/mixvo.py`, `scripts/capture.mjs` | Musique douce, mixage voix + musique, rendu des images dans Chrome |
| `scripts/checklinks.py` | Vérifie que chaque lien local des pages .html et .md mène à un fichier |
| `scripts/pagecheck.mjs` | Ouvre chaque page dans Chrome sans écran, signale les erreurs de console, captures d'écran par tranches |
| `templates/teaser.html` | Le modèle de vidéo 1080×1920 |

Police Hanken Grotesk : SIL Open Font License 1.1.
