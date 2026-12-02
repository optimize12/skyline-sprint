# Skyline Sprint

Hyper-casual endless runner in a single HTML file. Three.js (pinned CDN, ES module), no build step.

## Play
- Desktop: ←/→ or A/D to switch lanes · P or Esc pause · R restart · Space start/restart
- Mobile: swipe or tap a side to switch lanes · tap ⏸ to pause · tap to restart after a run

## Features
- Auto-running low-poly runner (procedural geometry only), three lanes
- Barriers + collectible energy rings, always-survivable spawn patterns (safe path continuity)
- Speed ramp 11→25 u/s with FOV kick, distance score, best saved to localStorage
- Synthesized SFX + tempo-aware music loop (WebAudio, unlocked by first tap), mute persisted
- Portrait-safe camera framing, responsive HUD with safe-area insets
- Read-only QA hooks on `window.__sprint` (state getters + deterministic spawners for testing)

## Verification
Tested in a real Chromium: keyboard movement, ring pickup, barrier collision → game over,
pause/resume, instant restart, best-score persistence, mobile emulation (390×844) with
CDP touch input for swipe/tap, and zero console errors.
