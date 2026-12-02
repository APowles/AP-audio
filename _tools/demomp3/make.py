"""A Level oral demo MP3s: one MP3 per piece of French the oral-card Demo Mode speaks, listed in _tools/demomp3/manifest.json,
made into demoaudio/<clip id>.mp3, with demoaudio/index.json (the list of clips that exist: the page only plays a clip on this list).

Runs on GitHub (the workflow .github/workflows/audio.yml): it needs the internet to reach Microsoft's French Natural voices (edge-tts).
Both voices are men: the examiner's questions (Q) are Henri, the student's model answers (A) are Rémy.
Recorded at normal speed; the page slows them (Speed & pauses) and adds the pauses. Each clip is kept exactly as Microsoft's voice
makes it (48 kbit/s mono 24 kHz MP3): nothing is re-compressed, so the voices keep their full natural quality. Clips already made are skipped, so it can be re-run after demos are edited.

    python3 _tools/demomp3/make.py --max 500      # make up to 500 missing clips; prints "remaining N" at the end
"""
import argparse, asyncio, json, os, re, sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'demoaudio')
MAN = os.path.join(ROOT, '_tools', 'demomp3', 'manifest.json')
VOICES = {'Q': ['fr-FR-HenriNeural'], 'A': ['fr-FR-RemyMultilingualNeural', 'fr-FR-HenriNeural']}   # France French, men only
HAS_WORD = re.compile(r'[A-Za-zÀ-ÿ0-9]')   # a piece with no letter in it (just a closing quote mark) is left to the device voice

def _load(name):
    try:
        return json.load(open(name, encoding='utf-8'))
    except Exception:
        return {}


# Voice text (2 Dec 2026): for a few clips the voice is given a respelling of the sentence (Andrew's rules: silent "plus", Gestapo, "transports en commun", "plein air", grammar placeholders).
# The clip id stays that of the page's own text. Each such clip is remade once; remade.json records which are done.
VT = _load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vt.json'))


async def one(cid, clip, sem, stats):
    dest = os.path.join(OUT, cid + '.mp3')
    async with sem:
        last = None
        for voice in VOICES[clip['sp']]:
            for attempt in range(4):
                try:
                    tmp = dest + '.part'
                    await edge_tts.Communicate(VT.get(cid, clip['text']), voice).save(tmp)
                    if os.path.getsize(tmp) < 1500:
                        raise RuntimeError('clip too small')
                    os.replace(tmp, dest)
                    stats['done'] += 1
                    stats.setdefault('ok', []).append(cid)
                    return
                except Exception as e:  # network hiccup or voice refused: wait, retry, then the next voice
                    last = e
                    await asyncio.sleep(2 + attempt * 3)
        stats['failed'].append((cid, str(last)[:120]))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max', type=int, default=500)
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    clips = {k: v for k, v in json.load(open(MAN, encoding='utf-8'))['clips'].items() if HAS_WORD.search(v['text'])}
    for f in os.listdir(OUT):                      # leftovers from an interrupted run
        if f.endswith('.part'):
            os.remove(os.path.join(OUT, f))
    REM = set(_load(os.path.join(OUT, 'remade.json')) or [])
    todo = [(k, v) for k, v in clips.items() if not os.path.exists(os.path.join(OUT, k + '.mp3')) or (k in VT and k not in REM)]
    stats = {'done': 0, 'failed': []}
    sem = asyncio.Semaphore(a.jobs)
    await asyncio.gather(*(one(k, v, sem, stats) for k, v in todo[:a.max]))
    REM |= {k for k in stats.get('ok', []) if k in VT}
    with open(os.path.join(OUT, 'remade.json'), 'w') as fh:
        json.dump(sorted(REM), fh, separators=(',', ':'))
    pending = sum(1 for k in clips if k in VT and k not in REM)
    have = sorted(k for k in clips if os.path.exists(os.path.join(OUT, k + '.mp3')))
    with open(os.path.join(OUT, 'index.json'), 'w') as fh:
        json.dump(have, fh, separators=(',', ':'))
    remaining = len(clips) - len(have) + pending
    print(f"made {stats['done']}, failed {len(stats['failed'])}, remaining {remaining}")
    for f in stats['failed'][:20]:
        print('  failed', *f)
    if stats['failed'] and stats['done'] == 0:
        sys.exit(1)


asyncio.run(main())
