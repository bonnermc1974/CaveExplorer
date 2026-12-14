"""Characters drawn with pygame primitives on a 64x64 canvas facing UP, then
rotated for the other directions and smooth-scaled down to tile size (cached)."""
import pygame

BASE = 64
ROT = {"up": 0, "left": 90, "down": 180, "right": -90}


def _canvas():
    return pygame.Surface((BASE, BASE), pygame.SRCALPHA)


def draw_explorer(f):
    s = _canvas()
    stride = (0, 7, 0, -7)[f % 4]
    boot = (70, 45, 25)
    # feet / boots (under the body)
    pygame.draw.ellipse(s, boot, (16, 30 - stride, 12, 16))
    pygame.draw.ellipse(s, boot, (36, 30 + stride, 12, 16))
    # backpack
    pygame.draw.rect(s, (105, 70, 35), (20, 38, 24, 14), border_radius=4)
    pygame.draw.rect(s, (80, 50, 25), (20, 38, 24, 14), 2, border_radius=4)
    # torso / shoulders
    pygame.draw.ellipse(s, (60, 115, 175), (10, 22, 44, 22))
    pygame.draw.ellipse(s, (35, 75, 120), (10, 22, 44, 22), 2)
    # arms swing opposite to the feet
    skin = (235, 185, 145)
    pygame.draw.circle(s, (60, 115, 175), (11, 33 + stride), 6)
    pygame.draw.circle(s, (60, 115, 175), (53, 33 - stride), 6)
    pygame.draw.circle(s, skin, (11, 37 + stride), 4)
    pygame.draw.circle(s, skin, (53, 37 - stride), 4)
    # hat: brim, crown, headlamp at the front
    pygame.draw.circle(s, (165, 125, 70), (32, 30), 14)
    pygame.draw.circle(s, (125, 90, 45), (32, 30), 14, 2)
    pygame.draw.circle(s, (135, 95, 50), (32, 30), 9)
    pygame.draw.circle(s, (255, 240, 150), (32, 17), 4)
    pygame.draw.circle(s, (255, 255, 230), (32, 17), 2)
    return s


def draw_spider(f):
    s = _canvas()
    leg = (25, 20, 22)
    for side in (-1, 1):
        for k in range(4):
            tw = (((f + k) % 2) * 5 - 2) * side
            base = (32 + side * 8, 20 + k * 6)
            knee = (32 + side * 21, 10 + k * 11 + tw)
            foot = (32 + side * 29, 18 + k * 13 + tw)
            pygame.draw.line(s, leg, base, knee, 4)
            pygame.draw.line(s, leg, knee, foot, 3)
    pygame.draw.circle(s, (50, 38, 45), (32, 41), 14)
    pygame.draw.polygon(s, (200, 30, 40), ((28, 36), (36, 36), (32, 41), (36, 47), (28, 47), (32, 41)))
    pygame.draw.circle(s, (70, 52, 60), (32, 21), 10)
    for x in (27, 31, 33, 37):
        pygame.draw.circle(s, (255, 40, 40), (x, 15 if x in (27, 37) else 13), 2)
    return s


def draw_wolf(f):
    s = _canvas()
    grey, dark = (150, 150, 160), (95, 95, 105)
    off = (0, 5, 0, -5)[f % 4]
    # legs
    for (x, y, o) in ((16, 20, off), (40, 20, -off), (16, 40, -off), (40, 40, off)):
        pygame.draw.ellipse(s, dark, (x, y + o, 8, 12))
    # tail swishes a little
    pygame.draw.ellipse(s, dark, (27 + off // 2, 46, 10, 18))
    # body
    pygame.draw.ellipse(s, grey, (19, 16, 26, 38))
    pygame.draw.ellipse(s, (185, 185, 195), (25, 26, 14, 20))
    # head, snout, ears
    pygame.draw.circle(s, grey, (32, 16), 10)
    pygame.draw.polygon(s, grey, ((25, 12), (39, 12), (32, -1)))
    pygame.draw.circle(s, (20, 20, 20), (32, 1), 3)
    pygame.draw.polygon(s, dark, ((22, 14), (24, 2), (30, 9)))
    pygame.draw.polygon(s, dark, ((42, 14), (40, 2), (34, 9)))
    pygame.draw.circle(s, (255, 210, 60), (28, 12), 2)
    pygame.draw.circle(s, (255, 210, 60), (36, 12), 2)
    return s


def draw_bear(f):
    s = _canvas()
    body, dark, light = (58, 34, 20), (30, 18, 10), (150, 110, 75)
    w = (0, 2, 0, -2)[f % 4]
    for (x, y, o) in ((12, 28, w), (52, 28, -w), (14, 52, -w), (50, 52, w)):
        pygame.draw.circle(s, dark, (x, y + o), 7)
    pygame.draw.circle(s, body, (32 + w // 2, 38), 23)
    pygame.draw.circle(s, dark, (32 + w // 2, 38), 23, 2)
    pygame.draw.circle(s, body, (32, 17), 13)
    for x in (20, 44):
        pygame.draw.circle(s, body, (x, 7), 6)
        pygame.draw.circle(s, light, (x, 7), 3)
    pygame.draw.ellipse(s, light, (25, 2, 14, 12))
    pygame.draw.circle(s, (15, 10, 10), (32, 4), 3)
    pygame.draw.circle(s, (15, 10, 10), (27, 14), 2)
    pygame.draw.circle(s, (15, 10, 10), (37, 14), 2)
    return s


def draw_bat(f):
    s = _canvas()
    span = (30, 22, 12, 22)[f % 4]
    wing, body = (80, 55, 105), (50, 35, 65)
    for side in (-1, 1):
        pts = [
            (32 + side * 5, 22),
            (32 + side * span, 12 + (30 - span) // 2),
            (32 + side * int(span * 0.85), 34),
            (32 + side * int(span * 0.6), 28),
            (32 + side * int(span * 0.35), 38),
            (32 + side * 5, 36),
        ]
        pygame.draw.polygon(s, wing, pts)
        pygame.draw.polygon(s, body, pts, 2)
    pygame.draw.ellipse(s, body, (25, 18, 14, 26))
    pygame.draw.circle(s, body, (32, 17), 7)
    pygame.draw.polygon(s, body, ((26, 15), (27, 5), (31, 12)))
    pygame.draw.polygon(s, body, ((38, 15), (37, 5), (33, 12)))
    pygame.draw.circle(s, (255, 60, 60), (29, 16), 2)
    pygame.draw.circle(s, (255, 60, 60), (35, 16), 2)
    return s


DRAWERS = {
    "explorer": draw_explorer,
    "spider": draw_spider,
    "wolf": draw_wolf,
    "bear": draw_bear,
    "bat": draw_bat,
}


class SpriteCache:
    def __init__(self):
        self.cache = {}

    def get(self, kind, facing, frame, px):
        key = (kind, facing, frame % 4, px)
        img = self.cache.get(key)
        if img is None:
            base = DRAWERS[kind](frame % 4)
            base = pygame.transform.rotate(base, ROT[facing])
            img = pygame.transform.smoothscale(base, (px, px))
            # dark outline so characters stand out on the brown floor
            mask = pygame.mask.from_surface(img, 90)
            sil = mask.to_surface(setcolor=(12, 8, 6, 255), unsetcolor=(0, 0, 0, 0))
            out = pygame.Surface((px + 2, px + 2), pygame.SRCALPHA)
            for off in ((0, 1), (2, 1), (1, 0), (1, 2)):
                out.blit(sil, off)
            out.blit(img, (1, 1))
            img = out
            self.cache[key] = img
        return img
