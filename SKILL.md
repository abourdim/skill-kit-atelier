---
name: skill-kit-atelier
description: >-
  Build a complete workshop-diy.org kit for a maker / electronics / robotics project: social teasers, a kids' teaser, a one-day workshop mission booklet for 12-year-olds, a facilitator guide, 9:16 20-second videos (soft music, male voice-over, three versions each), all in French, English and Arabic, every document as .md and .html, with an index page, published on GitHub Pages, linked from the project's repo, and posted and shared on the Workshop Diy Facebook page. Use this whenever the user wants teasers, a workshop (atelier), a kit, promo videos, reels or Facebook posts for one of their projects (a GitHub repo, a board, a robot, a micro:bit or ESP32 build...), even if they only say "teasers", "same thing for this other project", "fais le kit", "atelier pour mon projet" or "post it to facebook".
---

# skill-kit-atelier — le kit workshop-diy d'un projet

A kit turns one hardware/software project into everything needed to announce it and run a one-day workshop
for 12-year-olds. The reference kit is the quadruped robot: live at
https://abourdim.github.io/workshop-diy-kits/quadruped-robot/ , sources in
`~/Desktop/00_khedma/teasers/quadruped-robot/` (repo `abourdim/workshop-diy-kits`). When in doubt about tone,
depth or layout, open the matching file there and match it.

## House rules (the user set each of these; they apply to every file and every frame)

- **Branding everywhere**: workshop-diy logo, the project title, and "powered by workshop-diy.org" on every
  document (header and footer) and on every video frame. `scripts/md2html.py` and the video template do this for you.
- **Light grey background** `#ececec`, dark text, key words highlighted in yellow `#ffd400`.
- **Every document exists as `.md` and `.html`** (run `scripts/md2html.py` after each Markdown change).
- **French first**, then English and Arabic (Arabic is right to left). Get the French validated before translating
  when the user is around to validate; if they say "go" / ask for all languages, do all three.
- **« tu »** everywhere in French (also when addressing parents and facilitators in posts); "you" in English.
- **Be honest about the project's state.** Read the repo first: what is designed, built, tested? Never claim
  something works if it hasn't run on real hardware. Turn it into a hook instead ("first steps coming soon",
  "tu fais partie des premiers testeurs").
- **Voices: male only.** FR Piper `fr_FR-tom-medium`, EN Piper `en_US-ryan-medium`, AR Microsoft `ar-SA-HamedNeural`.
  **Arabic videos: use the [`arabic-teaser`](https://github.com/abourdim/arabic-teaser) skill** (same teaser json): its voice reads all the text and the captions follow it.
- **Music: the soft style** (`music.py doux`): warm pads, electric piano, kalimba, finger bass, shaker. No
  crackles, the bass must be audible. Don't swap in another style unless asked.
- **Status every ~33 s** during long work (rendering, publishing): one short line on what is happening.
- Kids are 12: lots of animation, diagrams (Mermaid), missions, badges, quizzes, "genius" framing. Not childish.

## Workflow

1. **Understand the project.** Clone/read the repo (README, hardware, firmware, CAD, web UI). Note: what it does,
   parts and cost, what kids can build in one day, what is proven vs not yet tested, good visuals
   (renders, PCB images, screenshots, a 3D viewer). Ask only what you can't find (workshop date/place/price are
   often unknown: leave `[date]`, `[lieu]` placeholders, and in posts point to contact@workshop-diy.org).
2. **Set up the folder** in the kits repo (`~/Desktop/00_khedma/teasers/`, published as `abourdim/workshop-diy-kits`):
   ```
   <slug>/index.md                          kit home: links to everything + video grid
   <slug>/{fr,en,ar}/teasers[-en|-ar].md, teaser-enfants*, atelier*, guide-animateur*   (+ .html)
   <slug>/videos/{fr,en,ar}/teaser_<l>_9x16.mp4, teaser_<l>_voix_9x16.mp4, teaser_<l>_voixseule_9x16.mp4
                                         and the same three for teaser_enfants_<l>
   <slug>/coulisses/voix-off.md             voice-over script table (3 languages) + how it was made
   <slug>/coulisses/video_src/              teaser json files + pictures used, so videos can be re-rendered
   ```
   File names: French `x.md`, English `x-en.md`, Arabic `x-ar.md` (md2html reads the language from that).
   Add the kit to the root `README.md` list.
3. **Write the four documents in French** — see `references/content.md` for what each contains.
4. **Make the videos** — see `references/video.md`. Two videos (project teaser, kids teaser) × 3 languages × 3 versions.
5. **Translate** to English and Arabic (natural, not literal; Arabic in Modern Standard Arabic, unvocalised).
6. **HTML**: `python3 scripts/md2html.py <slug>/*/*.md <slug>/index.md <slug>/coulisses/voix-off.md`.
   The workshop booklet and facilitator guide also get a handmade interactive HTML (see content.md); md2html
   never overwrites a page marked `<meta name="generator" content="handmade">`.
7. **Check**: `python3 scripts/checklinks.py <slug> README.md README.html` (every local link resolves) and
   `node scripts/pagecheck.mjs <slug>/index.html <slug>/*/*.html ...` (every page opens headless with no console
   error, exception or failed load; also each viewer fragment on its own, e.g. `"<slug>/robot_3d/index.html#embed&lang=ar"`).
   Look at the handmade pages with `--tiles <dir>` (viewport screenshots down the page) and fix anything clipped or
   overlapping. Then: videos play, header shows logo + title + powered by, every .md ends with the footer line.
8. **Publish** — see `references/publish.md`: commit + push the kits repo (GitHub Pages rebuilds in ~90 s), link the
   kit from the project's own README (pull request, merge only when the user says so) and set both repos' homepage.
9. **Facebook** (only when asked) — see `references/publish.md` (page and groups: `references/facebook-local.md`, local only): post on the Workshop Diy page with the voiced
   video, then share to the page story, the user's profile and all groups.

## Things that need the user's OK first

Publishing is outward-facing, so ask (or have the explicit request) before: making a repo public, enabling
Pages, merging a PR, posting or sharing on Facebook (show the exact post text first), and before sending
text to an online voice service (edge-tts sends the Arabic lines to Microsoft). Downloading new tools or voice
models also needs a yes.

## Scripts (in `scripts/`, run with python3 / node)

| Script | What it does |
|---|---|
| `md2html.py <file.md>...` | Branded, self-contained HTML next to each .md: inlined logo, title, powered-by, FR/EN/عربي switcher, RTL for Arabic, Mermaid diagrams, inline player under any linked .mp4, print styles. |
| `make_video.py <teaser.json> <out_dir>` | Whole video pipeline: builds the page from `templates/teaser.html`, renders 600 frames in headless Chrome, soft music, voice lines, mix at −14 LUFS, three MP4s. `--fps 5` for a quick draft, `--skip-frames` to redo audio only. |
| `make_video.py --check` | Preflight: Chrome, node, ffmpeg, piper, edge-tts, the two Piper voices, numpy/scipy. Run it before the first render. |
| `capture.mjs`, `music.py`, `mixvo.py` | The pieces make_video.py calls; usable alone (see their headers). `TRANSPARENT=1 node capture.mjs ...` keeps the alpha channel (3D viewer stills). |
| `checklinks.py <dir or file>... [--exclude video_src]` | Local link checker for .html and .md. |
| `pagecheck.mjs <page>... [--tiles dir]` | Opens pages headless, reports console errors / exceptions / failed loads, optional viewport tiles (never one full-page shot: past ~10 000 px it comes out corrupted). |

Dependencies: Chrome (or `CHROME=`), Node 22+, ffmpeg, python3 with numpy, scipy, markdown; `piper` (pip
`piper-tts`) and `edge-tts` for voices. Piper models: `$PIPER_MODELS`, else `~/.local/share/piper-voices`, else
`~/Desktop/00_khedma/teasers/tools/voix-piper/`. If piper/edge-tts aren't on PATH, set `PIPER=` / `EDGE_TTS=` to the
binaries (for example in a venv). Install them once in `~/.local/share/skill-kit-atelier/venv`
(`python3 -m venv ~/.local/share/skill-kit-atelier/venv && ~/.local/share/skill-kit-atelier/venv/bin/pip install piper-tts edge-tts`,
after the user's yes for the download): make_video.py finds that venv by itself, while a venv in a scratchpad is gone
in the next session.
