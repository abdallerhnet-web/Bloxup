# BLOXUP online multiplayer — status and requirements

**Status: not implemented.** The game menu shows "Online multiplayer · coming soon" (disabled).
"Bot Battle" is *local* single-player against computer bots and is labelled as such.

Everything below is what is needed before anything may be called multiplayer. None of it exists yet.

## 1. Online rooms
- A server process (Node + WebSocket, e.g. `ws`, Colyseus or Socket.IO) hosting rooms of 2–8 players.
- Room codes / invite links, a lobby (map, mode, time limit), ready check, host or server-owned settings.
- Room lifecycle: create, join, start, finish, destroy; capacity and idle timeouts.

## 2. Player synchronisation
- Fixed server tick (e.g. 30 Hz). Clients send input state (move, aim angle, fire, jump/fly, boost, grenade, shield, weapon, reload), not positions.
- The simulation in `Index.html` (`step`, `move`, `shoot`, `boom`) is currently coupled to rendering and `Math.random`; it must be extracted into a deterministic shared module with a seeded RNG so server and clients run the same code.
- Client-side prediction for the local player, snapshot interpolation for others, reconciliation on server correction.

## 3. Matchmaking
- Queue by mode and region; simple skill rating or none for a first version.
- Fill rooms with bots only if clearly marked as bots.

## 4. Server-authoritative combat
- The server owns health, ammo, fuel, cooldowns, projectiles, explosions, pickups, vehicles and kills.
- Clients never report hits or damage; the server validates fire rate, ammo and movement speed (anti-cheat basics).
- Lag compensation for hitscan-like fast projectiles (sniper) if required.

## 5. Disconnect and reconnect
- Heartbeat/timeouts; mark a player disconnected and keep their slot for a grace period (e.g. 30 s).
- Session token so a reconnecting client resumes the same player, receives a full snapshot, then deltas.
- Decide what happens to the idle character (invulnerable/removed) and to scores.

## 6. Also needed
- Hosting (a WebSocket-capable host), TLS, rate limiting, abuse/profanity handling for names.
- Accounts or at least anonymous IDs if records/skulls are ever stored server-side (today saves are local `localStorage`).
- Automated tests that run two simulated clients against one server.
