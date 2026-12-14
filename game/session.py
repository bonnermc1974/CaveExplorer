"""One game in progress: world, explorer, beasts, bullets, score, lives."""
import math
import random

import config
from game.actors import Beast, Bullet, Player
from game.world import START_TILE, World


class Slot:
    """One beast 'place'. Slots 0-3 are spider/wolf/bear/bat; extra slots cycle types."""

    def __init__(self, kind, delay):
        self.kind = kind
        self.beast = None
        self.timer = delay


class Session:
    def __init__(self, seed, sounds):
        self.seed = seed
        self.sounds = sounds
        self.world = World(seed)
        for _ in range(9):
            self.world.ensure_around(*START_TILE, budget=25)
        self.score = 0
        self.lives = config.START_LIVES
        self.next_extra_life = config.EXTRA_LIFE_EVERY
        self.time = 0.0
        self.popups = []        # [x, y, text, age, color]
        self.particles = []     # [x, y, vx, vy, age, life, color]
        self.coin_events = []   # tiles whose coin was just taken (for the renderer)
        self._reset_life()

    # --- life cycle -------------------------------------------------------------
    def _reset_life(self):
        self.player = Player(START_TILE)
        self.bullets = []
        self.ammo = 0
        self.fire_cd = 0.0
        self.invuln = config.INVULNERABLE_TIME
        self.alive_time = 0.0
        self.stuck = 0.0
        self.webs = {}           # tile -> age in seconds
        types = config.BEAST_TYPES
        self.slots = [Slot(types[i % len(types)], config.INITIAL_SPAWN_DELAYS[i % len(config.INITIAL_SPAWN_DELAYS)])
                      for i in range(config.BASE_BEASTS)]
        self.take_pickups()

    def respawn(self):
        """After a death: back to the start. Map unchanged, bullets lost."""
        self._reset_life()

    @property
    def beasts(self):
        return [s.beast for s in self.slots if s.beast]

    @property
    def beast_limit(self):
        return min(config.MAX_BEASTS, config.BASE_BEASTS + int(self.alive_time // config.EXTRA_BEAST_EVERY))

    @property
    def next_beast_in(self):
        if self.beast_limit >= config.MAX_BEASTS:
            return None
        return config.EXTRA_BEAST_EVERY - (self.alive_time % config.EXTRA_BEAST_EVERY)

    @property
    def depth(self):
        x, y = self.player.pos
        return int(math.hypot(x - START_TILE[0], y - START_TILE[1]) / 2)

    # --- scoring ------------------------------------------------------------------
    def add_score(self, pts):
        self.score += pts
        while self.score >= self.next_extra_life:
            self.next_extra_life += config.EXTRA_LIFE_EVERY
            self.lives += 1
            px, py = self.player.pos
            self.popups.append([px, py - 1, "EXTRA LIFE", 0.0, (140, 255, 140)])
            self.sounds.play("extra_life")

    def take_pickups(self):
        tx, ty = self.player.near_tile
        w = self.world
        if w.take_coin(tx, ty):
            self.coin_events.append((tx, ty))
            self.add_score(config.SCORE_COIN)
            self.sounds.play("coin")
        item = w.item_at(tx, ty)
        if item == "ammo" and self.ammo < config.MAX_BULLETS:
            w.remove_item(tx, ty)
            self.ammo = min(config.MAX_BULLETS, self.ammo + config.AMMO_PACK_SIZE)
            self.popups.append([tx, ty, "AMMO", 0.0, (200, 240, 120)])
            self.sounds.play("ammo")
        elif item == "treasure":
            w.remove_item(tx, ty)
            self.add_score(config.SCORE_TREASURE)
            self.popups.append([tx, ty, "+%d" % config.SCORE_TREASURE, 0.0, (255, 220, 90)])
            self._burst(tx, ty, (255, 220, 90), 24)
            self.sounds.play("treasure")

    # --- per frame ----------------------------------------------------------------
    def fire(self, direction=None):
        """Shoot. With a direction, turn that way first (aiming while planted)."""
        if direction:
            self.player.facing = direction
        if self.fire_cd > 0:
            return
        if self.ammo <= 0:
            self.sounds.play("empty")
            self.fire_cd = config.FIRE_COOLDOWN
            return
        self.ammo -= 1
        self.fire_cd = config.FIRE_COOLDOWN
        x, y = self.player.pos
        self.bullets.append(Bullet(x, y, self.player.facing))
        self.sounds.play("pew")

    def update(self, dt, want_dir, planted=False):
        """Advance the game. Returns 'died' if the explorer was caught.
        planted: fire is held, so the explorer finishes the current step and stands still."""
        self.time += dt
        self.alive_time += dt
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.invuln = max(0.0, self.invuln - dt)
        w = self.world
        p = self.player

        w.ensure_around(*p.near_tile)
        if self.stuck > 0:
            self.stuck = max(0.0, self.stuck - dt)
            if want_dir:
                p.facing = want_dir          # can still turn to aim and shoot
            if self.stuck == 0:
                self.webs.pop(p.tile, None)
        elif planted:
            p.update(dt, w, None)            # finish the step in progress, then stop
            self.take_pickups()
            self._check_web()
        else:
            p.update(dt, w, want_dir)
            self.take_pickups()
            self._check_web()

        for b in self.beasts:
            b.update(dt, w, p)
        self._update_webs(dt)

        for bullet in self.bullets:
            hit = bullet.update(dt, w, self.beasts)
            if hit:
                self._hit_beast(hit)
        self.bullets = [b for b in self.bullets if b.alive]

        self._update_spawns(dt)
        self._update_effects(dt)

        if self.invuln <= 0:
            px, py = p.pos
            for b in self.beasts:
                bx, by = b.pos
                if abs(bx - px) < config.HIT_DISTANCE and abs(by - py) < config.HIT_DISTANCE:
                    return "died"
        return None

    def _check_web(self):
        if self.invuln > 0:
            return
        p = self.player
        t = p.near_tile
        if t in self.webs:
            p.tile, p.target, p.t, p.dir = t, None, 0.0, None
            self.stuck = config.WEB_STUCK_TIME
            self.popups.append([t[0], t[1], "STUCK!", 0.0, (235, 235, 255)])
            self.sounds.play("web")

    def _update_webs(self, dt):
        for t in list(self.webs):
            self.webs[t] += dt
            if self.webs[t] > config.WEB_LIFETIME and not (self.stuck > 0 and t == self.player.tile):
                del self.webs[t]
        ptile = self.player.near_tile
        for b in self.beasts:
            if b.kind != "spider":
                continue
            b.web_timer -= dt
            if b.web_timer > 0:
                continue
            t = b.near_tile
            near_player = abs(t[0] - ptile[0]) + abs(t[1] - ptile[1]) <= 1
            if t in self.webs or near_player or self.world.item_at(*t) or t == START_TILE:
                b.web_timer = 0.5            # try again a little later
                continue
            b.web_timer = random.uniform(*config.WEB_INTERVAL)
            self.webs[t] = 0.0
            while len(self.webs) > config.MAX_WEBS:
                oldest = max(self.webs, key=self.webs.get)
                if self.stuck > 0 and oldest == self.player.tile:
                    break
                del self.webs[oldest]

    def _hit_beast(self, beast):
        beast.hp -= 1
        if beast.hp > 0:
            beast.hit_flash = 0.25
            beast.stun = config.HIT_STUN_TIME
            bx, by = beast.pos
            self.popups.append([bx, by, "STUNNED", 0.0, (255, 255, 255)])
            self._burst(bx, by, (255, 255, 255), 6)
            self.sounds.play("hit")
            return
        self._kill_beast(beast)

    def _kill_beast(self, beast):
        for s in self.slots:
            if s.beast is beast:
                s.beast = None
                s.timer = random.uniform(*config.RESPAWN_DELAY)
        bx, by = beast.pos
        self.add_score(config.SCORE_BEAST)
        self.popups.append([bx, by, "+%d" % config.SCORE_BEAST, 0.0, (255, 255, 255)])
        self._burst(bx, by, config.BEAST_COLORS[beast.kind], 18)
        self.sounds.play("beast_die")

    def _update_spawns(self, dt):
        limit = self.beast_limit
        while len(self.slots) < limit:
            k = len(self.slots)
            kind = config.BEAST_TYPES[k % len(config.BEAST_TYPES)]
            self.slots.append(Slot(kind, random.uniform(*config.RESPAWN_DELAY)))
        px, py = self.player.pos
        for i, s in enumerate(self.slots):
            if i >= limit:
                break
            if s.beast:
                bx, by = s.beast.pos
                if math.hypot(bx - px, by - py) > config.LEASH_DIST:
                    s.beast.far_time += dt
                    if s.beast.far_time > config.LEASH_TIME:
                        s.beast = None
                        s.timer = random.uniform(*config.RESPAWN_DELAY)
                else:
                    s.beast.far_time = 0.0
                continue
            s.timer -= dt
            if s.timer <= 0:
                den = self._pick_den(s.kind)
                if den:
                    s.beast = Beast(s.kind, den, i)
                else:
                    s.timer = config.SPAWN_RETRY

    def _pick_den(self, kind):
        px, py = self.player.near_tile
        best, best_d = None, None
        occupied = {b.near_tile for b in self.beasts}
        for x, y, t in self.world.dens_near(px, py, config.SPAWN_MAX_DIST):
            if t != kind or (x, y) in occupied:
                continue
            d = math.hypot(x - px, y - py)
            if config.SPAWN_MIN_DIST <= d <= config.SPAWN_MAX_DIST and (best_d is None or d < best_d):
                best, best_d = (x, y), d
        return best

    # --- effects ------------------------------------------------------------------
    def _burst(self, x, y, color, n):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(1.5, 5.0)
            self.particles.append([x, y, math.cos(a) * sp, math.sin(a) * sp, 0.0, random.uniform(0.3, 0.6), color])

    def _update_effects(self, dt):
        for pp in self.popups:
            pp[1] -= dt * 1.5
            pp[3] += dt
        self.popups = [pp for pp in self.popups if pp[3] < 0.9]
        for q in self.particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[4] += dt
        self.particles = [q for q in self.particles if q[4] < q[5]]

    def update_effects_only(self, dt):
        self.time += dt
        self._update_effects(dt)
