# NEXORA — audio notes

**Narration.** One voice for the whole film: `en-US-AvaMultilingualNeural` (rate +2%), generated line by line and cached by a hash of voice + text, so audio from an old script can never be reused. Every line is placed on the exact footage moment it describes. Lines are EQ'd and lightly compressed, then the whole narration track is loudness-normalised to -16 LUFS in a single pass.

**Music.** One synthesised composition, not several tracks: a four-chord loop (Am – F – C – G) at 108 BPM. Its layers follow the story: hook = pad only; problem = beat fades in; reveal = riser, then full groove; shop and Test Lab = steady drive; benchmark = same groove; close = resolves and fades. It ducks about 60% under the voice.

**Sound design.** Typing clicks on typed words, a soft blip each time the candidate count changes, a low tone on a held commit, a chime on each confirmed commit, a soft whoosh on every cut, and two brand hits (reveal and close).

**Source.** Everything is generated locally by `video/final/build_final.py`; no third-party music or sound files are used, so there are no licence concerns.
