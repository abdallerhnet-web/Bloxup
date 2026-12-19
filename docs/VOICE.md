# THE LITTLE MENACE - voice identity and audio system

Original fictional character. Mischievous, creepy-funny, youthful-sounding; whispers before surprises, laughs at odd moments, occasional streamer-style fourth-wall reactions. Not an existing character, creator or real child.

## Status
- Integration: done and tested (see tests).
- Audio files: **not added yet** (8 needed, see `assets/voice/manifest.json`). No placeholder audio is shipped.
- Final ElevenLabs voice: not chosen (two saved candidates in the manifest).
- Text for `menace_chat_reaction` and `menace_random` is a proposal for the owner to approve.

## Events
| Game event | Clip | Rules |
|---|---|---|
| Game begins | menace_surprise (giggle) | always |
| Enemy newly on screen (after 3 s) | menace_enemy_spotted | 60%, ~15 s cooldown |
| Confirmed player kill | menace_kill | 40%, ~6 s cooldown. Never on miss, damage-only hit, or bot kills |
| Player eliminated | menace_eliminated | waits for current clip, ~3 s cooldown |
| Mission/match won | menace_victory | always (waits if needed) |
| Boss arrives / 5-kill streak | menace_hush_signature | 50%, ~90 s cooldown, waits for current clip. Also the menu replay button |
| Triple kill | menace_chat_reaction | 60%, ~45 s cooldown |
| 25 s with no enemy near | menace_random | 50%, ~30 s cooldown |

Never two voice clips at once. Priority-3 lines (signature, eliminated, victory) wait for the current clip (up to 3 s) and then play; lower ones are dropped. Cooldowns are jittered +-15%. After a clip ends there is a 2 s quiet gap for low-priority lines.

## Settings
Settings -> Voice volume (Off/25/50/75/100, default 80), saved in the existing save. Master Sound -> Muted also silences voice. Sound effects are separate and unchanged.

## Failure handling
Files are preloaded when the menu opens. A missing or failed file is skipped silently; the replay button stays hidden unless the signature clip loaded; the game never depends on audio. Playback promises are caught, so browser autoplay blocks are harmless (first play always follows a click/tap).

## Tests
`python3 tests/voice.py` (33 checks, silent stand-in clips). It proves triggers, priorities, cooldowns, volume and failure handling, not how the voice sounds.
