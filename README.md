# Skyline Sprint

A portable, single-file Three.js endless runner: guide a cyan courier across a neon rooftop skyway, collect energy rings, and use the open lane through coral barriers.

## Run

Serve this directory over HTTP (internet access is needed once for the pinned Three.js CDN module):

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Open `http://127.0.0.1:8765/`. There is no build step, package install, art asset, or remote server component.

## Controls

- **Move:** Left/Right arrows or A/D. Holding a key does not skip lanes.
- **Mobile:** horizontal swipe, tap the left/right half of the game view, or use the on-screen arrows.
- **Pause/resume:** HUD pause button, P, or Escape. The game auto-pauses when its tab is hidden.
- **Restart:** HUD restart button, pause-screen restart, game-over restart, or R. Enter/Space starts or restarts where appropriate; Enter/Space also resumes a paused run.
- **Sound:** music-note button. Audio is synthesized after a user gesture; mute is remembered locally.

Score is `floor(distance in metres) + 25 × rings`. The best total score and mute preference use guarded `localStorage`. Speed rises from 10.5 to 29 world units/second.

## Architecture

- Inline ES module imports **Three.js 0.170.0**; no other dependency.
- Explicit states: `menu`, `playing`, `paused`, `over`; every new run uses the central `resetRun()` path.
- `requestAnimationFrame` supplies a delta clamped to 50 ms. Gameplay (`simulate`) is separate from presentation (`present`). Only `playing` advances score, entities, and difficulty.
- Distance-driven spawning picks a safe lane near the previous safe lane before blocking one or two other lanes. Spawn spacing grows slightly with speed, preserving reaction time. Ring trails mark the safe line.
- Swept z hit tests sample the player's actual interpolated x coordinate at crossing time to avoid tunneling and unreliable lane-change pickups/collisions.
- Repeated geometry and materials are shared. One scene contains recycled road segments, parallax procedural buildings/windows, a jointed low-poly runner, ring glows, particles, and pooled pickup bursts.
- DPR is capped at 2. Camera distance/height/FOV reframe for portrait and landscape. CSS includes safe-area insets and 390×844-friendly layouts.

## Browser test API — v1.0.0

Available at `window.__SKYLINE__` after module initialization:

```js
const game = window.__SKYLINE__;
game.version;       // "1.0.0"
game.getSnapshot(); // state, score, best, rings, distance, speed,
                    // player {lane, x, z}, entity counts, muted, version

game.spawnPickup(lane, z);  // true for lane 0/1/2 and finite world z
game.spawnBarrier(lane, z); // same validation
// Entities enter the normal simulation; helpers never directly change score, rings, player position, or state.
game.clearEntities();       // removes active obstacles/pickups; normal spawning continues
```

Lane `0` is left, `1` middle, `2` right. Z increases toward the camera and the player is at **z = 4.2**. For natural hit processing, start a run with the real button, clear distant rows, and place a test entity about `0.3` units behind the player in z:

```js
let s = game.getSnapshot();
game.clearEntities();
game.spawnPickup(s.player.lane, s.player.z - 0.3);
// Wait for at least one animation frame: the regular update collects it.

s = game.getSnapshot();
game.spawnBarrier(s.player.lane, s.player.z - 0.3);
// The next regular update handles collision and enters "over".
```

Call `clearEntities()` before deterministic pickup/collision checks so natural rows cannot interfere. The spawn scheduler remains active, but newly generated rows begin far ahead at z = -96.