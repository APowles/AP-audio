"""Makes a few test clips of the word "week-end" in different spellings, for listening, into voicetest/ (not part of the real audio)."""
import asyncio, os, edge_tts
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'voicetest')
VARIANTS = {
    'a': 'week-end',          # as written
    'b': 'ouiquènde',         # what the clips use now (made for the iPad voice)
    'c': 'ouiquènd',
    'd': 'ouikennde',
    'e': 'ouiquennde',
    'f': 'ouiquène',
}
VOICES = {'denise': 'fr-FR-DeniseNeural', 'henri': 'fr-FR-HenriNeural', 'remy': 'fr-FR-RemyMultilingualNeural'}
SENT = 'Vous sortez beaucoup le {}, et je travaille aussi le {}.'
async def main():
    os.makedirs(OUT, exist_ok=True)
    for vn, v in VOICES.items():
        for k, w in VARIANTS.items():
            await edge_tts.Communicate(SENT.format(w, w), v).save(os.path.join(OUT, f'{vn}-{k}.mp3'))
asyncio.run(main())
