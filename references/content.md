# The documents of a kit

Every Markdown file starts the same way (md2html turns these lines into the page header):

```
<img src="../../assets/logo_wdiy.svg" alt="workshop-diy" height="80">

# <Project title> — <document name>

**powered by [workshop-diy.org](https://workshop-diy.org)**
```

The text before " — " becomes the project name in the header: keep the same project title in all documents
of one language (translated in EN/AR). Every .md also ends with the footer line, in every language
(the .md is read on GitHub too, where md2html's footer doesn't exist):

```
---

*<Project title> · powered by [workshop-diy.org](https://workshop-diy.org)*
``` Then a line with the project repo link and, when the project is not
proven on real hardware, a short blockquote saying what is and isn't done.

Reference: `~/Desktop/00_khedma/teasers/quadruped-robot/fr/` — open the matching file and match its depth.

## 1. `teasers.md` — posts for makers and the general public (~100 lines)

- **Accroches courtes**: 3 one-liners (bio, repo tagline, alt text). Facts and numbers ("8 servos, 1 ESP32-C3").
- **X / Bluesky**: 3–4 posts under 280 characters, each ending with the repo URL and "powered by workshop-diy.org".
- **LinkedIn**: one longer post: what it is, how it is made, what is still to test, call to action.
- **Script vidéo courte (15–20 s)**: the 5-shot table (shot, image, on-screen text) of the project video,
  and a link to it (`../videos/fr/teaser_fr_9x16.mp4`; md2html adds a player).
- **Idées pour une série**: 4–6 follow-up post ideas, one per milestone (board arrives, first print...).
- **Hashtags**.

## 2. `teaser-enfants.md` — announcing the workshop to kids (12+) and parents (~100 lines)

- Video table (5 shots) + link to `teaser_enfants_<l>_9x16.mp4`.
- **Accroches courtes** for kids ("Tu as 12 ans ? Construis ton ... !").
- **Post Instagram / Facebook pour les parents**: what the child does in one day (4 emoji bullets: build, wire,
  program, test), "no prior knowledge needed", then `📅 [date] · 📍 [lieu] · 💶 [prix]` and `👉 Inscription : [lien]`.
- **Story Instagram (3 écrans)**, **Message WhatsApp pour les parents**, **Affiche / flyer** (title, subtitle,
  what you'll do, practical info, QR placeholder), **Hashtags**.

## 3. `atelier.md` — the kids' mission booklet (~300 lines)

One-day workshop (about 6 h, 9 h–16 h), 2 kids per kit, written to the kid ("tu"). Framing: "today your team
becomes a real engineering office". 6–8 **missions**, one badge each; all badges = a diploma. Morning /
afternoon split in a Mermaid flowchart.

Each mission: emoji + name, one-line goal in italics, then short sections:
- an **identity card** table of the project (parts, sizes, weight compared to something familiar, power, control);
- Mermaid diagrams of the object (top view, signal path "le chemin d'un ordre", wiring plan);
- **labs** ("Labo 1 · ...") where kids predict, try and note results;
- assembly steps, with the **règles d'or** (battery unplugged until an adult checks, fingers out of moving parts...);
- a **test log** table and an "enquête" (symptom → check → fix);
- last mission: present your project in 2 minutes, a quiz, "Mes badges" checklist.

If the project never ran for real, the last mission is an *attempt* and the booklet says so as a hook:
"🧪 Secret d'ingénieur : personne ne l'a encore fait marcher en vrai. Tu fais partie des premiers testeurs !"

**Interactive version (`atelier.html`, handmade)**: one self-contained page in the same style (grey background,
yellow highlights, branded header with the FR/EN/عربي switcher): one card per mission, small interactive labs
(sliders/buttons driving an SVG or canvas animation of the mechanism), hints in `<details>`, a quiz with
instant feedback, a "mission done" button per mission saving badges in `localStorage`, the 3D viewer embedded
if the project has one, print styles. Put `<meta name="generator" content="handmade">` in its head so md2html
leaves it alone. Start from `quadruped-robot/fr/atelier.html` and replace the content.

### Building the handmade pages (atelier.html, guide-animateur.html)

These two pages are the biggest job of a kit: about 1 000 lines each of project-specific SVG and JS. Rules that made
them workable:
- **All visible strings in one object** at the top of the script (`L` / `QUIZ` in the booklet, `T` in the guide),
  never inside SVG-building code. Translating is then: copy the page, translate that object and the static HTML
  text, change the few per-language settings. Give EN and AR each to a subagent with the checklist below.
- One function per diagram, drawing from the facts in one place (angles, voltages, timings), so a corrected fact is
  corrected everywhere. Write those facts down from the repo before drawing; translators catch wrong ones, keep
  them consistent with the .md and the videos.
- Check every diagram on a screenshot (`pagecheck.mjs --tiles`): labels clipped at the SVG edge, overlapping
  labels and wrong-way rotations are the usual faults. Animated values (cursor, timeline) should clamp the frame
  time (`dt = clamp((now - last) / 1000, 0, .05)`) so the first frame or a background tab can't jump.

Translator checklist (EN / AR copy of a handmade page):
- `<html lang dir>` (`ar` + `dir="rtl"`), the title, the language switcher's current item;
- number/date locale (`fr-FR`, `en-GB`, `ar-u-nu-latn` for Western digits in Arabic);
- the `localStorage` key gets a language suffix (`<kit>-atelier-en-v1`), so badges don't mix between languages;
- the embedded 3D viewer iframe gets `#embed&lang=en|ar`; links point to the same language's files (`x-en.html`);
- Arabic: keep `svg{direction:ltr}` so coordinates don't mirror; wrap Arabic SVG text with RLE…PDF
  (`\u202B…\u202C`) and Latin names/numbers inside it with an LRI…PDI helper, or the words come out reordered;
  single letters used as diagram labels (C, M) stay Latin with an Arabic legend;
- English: American spelling, "you", shorten labels that grow and check they still fit.

### The project's 3D viewer in the kit

Copy the project's web 3D viewer into `<slug>/robot_3d/` and patch it so the kit can embed it in three languages
(reference: `hexapod-robot/robot_3d/index.html`, first lines of the script):
- `#embed` hides the spec panel and lets the stage fill the frame
  (`const HASH = new URLSearchParams(location.hash.slice(1).replace(/^embed/, 'embed=1'))`);
- `#lang=en|ar` (or `#embed&lang=…`): an `I18N = {en: {...}, ar: {...}}` keyed by the French string, a `T()` lookup,
  and a pass over the text nodes after the UI is built; French stays the default;
- check label tags don't overlap in the default camera view (move a tag to the other side's part or raise it).
Embed it with `<iframe src="../robot_3d/index.html#embed&lang=fr" loading="lazy">`.

## 4. `guide-animateur.md` — the facilitator guide (~500 lines)

Header line: duration · age · kids per kit · number of missions/badges; links to the booklet and the repo.
Open with an "À lire avant tout" blockquote: what is untested, and that the facilitator must build a complete
pilot unit first (name the settings likely to need tuning, with their file).

Sections: 1. Objectifs (what each kid can do/explain at the end) · 2. Public et organisation (adult vs kids) ·
3. La journée en un coup d'œil (timeline table + Mermaid) · 4. How the project works (Mermaid sequence/flow) ·
5. The missions: duration, goal, facilitator script, expected answers, common mistakes, badge criteria ·
6. Préparation en amont (printing, flashing, charging, kits per team) · 7. Sécurité · 8. Matériel (per kit /
shared, quantities, approximate prices) · 9. Dépannage (symptom → cause → fix) · 10. Pour aller plus loin.

Interactive version (`guide-animateur.html`, handmade, same rules): live timeline of the day, a cost/quantity
calculator for N teams, a room plan, guided troubleshooting.

## 5. `index.md` — the kit home (`<slug>/index.md`)

Title "<Project> — tout le kit". First line: bold link to the project repo. One sentence on the project state.
A documents table (rows = documents; columns Français / English / العربية), a link to `coulisses/voix-off.html`,
the 3D viewer if any, then "Vidéos 9:16 · 20 s" with a `.vgrid` of `<figure><video src="...#t=2">` per language.
Copy the `<style>` block and the small script that restarts each video at 0 from `quadruped-robot/index.md`, and
write file names in `<code>` (a plain .mp4 link would make md2html add a second player). End with "Coulisses".

## 6. `coulisses/voix-off.md`

One table per video (shot · FR · EN · AR line), then "Fabrication": the voices (Piper Tom / Ryan, Microsoft
Hamed via edge-tts with the commercial-use caveat), the mix (music −4 dB, −10 dB more under the voice,
−14 LUFS) and the command to regenerate (`make_video.py`).

## Translation

- English: same structure, natural phrasing, "you".
- Arabic: Modern Standard Arabic, unvocalised, digits for numbers, product names and URLs in Latin script.
  File `x-ar.md`; md2html sets `dir="rtl"` and an Arabic font. Keep Mermaid labels short.
