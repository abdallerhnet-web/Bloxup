# BLOXUP character voice

Direction: young, quirky, slightly high-pitched, mischievous, unpredictable. Not a deep military voice. Original voice designed with ElevenLabs; no existing character or person imitated.

## Status
- Two voice-design rounds done (6 candidates, ids in `assets/voice/manifest.json`). **Final voice not yet chosen** (needs a human ear).
- MP3s **not yet generated/added**. The game works without them.

## How lines play
| Event | Line(s) |
|---|---|
| First tap in main menu / replay button | catchphrase |
| Mission start | catchphrase first, then alternates hush / catchphrase (55%) |
| Kill | 28%: Not today / Wrong neighbourhood / That's my favourite / Hehehe next |
| Triple kill / 5-kill streak | You saw nothing / Built different |
| Health below 30% (once per life) | RUNNN |
| Big hit (35%) / death | Oopsie |
| 3 hits in 2.5s (70%) / mission lost | Bro, relax |
| Boss arrives | Who invited this guy |
| Mission won | Built different |

Global 3.5 s cooldown, one voice at a time, no repeat of the last 4 lines. Voice volume: Settings, "Voice volume" (separate from effects); master Mute also silences voice.

## Adding files
Generate each line with the saved voice_id, model `eleven_v4`, using `v4_prompt` from the manifest. Save as `assets/voice/<id>.mp3`, then set `present` and `generation_id` in the manifest.

## Tests
`python3 tests/voice.py` checks triggers, cooldown, volume, mute and the replay button with silent stand-in clips.
