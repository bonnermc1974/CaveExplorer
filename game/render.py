"""Drawing of the cave, items, characters and effects.

The cave is drawn into cached BLOCK x BLOCK tile surfaces so a full screen of small
tiles costs only a handful of blits per frame. A collected coin repaints one tile.
"""
import math

import pygame

import config
from game.sprites import SpriteCache

BLOCK = 16


def _shade(x, y):
    h = ((x * 73856093) ^ (y * 19349663) ^ (x * y * 83492791)) & 0xFFFF
    return (h % 13) - 6


class Renderer:
    def __init__(self, size):
        self.sw, self.sh = size
        self.ts = max(6, self.sw // config.TILES_ACROSS)
        self.blocks = {}
        self.world_id = None
        self.sprites = SpriteCache()
        self.coin_r = max(2, int(self.ts * 0.16))

    # --- coordinates ----------------------------------------------------------
    def offset(self, cam):
        """Screen position of world pixel (0, 0). cam = world pixel at screen centre."""
        return int(self.sw / 2 - cam[0]), int(self.sh / 2 - cam[1])

    def tile_center_px(self, x, y):
        return x * self.ts + self.ts / 2, y * self.ts + self.ts / 2

    def visible_tiles(self, cam):
        ts = self.ts
        x0 = int((cam[0] - self.sw / 2) // ts) - 1
        y0 = int((cam[1] - self.sh / 2) // ts) - 1
        return x0, y0, x0 + self.sw // ts + 3, y0 + self.sh // ts + 3

    # --- cave blocks ------------------------------------------------------------
    def _paint_tile(self, surf, world, wx, wy, px, py):
        ts = self.ts
        wall, coin, den = world.tile_info(wx, wy)
        r = (px, py, ts, ts)
        edge = max(1, ts // 6)
        if wall:
            surf.fill(config.COLOR_WALL, r)
            if not world.is_wall(wx, wy - 1):
                surf.fill(config.COLOR_WALL_TOP, (px, py, ts, edge))
            return
        s = _shade(wx, wy)
        base = config.COLOR_DEN if den else config.COLOR_FLOOR
        surf.fill((base[0] + s, base[1] + s, base[2] + s // 2), r)
        if world.is_wall(wx, wy - 1):
            surf.fill((base[0] - 30, base[1] - 22, base[2] - 14), (px, py, ts, edge))
        if den:
            col = config.BEAST_COLORS[den]
            c = (px + ts // 2, py + ts // 2)
            pygame.draw.circle(surf, col, c, max(2, int(ts * 0.32)), max(1, ts // 8))
            pygame.draw.circle(surf, col, c, max(1, ts // 8))
        if coin:
            c = (px + ts // 2, py + ts // 2)
            pygame.draw.circle(surf, config.COLOR_COIN, c, self.coin_r)
            if self.coin_r >= 3:
                pygame.draw.circle(surf, (255, 240, 160), (c[0] - 1, c[1] - 1), max(1, self.coin_r // 3))

    def _bake(self, world, bx, by):
        ts = self.ts
        surf = pygame.Surface((BLOCK * ts, BLOCK * ts)).convert()
        x0, y0 = bx * BLOCK, by * BLOCK
        for ly in range(BLOCK):
            for lx in range(BLOCK):
                self._paint_tile(surf, world, x0 + lx, y0 + ly, lx * ts, ly * ts)
        self.blocks[(bx, by)] = surf
        return surf

    def repaint_tile(self, world, wx, wy):
        surf = self.blocks.get((wx // BLOCK, wy // BLOCK))
        if surf is not None:
            ts = self.ts
            self._paint_tile(surf, world, wx, wy, (wx % BLOCK) * ts, (wy % BLOCK) * ts)

    def draw_cave(self, screen, world, cam, prebake=True):
        if self.world_id is not world:
            self.blocks.clear()
            self.world_id = world
        ox, oy = self.offset(cam)
        x0, y0, x1, y1 = self.visible_tiles(cam)
        bx0, by0, bx1, by1 = x0 // BLOCK, y0 // BLOCK, x1 // BLOCK, y1 // BLOCK
        span = BLOCK * self.ts
        for by in range(by0, by1 + 1):
            for bx in range(bx0, bx1 + 1):
                surf = self.blocks.get((bx, by)) or self._bake(world, bx, by)
                screen.blit(surf, (ox + bx * span, oy + by * span))
        # pre-bake one block just outside the view; drop far ones
        if prebake:
            for by in range(by0 - 1, by1 + 2):
                for bx in range(bx0 - 1, bx1 + 2):
                    if (bx, by) not in self.blocks:
                        self._bake(world, bx, by)
                        break
                else:
                    continue
                break
        for key in [k for k in self.blocks if not (bx0 - 2 <= k[0] <= bx1 + 2 and by0 - 2 <= k[1] <= by1 + 2)]:
            del self.blocks[key]

    # --- items ------------------------------------------------------------------
    def draw_items(self, screen, world, cam, time):
        ts = self.ts
        ox, oy = self.offset(cam)
        x0, y0, x1, y1 = self.visible_tiles(cam)
        for x, y, kind in world.items_in(x0, y0, x1, y1):
            px, py = ox + x * ts, oy + y * ts
            if kind == "ammo":
                m = max(1, ts // 8)
                pygame.draw.rect(screen, (95, 110, 45), (px + m, py + m * 2, ts - 2 * m, ts - 3 * m), border_radius=max(1, m))
                pygame.draw.rect(screen, (40, 50, 20), (px + m, py + m * 2, ts - 2 * m, ts - 3 * m), 1, border_radius=max(1, m))
                bw = max(1, ts // 8)
                for k in range(3):
                    bx = px + ts // 4 + k * (ts // 4) - bw // 2
                    pygame.draw.rect(screen, (240, 200, 80), (bx, py + ts // 3, bw, ts // 3))
            else:
                pulse = 0.5 + 0.5 * math.sin(time * 4)
                glow = int(ts * (0.9 + 0.35 * pulse))
                g = pygame.Surface((glow * 2, glow * 2), pygame.SRCALPHA)
                pygame.draw.circle(g, (255, 220, 90, int(50 + 60 * pulse)), (glow, glow), glow)
                screen.blit(g, (px + ts // 2 - glow, py + ts // 2 - glow))
                m = max(1, ts // 10)
                body = (px + m, py + ts // 3, ts - 2 * m, ts - ts // 3 - m)
                pygame.draw.rect(screen, (140, 90, 40), body)
                pygame.draw.rect(screen, (230, 180, 50), (px + m, py + ts // 5, ts - 2 * m, ts // 4))
                pygame.draw.rect(screen, (90, 55, 20), body, 1)
                pygame.draw.rect(screen, (255, 230, 120), (px + ts // 2 - m, py + ts // 3, 2 * m, ts // 4))
                sx = px + int(ts * (0.2 + 0.6 * pulse))
                pygame.draw.circle(screen, (255, 255, 230), (sx, py + ts // 4), max(1, ts // 10))

    # --- characters ---------------------------------------------------------------
    def draw_sprite(self, screen, cam, kind, facing, frame, x, y, scale=1.0, alpha=255):
        ts = self.ts
        px = max(4, int(ts * scale * config.SPRITE_SCALE))
        img = self.sprites.get(kind, facing, frame, px)
        px = img.get_width()
        if alpha < 255:
            img = img.copy()
            img.set_alpha(alpha)
        ox, oy = self.offset(cam)
        cx, cy = ox + x * ts + ts / 2, oy + y * ts + ts / 2
        screen.blit(img, (int(cx - px / 2), int(cy - px / 2)))

    def _web_image(self, px):
        key = ("web", px)
        img = self.sprites.cache.get(key)
        if img is None:
            img = pygame.Surface((px, px), pygame.SRCALPHA)
            c = px / 2
            col = (235, 235, 245, 170)
            w = max(1, px // 28)
            for k in range(8):
                a = k * math.pi / 4 + 0.2
                pygame.draw.line(img, col, (c, c), (c + math.cos(a) * c * 0.98, c + math.sin(a) * c * 0.98), w)
            for rr in (0.3, 0.55, 0.8):
                pts = [(c + math.cos(k * math.pi / 4 + 0.2) * c * rr, c + math.sin(k * math.pi / 4 + 0.2) * c * rr)
                       for k in range(8)]
                pygame.draw.polygon(img, col, pts, w)
            self.sprites.cache[key] = img
        return img

    def draw_web(self, screen, cam, x, y, scale=1.0):
        ts = self.ts
        px = max(6, int(ts * scale))
        img = self._web_image(px)
        ox, oy = self.offset(cam)
        screen.blit(img, (int(ox + x * ts + ts / 2 - px / 2), int(oy + y * ts + ts / 2 - px / 2)))

    def draw_sonar(self, screen, cam, x, y, time):
        ts = self.ts
        ox, oy = self.offset(cam)
        cx, cy = ox + x * ts + ts / 2, oy + y * ts + ts / 2
        for k in range(2):
            ph = (time * 1.2 + k * 0.5) % 1.0
            rad = int(ts * (0.6 + 3.0 * ph))
            a = int(140 * (1 - ph))
            surf = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(surf, (190, 140, 255, a), (rad + 2, rad + 2), rad, max(1, ts // 14))
            screen.blit(surf, (int(cx - rad - 2), int(cy - rad - 2)))

    def draw_bullet(self, screen, cam, b):
        ts = self.ts
        ox, oy = self.offset(cam)
        cx, cy = ox + b.x * ts + ts / 2, oy + b.y * ts + ts / 2
        L = ts * 0.6
        pygame.draw.line(screen, (255, 240, 120), (cx - b.dx * L, cy - b.dy * L), (cx, cy), max(2, ts // 6))
        pygame.draw.circle(screen, (255, 255, 220), (int(cx), int(cy)), max(2, ts // 6))
