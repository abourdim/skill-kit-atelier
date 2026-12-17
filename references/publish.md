# Publishing

Everything here is outward-facing: do each step only with the user's yes (an explicit request counts).

## GitHub: the kits site

The kits live in one repo, `abourdim/workshop-diy-kits` (local clone `~/Desktop/00_khedma/teasers/`), served by
GitHub Pages at `https://abourdim.github.io/workshop-diy-kits/`. A new kit is a new folder `<slug>/` there.

1. Add the kit to the root `README.md` list (and regenerate `README.html`, then `cp README.html index.html`:
   the site root is a copy of the README page). `.nojekyll` is already there; `.gitignore` excludes
   `*.onnx`, `*.onnx.json`, `__pycache__/`.
2. Make sure no `_work_*` render folders or huge files are staged (`git status`, `du -sh`). Videos are ~6 MB
   each, fine for git.
3. Commit on a branch or main as the user prefers, push. Pages rebuilds in about 90 s; then check with
   `curl -s -o /dev/null -w "%{http_code}" <url>` for the kit home, one page per language, a video and the logo.
4. Note: the installed `gh` is old: `gh repo edit --visibility public` (no `--accept-visibility-change-consequences`),
   JSON field `isPrivate`; enable Pages with `gh api repos/<o>/<r>/pages --method POST --input pages.json`
   where pages.json is `{"source":{"branch":"main","path":"/"}}` (form fields with -f give a 422).

## Link both ways

- In the project's repo README, add a "Workshop kit" section after the intro (pull request; merge only when the
  user says so):
  ```
  ## Workshop kit

  Running a one-day build workshop (ages 12 and up)? The workshop kit has teasers, a kids' mission book, a facilitator guide and 9:16 videos, in French, English and Arabic:
  **[abourdim.github.io/workshop-diy-kits/<slug>](https://abourdim.github.io/workshop-diy-kits/<slug>/)** (sources: [workshop-diy-kits](https://github.com/abourdim/workshop-diy-kits/tree/main/<slug>)).
  ```
- Set the project repo's homepage to the kit URL: `gh repo edit <o>/<project> --homepage <kit url>`.
- The kit home's first line links back to the project repo.

## Facebook

Use **Claude in Chrome** (the user's own Chrome, signed in); the app's built-in browser is not signed in to Facebook.
Never type credentials; if signed out, ask the user to sign in.
First call `list_connected_browsers`: an empty list means the extension isn't connected to this app (it can take
several tries: the user opens the extension's side panel, checks it is signed in to the same Claude account and
organization as the app, or restarts Chrome). Say so and wait; don't switch to another browser for Facebook.

**Where**: the Facebook page, profile and groups are in `references/facebook-local.md`. That file stays on
this machine (it is git-ignored, the repo only has `facebook-local.example.md`); if it is missing, ask the user
for the page URL and the groups, and write it from the example. Check the account switcher before posting:
its top-right button names the *other* identity ("Basculer sur <profile>" means you are acting as the page).

**Post** (show the full text to the user and get a yes first):
1. On the page, click « Que voulez-vous dire ? », type the text, attach the video by setting the composer's
   hidden file input (find `file-input` inside the composer; never click the upload button: it opens a native picker).
   Use the `_voix_9x16.mp4` version (under 10 MB). A 9:16 video turns the post into a **Reel** automatically.
2. Click « Publier ». Popups to decline unless asked: « Ajouter un bouton Appeler » → « Plus tard »;
   « Vous organisez un évènement ? » → « Publier la publication d'origine ».
3. Verify: the page's Reels tab (`&sk=reels_tab`) → newest thumbnail → `/reel/<id>/`; give the user that link.

Post text pattern (French): emoji + project title (+ "— atelier dès 12 ans" for the kids post), a hook line,
what it is / what kids do (emoji bullets), the honest state ("Premiers pas… bientôt !", "tu fais partie des
premiers testeurs"), links (kit page or booklet, repo), `📬 Infos et inscriptions : contact@workshop-diy.org`
when there is no date, "powered by workshop-diy.org", hashtags (#workshopdiy, the project, #robotique, #maker,
#DIY, #STEM, #ESP32...).

**Share** ("partage", "tous les groupes" = every group listed in `facebook-local.md`):
- Open the reel, the share arrow (button "Partager, N partages") opens the share sheet.
- As the **page**: « Votre story »; then « Partager dans un groupe » for each of the page's groups.
- Switch to the **profile** (« Basculer sur <profile> »), reopen the reel: « Partager maintenant » (feed,
  Ami(e)s), then each of the profile's groups, skipping any group the page already shared into (a group can be
  in both lists). Match groups by their link id (`/groups/<id>/`): two groups can share the same name.
- Each share: pick the group → composer "Créer une publication" → « Publier ». Most local groups answer
  « Merci pour votre publication. Elle a été envoyée aux admins… » (pending approval) — report which.
- The share counter on the reel goes up by one per successful share: use it to verify each one, and to check
  state after a lost connection before retrying (never share twice into the same group).
- Doing 20-odd shares by clicking is slow; a small `javascript_tool` helper works well: open the sheet
  (`[aria-label^="Partager, "]`), « Partager dans un groupe », scroll the list to the end, find the group's
  `a[href*="/groups/<id>"]`, click the `role=button` row that contains that link (the row text is
  "<name>Groupe (Public|Privé)"), wait ~3.5 s, click the visible `[aria-label="Publier"]`, wait ~6 s, return the
  counter and whether the toast says "admins". One share takes ~20 s.
- Don't await the whole list in one call: tool calls drop after ~45 s (even a single share can). Store the helper on
  `window`, start the loop without awaiting it, push each result to `window.__res`, and poll `window.__res` /
  `window.__done` every ~30–40 s. A dropped call doesn't stop the page script: read the state, never rerun blindly.
- Right after `navigate`, the reel page may not be built yet (the share button is null): wait or check before
  starting; helpers on `window` are lost on every navigation, so define them again on each reel.
- When done, switch back to the page so Chrome is left as it was, and close the tabs you opened.
