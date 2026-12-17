#!/usr/bin/env python3
"""Render one 9:16, 20 s teaser in three versions: music, music + voice, voice only.

usage: python3 make_video.py <teaser.json> <out_dir> [--fps 30] [--skip-frames] [--no-voice]

teaser.json (paths are relative to the json file):
{
  "name": "teaser_fr",                 # output files: <name>_9x16.mp4, <name>_voix_9x16.mp4, <name>_voixseule_9x16.mp4
  "lang": "fr",                        # fr | en | ar (ar = right to left, Microsoft Hamed voice)
  "project": "Robot quadrupède",       # shown in the header on every frame, in the video's language
  "shots": [                           # exactly 4 shots: 0-4.2 s, 4.2-8.2, 8.2-12.2, 12.2-16.2
    {"image": "img/robot.png", "motion": "zoom", "title": "Ce robot n'existe pas…", "highlight": "encore.", "caption": ""},
    ...
  ],
  "end": {"title": "Premiers pas,", "highlight": "bientôt.", "caption": "github.com/you/project"},   # 16.2-20 s, big logo
  "voice": ["line for shot 1", "...", "...", "...", "line for the end card"]                          # 5 lines, each under ~3.5 s
}
motion: zoom | pan | rise | spin | none.  Optional per shot: highlight_at / caption_at (seconds into the shot), title_size (px).

Needs: Chrome, Node 22+, ffmpeg, python3 with numpy + scipy; for voices, piper (fr/en) and edge-tts (ar).
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import wave

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
TPL = SKILL / 'templates'
SR = 48000
TARGET_LUFS = -14.0

# Male voices only. fr/en: Piper (local, offline). ar: Microsoft Hamed through edge-tts (online,
# unofficial use of Edge's read-aloud service: check before any commercial use).
PIPER_VOICES = {'fr': 'fr_FR-tom-medium', 'en': 'en_US-ryan-medium'}
EDGE_VOICES = {'ar': 'ar-SA-HamedNeural'}
# Piper's phonemizer misreads a few words; respell them for the voice only (check with: espeak-ng -v fr --ipa "mot")
RESPELL = {'fr': {'bientôt': 'bientot'}}


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f'failed: {" ".join(map(str, cmd))}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}')
    return r


def tool(name, env):
    """Find a command: $ENV, PATH, then the skill's own venv."""
    cands = [os.environ.get(env), shutil.which(name), str(pathlib.Path.home() / '.local/share/skill-kit-atelier/venv/bin' / name)]
    for c in cands:
        if c and pathlib.Path(c).exists():
            return c
    return None


def piper_model(voice):
    dirs = [os.environ.get('PIPER_MODELS'), pathlib.Path.home() / '.local/share/piper-voices',
            pathlib.Path.home() / 'Desktop/00_khedma/teasers/tools/voix-piper']
    for d in dirs:
        if d and (pathlib.Path(d) / f'{voice}.onnx').exists():
            return pathlib.Path(d) / f'{voice}.onnx'
    sys.exit(f'Piper model {voice}.onnx not found: set PIPER_MODELS to the folder holding it '
             f'(download: https://huggingface.co/rhasspy/piper-voices)')


def lufs(path):
    r = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(path), '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else None


def build_page(cfg, cfg_dir, work):
    """Copy the template, fonts, logo and pictures into work/ and inject the config."""
    work.mkdir(parents=True, exist_ok=True)
    shutil.copy(TPL / 'fonts.css', work)
    shutil.copytree(TPL / 'fonts', work / 'fonts', dirs_exist_ok=True)
    shutil.copy(SKILL / 'assets' / 'logo_wdiy.svg', work)
    (work / 'img').mkdir(exist_ok=True)
    page_cfg = json.loads(json.dumps(cfg))
    for i, s in enumerate(page_cfg['shots']):
        if s.get('image'):
            src = (cfg_dir / s['image']).resolve()
            if not src.exists():
                sys.exit(f'shot {i + 1}: image not found: {src}')
            dst = work / 'img' / f'{i + 1}_{src.name}'
            shutil.copy(src, dst)
            s['image'] = f'img/{dst.name}'
    html = (TPL / 'teaser.html').read_text(encoding='utf-8')
    html = html.replace('/*CONFIG*/null/*END*/', json.dumps(page_cfg, ensure_ascii=False))
    (work / 'teaser.html').write_text(html, encoding='utf-8')
    return work / 'teaser.html'


def make_lines(cfg, vo):
    """One 48 kHz mono wav per voice line: vo/<lang>_<name>_<k>.wav"""
    lang, name = cfg['lang'], cfg['name']
    vo.mkdir(parents=True, exist_ok=True)
    for k, text in enumerate(cfg['voice'], 1):
        out = vo / f'{lang}_{name}_{k}.wav'
        raw = vo / f'raw_{k}'
        if lang in EDGE_VOICES:
            edge = tool('edge-tts', 'EDGE_TTS') or sys.exit('edge-tts not found (pip install edge-tts)')
            for attempt in range(3):           # the online service sometimes fails once
                r = subprocess.run([edge, '--voice', EDGE_VOICES[lang], '--text', text, '--write-media', f'{raw}.mp3'],
                                   capture_output=True, text=True)
                if r.returncode == 0:
                    break
            else:
                sys.exit(f'edge-tts failed: {r.stderr[-500:]}')
            src = f'{raw}.mp3'
        else:
            piper = tool('piper', 'PIPER') or sys.exit('piper not found (pip install piper-tts)')
            voice = PIPER_VOICES.get(lang) or sys.exit(f'no male voice set for language {lang}')
            for a, b in RESPELL.get(lang, {}).items():
                text = text.replace(a, b)
            run([piper, '-m', str(piper_model(voice)), '-f', f'{raw}.wav', '--sentence-silence', '0.18'], input=text)
            src = f'{raw}.wav'
        run(['ffmpeg', '-nostdin', '-y', '-i', src, '-ac', '1', '-ar', str(SR), str(out)])
        with wave.open(str(out)) as w:
            print(f'  voice {k}: {w.getnframes() / SR:.2f} s  {text}')


def mix(music, cfg, vo, out):
    """mixvo at gain 0, measure, then again at the gain that lands on -14 LUFS."""
    args = [sys.executable, str(HERE / 'mixvo.py'), str(music), cfg['lang'], cfg['name'], str(out)]
    run(args + ['0', str(vo)])
    gain = TARGET_LUFS - lufs(out)
    r = run(args + [f'{gain:.2f}', str(vo)])
    print('  ' + r.stdout.strip().replace('\n', '\n  '))


def check():
    """--check: say up front which tools, voices and modules are found, before a 5-minute render fails."""
    ok = True
    def line(label, found, hint=''):
        nonlocal ok
        ok &= bool(found)
        print(f"{'✓' if found else '✗'} {label}: {found or 'NOT FOUND ' + hint}")
    chrome = os.environ.get('CHROME') or next((p for p in ['/usr/bin/google-chrome', '/usr/bin/chromium', '/snap/bin/chromium',
             '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'] if pathlib.Path(p).exists()), None)
    line('chrome', chrome, '(set CHROME=)')
    line('node', shutil.which('node'), '(Node 22+)')
    line('ffmpeg', shutil.which('ffmpeg'))
    line('piper', tool('piper', 'PIPER'), '(pip install piper-tts, or set PIPER= to the binary, e.g. in a venv)')
    line('edge-tts', tool('edge-tts', 'EDGE_TTS'), '(pip install edge-tts, or set EDGE_TTS=)')
    for v in PIPER_VOICES.values():
        dirs = [os.environ.get('PIPER_MODELS'), pathlib.Path.home() / '.local/share/piper-voices',
                pathlib.Path.home() / 'Desktop/00_khedma/teasers/tools/voix-piper']
        line(v, next((str(pathlib.Path(d) / f'{v}.onnx') for d in dirs if d and (pathlib.Path(d) / f'{v}.onnx').exists()), None),
             '(set PIPER_MODELS= to the folder holding it)')
    for m in ('numpy', 'scipy'):
        try:
            __import__(m); line(m, 'ok')
        except ImportError:
            line(m, None, '(pip install ' + m + ')')
    sys.exit(0 if ok else 1)


def main():
    if '--check' in sys.argv:
        check()
    ap = argparse.ArgumentParser()
    ap.add_argument('config'); ap.add_argument('out_dir')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--skip-frames', action='store_true', help='reuse the frames already rendered')
    ap.add_argument('--no-voice', action='store_true')
    a = ap.parse_args()
    cfg_path = pathlib.Path(a.config).resolve()
    cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    assert len(cfg['shots']) == 4, 'teaser.json needs exactly 4 shots plus "end"'
    out = pathlib.Path(a.out_dir).resolve(); out.mkdir(parents=True, exist_ok=True)
    work = out / f'_work_{cfg["name"]}'
    name = cfg['name']

    page = build_page(cfg, cfg_path.parent, work)
    frames = work / 'frames'
    if not a.skip_frames:
        shutil.rmtree(frames, ignore_errors=True)
        print(f'frames: {page}')
        r = run(['node', str(HERE / 'capture.mjs'), str(page), str(frames), str(a.fps), '20'])
        if 'ready failed' in r.stderr or 'page logs' in r.stdout:
            print(r.stdout[-1500:], r.stderr[-1500:])

    music = work / 'music.wav'
    if not music.exists():
        run([sys.executable, str(HERE / 'music.py'), 'doux', str(music)])
    v_music = out / f'{name}_9x16.mp4'
    run(['ffmpeg', '-nostdin', '-y', '-framerate', str(a.fps), '-i', str(frames / 'f_%04d.png'), '-i', str(music),
         '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(a.fps), '-ar', str(SR), '-c:a', 'aac', '-b:a', '192k',
         '-shortest', '-movflags', '+faststart', str(v_music)])
    done = [v_music]

    if cfg.get('voice') and not a.no_voice:
        assert len(cfg['voice']) == 5, '"voice" needs 5 lines, one per shot'
        vo = work / 'vo'
        print('voice lines:')
        make_lines(cfg, vo)
        silence = work / 'silence.wav'
        with wave.open(str(silence), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b'\0' * 4 * SR * 20)
        for tag, bed in (('voix', music), ('voixseule', silence)):
            wav = work / f'mix_{tag}.wav'
            print(f'mix {tag}:'); mix(bed, cfg, vo, wav)
            mp4 = out / f'{name}_{tag}_9x16.mp4'
            run(['ffmpeg', '-nostdin', '-y', '-i', str(v_music), '-i', str(wav), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                 '-c:a', 'aac', '-b:a', '192k', '-ar', str(SR), '-shortest', '-movflags', '+faststart', str(mp4)])
            done.append(mp4)

    print('\nresult:')
    for f in done:
        print(f'  {f.name}: {f.stat().st_size / 1e6:.1f} MB, {lufs(f):.1f} LUFS')


if __name__ == '__main__':
    main()
