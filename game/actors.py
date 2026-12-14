"""Explorer, beasts and bullets. Everything moves on the tile grid in tile units."""
import random
from collections import deque

import config

VEC = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPP = {"up": "down", "down": "up", "left": "right", "right": "left"}
ALL_DIRS = ("up", "down", "left", "right")


def step(tile, d):
    dx, dy = VEC[d]
    return tile[0] + dx, tile[1] + dy


class Mover:
    """Grid mover: sits on `tile`, or travels from `tile` to `target` with progress t."""

    def __init__(self, tile, speed):
        self.tile = tile
        self.target = None
        self.t = 0.0
        self.dir = None
        self.facing = "down"
        self.speed = speed
        self.anim = 0.0

    @property
    def pos(self):
        if self.target is None:
            return float(self.tile[0]), float(self.tile[1])
        (x0, y0), (x1, y1) = self.tile, self.target
        return x0 + (x1 - x0) * self.t, y0 + (y1 - y0) * self.t

    @property
    def near_tile(self):
        if self.target is not None and self.t >= 0.5:
            return self.target
        return self.tile

    @property
    def moving(self):
        return self.target is not None

    def can_go(self, world, d):
        return not world.is_wall(*step(self.tile, d))

    def start(self, d):
        self.dir = d
        self.facing = d
        self.target = step(self.tile, d)

    def reverse(self):
        if self.target is None:
            return
        self.tile, self.target = self.target, self.tile
        self.t = 1.0 - self.t
        self.dir = OPP[self.dir]
        self.facing = self.dir

    def choose(self, world):
        return None

    def on_arrive(self, world):
        pass

    def advance(self, dt, world):
        if self.target is None:
            d = self.choose(world)
            if d:
                self.start(d)
            else:
                self.dir = None
                return
        self.anim += dt
        self.t += self.speed * dt
        while self.t >= 1.0:
            self.t -= 1.0
            self.tile = self.target
            self.target = None
            self.on_arrive(world)
            d = self.choose(world)
            if d:
                self.start(d)
            else:
                self.t = 0.0
                self.dir = None
                break


class Player(Mover):
    def __init__(self, tile):
        super().__init__(tile, config.PLAYER_SPEED)
        self.want = None          # direction held this frame
        self.facing = "up"

    def update(self, dt, world, want):
        self.want = want
        if self.target is not None and want and self.dir and want == OPP[self.dir]:
            self.reverse()
        self.advance(dt, world)
        if self.target is None and want:
            self.facing = want

    def choose(self, world):
        want = self.want
        if not want:
            return None
        if self.can_go(world, want):
            return want
        # turn assist: keep going until the held turn opens up
        if self.dir and self.dir != want and self.can_go(world, self.dir):
            return self.dir
        self.facing = want
        return None


def line_of_sight(world, a, b):
    """Same row or column, nothing but floor between, within SIGHT_MAX_TILES."""
    ax, ay = a
    bx, by = b
    if ax == bx:
        if abs(ay - by) > config.SIGHT_MAX_TILES:
            return False
        s = 1 if by > ay else -1
        for y in range(ay + s, by, s):
            if world.is_wall(ax, y):
                return False
        return True
    if ay == by:
        if abs(ax - bx) > config.SIGHT_MAX_TILES:
            return False
        s = 1 if bx > ax else -1
        for x in range(ax + s, bx, s):
            if world.is_wall(x, ay):
                return False
        return True
    return False


def dir_toward(a, b):
    ax, ay = a
    bx, by = b
    if ax == bx:
        if by < ay:
            return "up"
        if by > ay:
            return "down"
        return None
    if ay == by:
        return "left" if bx < ax else "right"
    return None


def bfs_first_step(world, start, goal, limit):
    if start == goal:
        return None
    q = deque([start])
    came = {start: None}
    while q and len(came) < limit:
        cur = q.popleft()
        if cur == goal:
            break
        for d in ALL_DIRS:
            n = step(cur, d)
            if n not in came and not world.is_wall(*n):
                came[n] = (cur, d)
                q.append(n)
    if goal not in came:
        return None
    node = goal
    first = None
    while came[node] is not None:
        prev, d = came[node]
        first = d
        node = prev
    return first


class Beast(Mover):
    """Wander -> Chase (sees explorer) -> Search (goes to last seen spot) -> Wander.
    Bats also Track: inside sonar range they path-find to the explorer without sight."""

    def __init__(self, kind, tile, slot):
        super().__init__(tile, config.BEAST_SPEED[kind])
        self.kind = kind
        self.slot = slot
        self.hp = config.BEAST_HP[kind]
        self.hit_flash = 0.0
        self.stun = 0.0
        self.state = "wander"
        self.last_seen = None
        self.lost_dir = None
        self.far_time = 0.0
        self.player = None
        self.web_timer = random.uniform(*config.WEB_INTERVAL)

    def update(self, dt, world, player):
        self.player = player
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.stun > 0:
            self.stun = max(0.0, self.stun - dt)
            return
        ptile = player.near_tile
        sees = line_of_sight(world, self.near_tile, ptile)
        sonar = False
        if self.kind == "bat" and not sees:
            bx, by = self.pos
            px, py = player.pos
            sonar = (bx - px) ** 2 + (by - py) ** 2 <= config.SONAR_RANGE ** 2
        if sonar:
            self.state = "track"
            self.last_seen = ptile
            self.lost_dir = player.dir or player.facing
        elif sees:
            if self.state != "chase":
                d = dir_toward(self.near_tile, ptile)
                if self.target is not None and d and self.dir and d == OPP[self.dir]:
                    self.reverse()
            self.state = "chase"
            self.last_seen = ptile
            self.lost_dir = player.dir or player.facing
        elif self.state in ("chase", "track"):
            self.state = "search"
            self.lost_dir = player.dir or player.facing
        self.advance(dt, world)

    def choose(self, world):
        if self.state == "track":
            d = bfs_first_step(world, self.tile, self.player.near_tile, config.SONAR_PATH_LIMIT)
            if d:
                return d
            if self.tile == self.player.near_tile and self.player.dir and self.can_go(world, self.player.dir):
                return self.player.dir
            self.state = "chase"
        if self.state == "chase":
            ptile = self.player.near_tile
            d = dir_toward(self.tile, ptile)
            if d and self.can_go(world, d):
                return d
            if self.last_seen and self.last_seen != self.tile:
                d = bfs_first_step(world, self.tile, self.last_seen, config.SEARCH_PATH_LIMIT)
                if d:
                    return d
            self.state = "wander"
        if self.state == "search":
            if self.last_seen and self.tile != self.last_seen:
                d = bfs_first_step(world, self.tile, self.last_seen, config.SEARCH_PATH_LIMIT)
                if d:
                    return d
            # arrived where the explorer was last seen: look the way they went
            if self.lost_dir and self.can_go(world, self.lost_dir):
                self.state = "peek"
                return self.lost_dir
            self.state = "wander"
        elif self.state == "peek":
            self.state = "wander"      # took one step the way they went and saw nothing
        return self._wander(world)

    def _wander(self, world):
        opts = [d for d in ALL_DIRS if self.can_go(world, d) and (self.dir is None or d != OPP[self.dir])]
        if not opts:
            if self.dir and self.can_go(world, OPP[self.dir]):
                return OPP[self.dir]
            opts = [d for d in ALL_DIRS if self.can_go(world, d)]
            if not opts:
                return None
        if self.player and len(opts) > 1 and random.random() < config.WANDER_TOWARD_PLAYER:
            px, py = self.player.near_tile
            tx, ty = self.tile
            return min(opts, key=lambda d: (tx + VEC[d][0] - px) ** 2 + (ty + VEC[d][1] - py) ** 2)
        return random.choice(opts)


class Bullet:
    def __init__(self, x, y, d):
        self.x = x
        self.y = y
        self.dx, self.dy = VEC[d]
        self.dir = d
        self.alive = True

    def update(self, dt, world, beasts):
        """Move in small steps; return the beast hit, if any."""
        dist = config.BULLET_SPEED * dt
        while dist > 0 and self.alive:
            s = min(0.25, dist)
            dist -= s
            self.x += self.dx * s
            self.y += self.dy * s
            if world.is_wall(int(round(self.x)), int(round(self.y))):
                self.alive = False
                return None
            for b in beasts:
                bx, by = b.pos
                if abs(bx - self.x) < config.BULLET_HIT_DISTANCE and abs(by - self.y) < config.BULLET_HIT_DISTANCE:
                    self.alive = False
                    return b
        return None
