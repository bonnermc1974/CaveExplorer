# Cave Explorer — Design and Requirements

Working title: **Cave Explorer** (not final).

## 0. Project purpose and reasons

A follow-up to the Space Asteroids project, using the same process: the requirements and design are refined in this markdown (prompts from me, wording and hole-finding by AI), and the code is generated 100% by AI from this document.

This game is **derived but original**: it borrows the *collect-the-dots-while-being-chased* idea from the maze-chase genre, but the maze is randomly generated, never ends, scrolls in every direction, and the player fights back with a gun instead of power pellets.

## 1. Game Summary

A desktop 2D top-down maze game. The player is an explorer in an endless cave. The cave is a randomly generated maze that keeps generating in whatever direction the player travels, forever. There is no exit and no level completion: the goal is to score as many points as possible by collecting coins, finding treasure, and shooting the four beasts (spider, wolf, bear, bat) that hunt the explorer.

- Technology: **Python 3 + pygame** (same as Asteroids).
- **Fullscreen** at the desktop's native resolution, 60 FPS. `F11` toggles windowed mode (handy for development).
- The view is **moderately zoomed out**: about 48 tiles across, bigger than a single arcade board so it feels like a maze, but small enough that 4 beasts are a real threat (§5.1). (First playtest at 120 tiles across was far too big: beasts never found the explorer.)

## 2. Is this doable? (technical feasibility)

Yes. The only part that is not standard is the **infinite maze**, and it has a well-known solution: **chunked, deterministic generation** (§5). The world is split into square chunks. A chunk is generated only when the camera gets near it, from a seed computed from the world seed and the chunk's coordinates. The openings between neighboring chunks are decided by a hash of the shared edge, so two chunks always agree on where they connect without either one needing the other to exist first. This gives an unlimited map in every direction with a small, bounded amount of memory and work per frame.

Everything else (grid movement, line-of-sight chase AI, bullets, pickups, scrolling camera) is ordinary 2D game code.

## 3. Visual Style

- Simple, flat 2D shapes drawn with pygame primitives (no image assets required). Top-down view.
- **Ground (corridors):** brown. A slightly varied brown (subtle per-tile shade) is allowed so scrolling is easy to perceive.
- **Walls:** straight, axis-aligned blocks. Dark grey/stone colored with a lighter top edge so they read as raised. No jagged rock shapes.
- **Sprite size:** tiles are small (§5.1), so characters are drawn about **1 tile wide** with a thin dark outline, so they read clearly on the brown floor. Collision still uses the tile grid. The bear is the largest; the spider and bat are a bit smaller.
- **Explorer:** a basic person seen from above: head (with a hat brim), shoulders/torso, two arms, two legs. Legs and arms alternate (2–4 frame walk cycle) while moving; standing pose when stopped. The figure faces its current direction (up/down/left/right).
- **Beasts:** simple, but each must clearly look like what it is:
  - **Spider:** round dark body, eight thin bent legs, small red eyes. Legs twitch while moving.
  - **Wolf:** grey, elongated body, pointed snout, pointed ears, tail. Legs animate.
  - **Bear:** large, round, brown-black body, round ears, short snout. Slight waddle.
  - **Bat:** dark body with two wide wings that flap; small ears.
  - Each beast faces its movement direction.
- **Coins:** small gold circles, one per corridor tile (like dots).
- **Ammo pack:** small green/olive box with a bullet icon or "5" on it.
- **Treasure:** a gold-and-brown chest that gently glints/pulses so it stands out.
- **Bullets:** small bright yellow dots or short streaks.
- No screen shake. Effects (beast death puff, pickup sparkle) are short and never hide the play field.

## 4. Game Flow

### 4.1 Splash Screen
- Shown at launch and after every game over.
- Title, top-10 high-score list (rank, name, score, seed), and a **Start** button (mouse click, Enter, Space, or gamepad A/Start).
- **Seed option:** press `S` (or gamepad Y) to type a map seed before starting, to replay a known cave. Leave it blank for a random seed. The current seed is shown on the splash screen when one is entered.

### 4.2 Starting / Countdown
- The field is shown frozen with the explorer at the start position.
- A **3 – 2 – 1** countdown is shown, then play begins.
- The same countdown runs after every respawn.

### 4.3 Losing a Life
1. A beast touches the explorer. Controls stop; a short death animation plays (~1 s).
2. All active beasts are removed. Their respawn timers restart (§8.7).
3. The explorer is placed back at the **start position** (world origin). The map is kept exactly as it was: collected coins stay gone, uncollected items stay where they are. Since the cave is endless in every direction, the player can simply head off in a new direction from the start rather than walking back to where they died.
4. **All bullets are lost** (ammo resets to 0).
5. The 3 – 2 – 1 countdown runs, then play resumes with 2 seconds of invulnerability (explorer blinks).

### 4.4 Game Over
- Player starts with **3 lives**.
- After the last life, the final score and the **map seed** are shown for ~5 seconds.
- If it makes the top 10, the player enters a name (max ~12 characters, Enter to confirm). Saved to `highscores.json` along with the seed.
- Gamepad name entry: D-pad up/down changes the letter, right/A moves to the next letter, left/B goes back, Start confirms.
- Return to the splash screen.

### 4.5 Pause
- `P` or `Esc` (gamepad Start) pauses. Paused screen shows "PAUSED" and the current map seed, with `P`/`Esc` = resume and `Q` = quit to the splash screen.
- On the splash screen, `Esc` exits the game (needed since the game is fullscreen).

## 5. The World: Infinite Maze

### 5.1 Grid
- The world is a grid of **tiles**, each either WALL or FLOOR.
- **Tile size is set so about 48 tiles fit across the screen**: tile px = screen width ÷ 48 (40 px on a 1920 × 1080 monitor, ~53 px on 2560 × 1440). This keeps the amount of maze visible the same on every monitor, and keeps gameplay rules that mention "a screen" consistent. The 48 is a tunable setting (`TILES_ACROSS`).
- Corridors are exactly **1 tile wide**; walls are 1 tile thick (maze-chase look).
- The maze is built on **maze cells**: maze cell (cx, cy) maps to tile (2·cx + 1, 2·cy + 1). The tile between two adjacent cells is FLOOR if they are connected, WALL otherwise. Tiles at even/even positions are always WALL (pillars).
- At 16:9 that is about **48 × 27 tiles** visible (about 24 × 13 maze cells): larger than a classic maze-chase board, and the full map is unlimited.
- A **"screen"** in gameplay rules (item caps, spawn and leash distances) always means this reference **48 × 27 tile** area centered on the given spot, regardless of the actual monitor.

### 5.2 Chunks
- The world is divided into **chunks of 16 × 16 maze cells** (32 × 32 tiles, a bit smaller than a screen). Chunk coordinates are integers in both directions, including negative.
- **World seed:** a random seed picked at the start of each game, or entered by the player on the splash screen (§4.1). The seed is shown on pause and game over screens so a cave can be replayed for testing. The start chunk is (0, 0).
- **Chunk seed** = hash(world seed, chunk x, chunk y). All randomness in a chunk (layout, coins, items, dens) uses only this seed, so a chunk is always rebuilt the same way.
- **Generation ring:** every frame, any chunk within **2 chunks** of the chunk the camera is in must exist. Since the screen is about 1.5 × 0.85 chunks, this guarantees the map is always ready well before it scrolls into view. Generation of one chunk must take well under one frame (target < 5 ms); at most 1–2 chunks are generated per frame, nearest first.
- **Unloading (not needed yet):** chunk data is small (~10 KB), so the first version keeps every visited chunk in memory; only the drawn images of far-away areas are freed. If needed later, chunks farther than 4 chunks from the camera may be removed from memory. Their **changes** (collected coins, taken ammo/treasure, dead-end state) are kept in a small per-chunk "delta" record, so if the player comes back, the chunk is rebuilt from its seed and the delta is re-applied. The map the player has seen never changes.

### 5.3 Maze generation inside a chunk
1. **Border openings.** For each of the 4 edges of the chunk, decide which cells on the edge connect to the neighboring chunk. The decision for a shared edge is computed from hash(world seed, edge id), where the edge id is the same for both chunks that share it. Each edge has **2–4 openings**, spread along the edge (no two adjacent). This keeps the world well connected.
2. **Spanning maze.** Generate a perfect maze over the 16 × 16 cells (randomized depth-first "recursive backtracker" for long winding corridors, or a blend with randomized Prim's for more branching — tune by feel). A perfect maze guarantees every cell in the chunk is reachable, including every border opening.
3. **Braiding (remove many dead ends).** For each dead end (a cell with exactly one opening), with probability **~70%** knock out one extra wall to a random neighbor (avoid creating 2 × 2 open rooms). The remaining **~30%** stay as dead ends. Result: plenty of loops to escape around corners, but enough real dead ends that running into one with a beast behind you is a genuine way to get trapped. The 70% is a tunable setting.
4. **Dens.** Carve the beast dens for this chunk (§8.2). A den is never braided and never counts as a dead end for ammo.
5. **Start area (chunk 0,0 only).** A small fixed area around the origin is guaranteed open: the start cell has at least 3 exits and no beast den within 8 cells.

The exact path to a treasure or ammo pack should not be obvious: corridors wind, and loops mean the shortest route is not the first one that looks right.

### 5.4 Reachability
- Every floor tile in the world is reachable from the start. This follows from: each chunk is internally connected (step 2), and every shared edge has openings on both sides (step 1).

## 6. Camera and Scrolling

- The camera follows the explorer, keeping them at the center of the screen, with light smoothing (lerp) so motion is not jerky.
- No wrap-around. Moving in any direction simply reveals more map; the world is generated ahead of the camera (§5.2).
- **Map is always fully revealed** (everything in view is drawn). See §13 for a future "dark mode".

## 7. Explorer (Player)

### 7.1 Movement
- Grid-based movement along corridors, drawn smoothly between tiles (not jumping tile to tile).
- Speed: **7 tiles per second** (tunable). Beasts move at the same speed.
- Controls: **Arrow keys** and **WASD** both work at the same time (WASD for left-handed play), plus a **gamepad** (§7.4).
- **Hold to move:** the explorer moves only while a direction key is held. Releasing all direction keys stops the explorer at the next tile center (so it always rests aligned to the grid). The explorer keeps facing its last direction while stopped.
- Holding a direction into a wall: the explorer stays put, facing that way.
- **Turn assist:** while moving, if the player holds a new direction that is blocked right now, the explorer keeps going in its current direction and takes the turn at the first tile where it opens up (as long as the key is still held). This makes cornering feel responsive (a must for this genre).
- If two direction keys are held, the most recently pressed one wins.
- Pressing the opposite direction reverses immediately.

### 7.2 Shooting
- Fire: **Space**.
- Fires one bullet in the direction the explorer is facing (works while moving or standing still). Needs ammo; with 0 bullets, pressing fire does nothing (a short "click" sound is optional).
- Bullet speed: **21 tiles per second** (3× player speed). It travels straight along the corridor with **no range limit**, and is stopped (disappears) by the first wall it hits.
- One bullet kills any beast. A bullet that hits a beast is consumed.
- Fire rate limit: 1 shot per 0.3 s.
- **Start with 0 bullets. Maximum 5 bullets** carried.
- All bullets are lost when the explorer dies.

### 7.3 Collisions
- Explorer touching a beast (hitboxes overlap, ~70% of a tile) = lose a life (unless invulnerable).
- Walking over a coin, ammo pack, or treasure collects it immediately.

### 7.4 Gamepad
- Any controller pygame recognizes (Xbox-style layout assumed). Keyboard and gamepad work at the same time; a controller can be plugged in or out during play.
- **Move:** D-pad or left stick. The stick uses a dead zone (~0.4) and the larger axis wins, so it acts like 4 direction buttons. Hold to move, same as the keys.
- **Fire:** A (also right trigger).
- **Pause:** Start. **Back / quit from pause:** B.
- Menus (splash, pause, name entry) are fully usable with the gamepad.

## 8. Beasts (Spider, Wolf, Bear, Bat)

### 8.1 General
- Four beast types: **spider, wolf, bear, bat**, each with one special ability (§8.6). All share the base behavior below.
- **At the start of each life, up to 6 beasts are alive:** types cycle spider, wolf, bear, bat, spider, wolf. (Playtest 2: 4 was far too easy. Playtest 3: 8 was too hard.) They appear quickly, staggered 0.5 s apart starting 1 s after play begins.
- **Rising pressure:** for every **3 minutes the explorer stays alive** (in the current life), the beast limit goes up by 1: 7 beasts after 3:00, 8 after 6:00, and so on. Extra beasts cycle through the types in order (spider, wolf, bear, bat, spider…). Extra beasts use the normal den spawn rules. Hard cap of **16 beasts** (tunable).
- Losing a life resets the timer and the limit back to 6. The HUD shows the current beast count / limit.
- Beasts move on the same grid as the explorer, at the **same speed** (7 tiles/s), except the wolf (§8.6).
- Beasts cannot pass through walls. Beasts pass through each other (no beast-beast collisions) to avoid traffic jams.

### 8.2 Dens (spawn points)
- Each beast type spawns only from **its own dens**.
- **A den is a 1-tile room off a path:** a single floor cell, opening onto one corridor only, like a tiny side pocket. It is part of the maze (the explorer can step into it), but it holds no coin and no item.
- Dens are generated per chunk from the chunk seed: about **2–3 dens per chunk** (so every beast type almost always has a den within spawn range), each randomly assigned one of the four beast types, placed beside a random corridor cell. Never within 6 cells of the start.
- A den is drawn as a slightly darker floor tile with a small mark in its beast's color, so the player can learn where danger comes from.
- **Spawn rule:** a beast spawns at the **nearest den of its type that is 10–32 tiles from the explorer** (straight-line distance). It may be on screen: since the whole map is visible, the player can see it come out. If no den of that type is in range, try again in 1 s (the player will move into range).

### 8.3 States and line of sight
Each beast is in one of three states:

| State | Behavior |
| --- | --- |
| **Wander** | Moves through corridors. At each junction it picks a random open direction, never reversing unless it is in a dead end. 35% of the time it instead takes the turn that heads toward the explorer (beasts drift your way without knowing exactly where you are). |
| **Chase** | Has line of sight to the explorer. Moves toward the explorer's current tile. |
| **Search** | Lost sight. Goes to the tile where it **last saw** the explorer, then looks again. |

- **Line of sight** = the beast and the explorer are in the **same row or same column** with no wall tile between them, at **any distance** (unlimited sight down a straight hallway). Corridors are straight lines, so this is exactly "can see down the hallway". Diagonal sight is not used. In practice it is capped at 60 tiles (more than a screen).
- Wander → Chase: as soon as line of sight exists.
- Chase → Search: line of sight is lost (the explorer turned a corner). The beast remembers the last tile where it saw the explorer (usually the corner where they turned) and the direction they were moving.
- Search: the beast moves to that last-seen tile. On arrival, it turns in the direction the explorer was last seen moving, if possible, and checks line of sight. If the explorer is visible, back to Chase. If not, **it gives up** and returns to Wander. ("If they aren't there, then it's over.")
- Because beasts and explorer have the same speed, the explorer escapes by breaking line of sight with turns; the beast never "knows" where the explorer is unless it can see them.

### 8.4 Leash (staying relevant in an infinite world)
- If a beast is more than **36 tiles** (just past the screen edge) away from the explorer for more than **3 s**, it is removed silently (not a kill, no points) and its respawn timer starts. This keeps beasts near the action as the player explores.

### 8.5 Death
- Killed by bullets (1 for most, 2 for the bear): short death effect, **+200 points**.

### 8.6 Beast Abilities

| Beast | Ability |
| --- | --- |
| **Bear** | Takes **2 shots** to kill. Flashes when hit the first time. |
| **Wolf** | Moves at **1.25×** the explorer's speed (8.75 tiles/s): it can run you down in a straight hallway. |
| **Spider** | Every **6–10 s** it leaves a **web** on the tile it's on (not right next to the explorer, not on items or the start). Stepping on a web holds the explorer in place for **5 s**; they can still turn and shoot. The web is used up when the explorer breaks free. Webs fade after 60 s; at most 12 exist at once. Beasts ignore webs. |
| **Bat** | Flies at **0.95×** the explorer's speed (6.65 tiles/s), so a quick player can slowly pull away. **Sonar:** whenever the explorer is within **16 tiles** (straight-line, through walls), the bat knows exactly where they are and path-finds to them, even without line of sight. Purple rings pulse from it while tracking. Breaking line of sight does not shake it off; you have to get out of range or shoot it. Out of range it acts like any other beast. |

### 8.7 Respawn
- After a beast is removed (killed, leashed, or cleared on player death), a replacement of that type spawns after a random **2–3 seconds** (§8.2 rules), as long as the beast limit (§8.1) allows it. When the limit rises, the new beast spawns within 2–3 seconds.
- At game start and after each respawn countdown, beasts appear one by one (e.g. first at 2 s, then staggered ~1 s apart) so the player is not swarmed instantly.

## 9. Collectibles

### 9.1 Coins
- Every floor tile has one coin when generated, except: the start tile, den tiles, and tiles holding an ammo pack or treasure.
- **+5 points** each. Once collected, gone forever (remembered in the chunk delta, §5.2).
- Since the map is infinite there is no "all coins collected" event.

### 9.2 Ammo packs
- Each pack refills ammo **up to the 5-bullet cap** (e.g. 2 bullets + pack = 5, not 7).
- If the explorer already has 5 bullets, walking over a pack does **not** pick it up; it stays for later.
- **Rare and hard to get to.** Ammo packs appear **only at the end of dead ends** (never in an ordinary corridor), and only in the "deep" ones:
  - The dead-end branch must be at least **3 cells long** from its last junction, and not right at a chunk edge, so grabbing ammo means committing to a corridor you can be trapped in.
  - Prefer dead ends that are far, by walking distance, from the chunk's border openings (buried inside the maze).
  - A qualifying dead end gets a pack with ~25% chance.
- **Measured: about 1.1 packs per screen on average** (raised after playtest 3). Each chunk gets 1 or 2 packs (30% / 70%) if it has enough suitable dead ends, at least 8 cells apart. More than 4 on one screen happens on roughly 1 screen in 4,000. This is decided from the chunk's own seed only, so the same seed always gives the same cave regardless of the order chunks were explored in.
- Taken packs do not come back.

### 9.3 Treasure
- **+1000 points.**
- **Cap: at most 1 treasure visible on a screen.** Guaranteed by layout: only chunks where `cx % 2 == 0` may hold a treasure (90% chance), and only in a small window in the middle of the chunk (14 tiles wide, 2 tiles tall). Any two treasures are then more than a screen apart. Measured: about 0.6 treasures per screen, never 2 visible at once. Treasures do not respawn once taken, but new ones keep appearing as new cave is revealed.
- Placed among the cells farthest (by walking distance) from the chunk's border openings: deep inside the maze, behind loops, so the route to it is not obvious.
- Taken treasure does not come back.

## 10. Scoring

| Event | Points |
| --- | --- |
| Coin | 5 |
| Beast shot | 200 |
| Treasure | 1000 |

- Extra life every **10,000 points** (tunable; can be turned off).

## 11. HUD

- Top bar, drawn over the play field, semi-transparent background:
  - Score
  - Lives (small explorer icons)
  - Bullets (bullet icon × count, max 5)
  - Beasts: current count / limit, and time until the next +1 beast
  - Distance from start in cells (e.g. "Depth: 142") — a fun stat for an endless map.
- Small text popups at pickup spots (+5 optional, +200, +1000) that float up and fade in ~0.7 s.

## 12. Sound

Sound is low priority. All sounds are generated in code (simple synthesized tones, no audio files), like Asteroids.

- **Gunshot:** a short "pew" (quick descending square/saw sweep).
- **Coin:** a **very quiet, low** short ding. It plays constantly while running through corridors, so it must stay soft and unobtrusive.
- **Treasure:** a special, more noticeable sound (e.g. a short rising 3–4 note arpeggio / chime).
- Optional, quiet: ammo pickup, beast death, player death.
- `M` toggles mute.

## 13. Future Ideas (not in first version)

- **Dark mode:** only a light radius around the explorer is visible (and/or remembered fog of war). The renderer should draw the world first, then a darkness overlay, so this can be added later without restructuring.
- More beast abilities or new beast types (the four current abilities are in §8.6).
- Mini-map of explored area.
- Difficulty that rises with distance from start (more dens, faster beasts, fewer ammo packs).
- Sound effects (footsteps, coin, shot, beast growls).

## 14. Code Structure (suggested)

Mirror the Asteroids layout:

```
main.py              entry point
config.py            all tunable numbers (speeds, sizes, chances, caps, scores)
game/
  app.py             main loop, states (splash, countdown, playing, paused, game over)
  world.py           chunk manager: generate / load / unload, tile queries, deltas
  mazegen.py         per-chunk maze generation, edge-opening hashing, braiding
  items.py           coins, ammo packs, treasure, placement with caps
  player.py          explorer movement, turn buffering, shooting, drawing
  beasts.py          beast types, state machine (wander/chase/search), line of sight
  spawner.py         dens, spawn/respawn timers, leash
  bullet.py          bullets
  sound.py           synthesized sound effects
  camera.py          follow camera, world↔screen transforms
  render.py          tile, wall, item and sprite drawing (primitive shapes)
  input.py           keyboard + gamepad merged into one set of actions
  hud.py / ui.py     HUD, splash, seed entry, high-score entry
  highscores.py      load/save top 10
```

All randomness for the map goes through the chunk seed (never Python's global `random`), so the same world seed always produces the same cave — useful for debugging and for sharing seeds later.

## 15. Decisions Log

Confirmed:

1. **Lives:** 3, extra life every 10,000 points.
2. **Respawn after death:** back at the original start spot, map unchanged. The cave is endless in all directions, so the player can head a new way.
3. **Bullets lost** when dying. **Ammo cap: 5.**
4. **Controls:** Arrow keys and WASD (both active), Space fires in the facing direction.
5. **Gamepad support** (D-pad/left stick, A fires, Start pauses), in addition to keyboard.
6. **Hold to move:** the explorer moves only while a direction key is held.
7. **Sound:** pew-pew gun, very quiet low coin ding, special treasure sound; everything else optional.
8. **Line of sight:** straight hallways only, unlimited distance.
9. **Fullscreen** (zoom level: see 18).
10. **Dens** are 1-tile rooms off a path.
11. **Bullets** fly until they hit a wall (no range limit).
12. **Beast abilities** (§8.6): bear 2 shots, wolf 1.25× speed, spider webs (5 s stuck), bat sonar tracking.
13. **More dead ends:** ~30% of dead ends kept, so getting trapped is real.
14. **+1 beast every 3 minutes alive**, resets on death, cap 16.
15. **Ammo is rare and hard to reach:** only at the end of dead ends (3+ cells), about 1.1 per screen.
16. **Splash screen + top-10 high scores** (same style as Asteroids).
17. **Map seed** shown on pause/game over, saved with high scores, and can be entered on the splash screen to replay a cave.
18. **6 beasts** at the start of each life, spawning close and fast. Bat speed 0.95×.
19. **Zoom:** about 48 tiles across. Playtest 1 at 120 was far too big: beasts had no chance. Treasure and ammo were retuned to match.

Defaults still assumed (change if wanted):

20. **Beast count** means beasts **alive** near the explorer, not strictly visible on screen.
21. Ammo packs are left on the floor if the player is already at 5 bullets.
22. Beasts ignore coins and items (walk over them without picking anything up).
23. No penalty for standing still (may revisit after playtesting).
24. Coin sound is a very short soft tick with slight random pitch variation, so it doesn't drone at ~7 coins per second.
