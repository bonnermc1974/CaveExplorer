"""The endless cave: chunk manager and tile queries in world tile coordinates."""
import config
from game.mazegen import T, generate_chunk

START_CELL = (config.CHUNK_CELLS // 2, config.CHUNK_CELLS // 2)
START_TILE = (2 * START_CELL[0] + 1, 2 * START_CELL[1] + 1)   # in chunk (0, 0)


class World:
    def __init__(self, seed):
        self.seed = seed
        self.chunks = {}
        self.version = 0          # bumps when a chunk's drawn content changes

    # --- chunks -------------------------------------------------------------
    def chunk(self, cx, cy):
        ch = self.chunks.get((cx, cy))
        if ch is None:
            start = START_CELL if (cx, cy) == (0, 0) else None
            ch = generate_chunk(self.seed, cx, cy, start)
            self.chunks[(cx, cy)] = ch
        return ch

    def ensure_around(self, tx, ty, budget=config.MAX_GEN_PER_FRAME, ring=config.GEN_RING):
        """Generate missing chunks near a tile, nearest first, at most `budget` per call."""
        ccx, ccy = tx // T, ty // T
        missing = []
        for cy in range(ccy - ring, ccy + ring + 1):
            for cx in range(ccx - ring, ccx + ring + 1):
                if (cx, cy) not in self.chunks:
                    missing.append(((cx - ccx) ** 2 + (cy - ccy) ** 2, cx, cy))
        missing.sort()
        for _d, cx, cy in missing[:budget]:
            self.chunk(cx, cy)

    # --- tiles ----------------------------------------------------------------
    def is_wall(self, tx, ty):
        ch = self.chunks.get((tx // T, ty // T))
        if ch is None:
            ch = self.chunk(tx // T, ty // T)
        return ch.tiles[(ty % T) * T + (tx % T)] == 1

    def tile_info(self, tx, ty):
        """(is_wall, has_coin, den_type or None) for drawing."""
        ch = self.chunk(tx // T, ty // T)
        lx, ly = tx % T, ty % T
        k = ly * T + lx
        return ch.tiles[k] == 1, ch.coins[k] == 1, ch.den_tiles.get((lx, ly))

    def take_coin(self, tx, ty):
        ch = self.chunk(tx // T, ty // T)
        k = (ty % T) * T + (tx % T)
        if ch.coins[k]:
            ch.coins[k] = 0
            return True
        return False

    def item_at(self, tx, ty):
        ch = self.chunk(tx // T, ty // T)
        return ch.items.get((tx % T, ty % T))

    def remove_item(self, tx, ty):
        ch = self.chunk(tx // T, ty // T)
        ch.items.pop((tx % T, ty % T), None)

    def items_in(self, tx0, ty0, tx1, ty1):
        """Yield (tx, ty, kind) for items inside a tile rectangle (inclusive)."""
        for cy in range(ty0 // T, ty1 // T + 1):
            for cx in range(tx0 // T, tx1 // T + 1):
                ch = self.chunks.get((cx, cy))
                if not ch:
                    continue
                for (lx, ly), kind in ch.items.items():
                    x, y = cx * T + lx, cy * T + ly
                    if tx0 <= x <= tx1 and ty0 <= y <= ty1:
                        yield x, y, kind

    def dens_near(self, tx, ty, radius_tiles):
        """All dens in generated chunks within a square radius: (tx, ty, type)."""
        r = radius_tiles // T + 1
        ccx, ccy = tx // T, ty // T
        for cy in range(ccy - r, ccy + r + 1):
            for cx in range(ccx - r, ccx + r + 1):
                ch = self.chunks.get((cx, cy))
                if not ch:
                    continue
                for lx, ly, btype in ch.dens:
                    yield cx * T + lx, cy * T + ly, btype

    def passable(self, tx, ty):
        return not self.is_wall(tx, ty)
