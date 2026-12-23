# BLOXUP
2D block-character shooter with rocket shoes. Single file (`index.html`) built on Phaser 3.80.1 (loaded from a CDN, so it needs internet).

- **Story:** 8 missions, unlocked in order, with a commander boss (3 lives) in the last one.
- **Bot Battle:** local battle against computer bots (map, bot count, difficulty, time, weapon lock, boss, jets, vehicle). *This is not online multiplayer.*
- **Progress:** upgrades (weapon, armor, shield), outfits, records. Saved in the browser (`localStorage`).
- **Controls:** keyboard + mouse (A/D move, W fly, Space boost, mouse aim/fire, 1-7 or Q weapon, R reload, G grenade, F shield, E leave vehicle, Esc pause) or touch (stick, fire — drag to aim, jump/fly with double-tap boost, grenade, shield, reload).
- **Multiplayer:** not implemented; see `docs/MULTIPLAYER.md`.

## Modes
- **Story** - 8 missions on a mission map; clear one to unlock the next.
- **Hush Survival** - endless waves on any of maps 1-7, all weapons, best time saved.
- **Boss Rush** - five bosses in a row, healed a little between each, best count saved.
- **Bot Battle** - local match against computer bots (not online).
- **Online Multiplayer** - not built yet; shown as "Coming soon". See `docs/MULTIPLAYER.md`.

## Tests
`tests/run.py` runs the real `index.html` in headless Chrome with `tests/phaser-stub.js` standing in for Phaser (menus, saves, all 8 missions, bots, vehicles, touch controls). `tests/soak.py` plays each mission with an AI-driven invulnerable player to look for stalls.
These prove game *logic* and UI behaviour. They do not render the canvas, so graphics must be checked in a real browser.

```
python3 tests/run.py
python3 tests/soak.py
```
(needs Python `playwright` and Google Chrome)

## Desktop controls
Mouse = aim, left click = fire. A/D move, W fly, Space boost, S drop, G grenade, F shield, R reload, 1-7 or Q/scroll = swap weapon, E = exit vehicle, Esc/P = pause. Touch controls hide automatically when a mouse is used.
Tests: `tests/run.py`, `tests/soak.py`, `tests/desktop.py`, `tests/voice.py`, `tests/hud.py`, `tests/howto.py`. In the game: the **?** button on the menu (and HOW TO PLAY in the pause menu) opens a controls and tips guide.

## Credits and licences
- Game engine: [Phaser 3.80.1](https://phaser.io), MIT licence, loaded from jsDelivr.
- Font: Barlow Condensed, SIL Open Font License 1.1, loaded from Google Fonts.
- In-game characters, weapons, maps and effects are drawn by code. Sound effects are generated in the browser. No Roblox logos or official models are used.
- Menu artwork (`assets/*.jpg`) was generated with ChatGPT image generation by the project owner (AI-generated).
- Character voice lines (when added) are generated with ElevenLabs from an original designed voice.
- Full audit: `docs/ASSET_AUDIT.md`.

## Copyright
© 2026 Hush Hush. All rights reserved. Third-party parts (Phaser, Barlow Condensed) keep their own licences, listed above.
