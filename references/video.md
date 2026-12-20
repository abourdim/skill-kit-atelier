# The videos

Two videos per kit, each in FR / EN / AR, each in three versions — 18 files:

| Video | Audience | Name |
|---|---|---|
| Project teaser | makers, general public | `teaser_<l>` |
| Kids teaser | kids 12+ and parents | `teaser_enfants_<l>` |

Versions: `<name>_9x16.mp4` (soft music only), `<name>_voix_9x16.mp4` (music + male voice),
`<name>_voixseule_9x16.mp4` (voice only). All 1080×1920, 20 s, 30 fps, −14 LUFS, peaks ≤ −2 dBFS.

## The format (fixed, because the music is built around it)

Five shots cut at 0 / 4.2 / 8.2 / 12.2 / 16.2 s: those are the music's downbeats (120 BPM, 2 s bars from 0.2 s).
Shots 1–4 each show a picture under a big two-line title; shot 5 is the end card with the big logo.
The header (logo, project title in the video's language, "powered by workshop-diy.org") stays on every frame.

Story that works:
- **Project**: 1 hook ("Ce robot n'existe pas… *encore.*") · 2 the board · 3 the mechanics / 3D print ·
  4 how you use it (phone, browser) · end: "Premiers pas, *bientôt.*" + repo URL.
- **Kids**: 1 "Tu as 12 ans ? *Construis ton …!*" · 2 the electronics · 3 assembling piece by piece ·
  4 "Puis tu le pilotes *avec un téléphone !*" · end: "Atelier <x>, *dès 12 ans.*" + "Une journée pour construire, coder et tester".

Titles: short (≤ 4 words per line), the second line is the yellow highlight. Captions: one short fact line.

## teaser.json

Write one per video and language in `<slug>/coulisses/video_src/`, with the pictures in `video_src/img/`:

```json
{
  "name": "teaser_enfants_fr",
  "lang": "fr",
  "project": "Robot quadrupède",
  "shots": [
    {"image": "img/robot_3d.png", "motion": "zoom", "title": "Tu as 12 ans ?", "highlight": "Construis ton robot !"},
    {"image": "img/board.png",    "motion": "pan",  "title": "Un vrai", "highlight": "cerveau électronique.", "caption": "La carte que tu vas brancher toi-même"},
    {"image": "img/exploded.png", "motion": "spin", "title": "Tu l'assembles", "highlight": "pièce par pièce.", "caption": "4 pattes · 8 moteurs · 1 batterie"},
    {"image": "img/phone.png",    "motion": "rise", "title": "Puis tu le pilotes", "highlight": "avec un téléphone !", "title_size": 84}
  ],
  "end": {"title": "Atelier robot,", "highlight": "dès 12 ans.", "caption": "Une journée pour construire, coder et tester"},
  "voice": ["Tu as douze ans ? Construis ton robot !", "Avec un vrai cerveau électronique.",
            "Tu l'assembles pièce par pièce…", "…puis tu le pilotes avec un téléphone !", "Atelier robot, dès douze ans."]
}
```

- `motion`: `zoom` (slow push in), `pan`, `rise` (slides up from the bottom: good for a phone or a part), `spin`, `none`.
- Optional per shot: `highlight_at`, `caption_at` (seconds into the shot, to land a word on a beat), `title_size` (px).
- Pictures: transparent PNG or SVG renders look best (drop shadow on grey). Good sources in a project repo:
  PCB renders (KiCad 3D viewer / `kicad-cli pcb render`), CAD renders, screenshots of the web UI, photos.
  **Stills from the project's three.js viewer**: copy the viewer to `video_src/capture_robot.html` and turn it into a
  capture page (reference: `hexapod-robot/coulisses/video_src/capture_robot.html`):
  - renderer `new THREE.WebGLRenderer({antialias: true, alpha: true, preserveDrawingBuffer: true})`, and CSS
    `html,body{background:transparent!important;overflow:hidden}` plus hiding every UI element (header, panels, tags,
    hints) and making the stage fill the window (`position:fixed;inset:0`);
  - a `POSES` table, one entry per still: animation time, exploded or not, camera position and target;
  - `window.renderFrame = k => {...}` that sets pose `k`, disables damping, updates the controls and resolves after two
    animation frames; `window.ready` = a promise that resolves once all parts are loaded.
  Then `TRANSPARENT=1 node scripts/capture.mjs video_src/capture_robot.html video_src/img 1 1 0,1,2,3,4` writes
  `t_0.00.png`… with a transparent background; crop/trim them (`ffmpeg ... -vf crop=...` or ImageMagick `-trim`).
  Keep the capture page in `video_src/` so the stills can be redone.

## Voice lines

- Five lines, one per shot; each must fit in its shot: line k starts 0.3 s after cut k, so keep each under
  ~3.5 s (about 8 words in French). mixvo warns when a line runs past its shot: shorten the text.
- Write numbers as words for the voice ("douze ans"), and don't read URLs aloud (they're on screen).
- Piper misreads some French: check a doubtful word with `espeak-ng -v fr --ipa "mot"` and respell it for the
  voice only (make_video.py already turns "bientôt" into "bientot").
- **Arabic: use the `arabic-teaser` skill instead of make_video.py** (same json, same three files): the user approved its livelier result.
  Arabic lines go to Microsoft (edge-tts): unvocalised text reads well with Hamed.
- Arabic captions may mix Latin names and digits ("ESP32‑C3 · 6 مخارج سيرفو · بطارية LiPo 2S"): the template isolates
  each Latin/digit run in a `<bdi>`, so the order stays right to left. Still check the caption on a frame.

## Render

```
python3 scripts/make_video.py video_src/teaser_enfants_fr.json <slug>/videos/fr --fps 5   # quick draft (~1 min)
python3 scripts/make_video.py video_src/teaser_enfants_fr.json <slug>/videos/fr           # final, 30 fps (~5 min)
```

It prints each voice line's duration and the final loudness of the three files. The work folder
`_work_<name>/` (frames, music, voice lines, mixes) is left inside the output folder: delete it once happy
(`rm -r <slug>/videos/*/_work_*`), it must not be committed.

Before showing the user, look at a few frames (e.g. one per shot from `_work_<name>/frames/`, stacked with
`ffmpeg -i a.png -i b.png ... -filter_complex hstack=5`): titles not overflowing, picture well placed, Arabic
right to left. Listen-check facts instead of guessing: loudness printed ≈ −14 LUFS; voice over music +6 to +8 dB.

## Music

`music.py doux out.wav` — the soft style the user chose: warm pads, FM electric piano, kalimba, harmonic finger
bass, soft kick, shaker, brushes; Dmaj7–Bm7–Gmaj7–A6sus, ending on Dmaj9. Every note has 1 ms / 8 ms fades,
ducking has a 4 ms attack, a look-ahead limiter replaces clipping: no crackles. Other styles (`pop`, `tech`,
`chip`) exist but are not used unless the user asks.
