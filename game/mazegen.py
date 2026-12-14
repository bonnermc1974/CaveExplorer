"""Deterministic generation of one maze chunk.

A chunk is CHUNK_CELLS x CHUNK_CELLS maze cells = T x T tiles (T = 2 * CHUNK_CELLS).
Maze cell (i, j) sits at local tile (2i+1, 2j+1). A chunk owns its west tile column
(x = 0) and north tile row (y = 0); those hold the openings to the neighbors. The
openings on a shared edge come only from (world seed, edge id), so both chunks that
share an edge agree on it without either needing the other to exist.
"""
import random
from collections import deque

import config

C = config.CHUNK_CELLS
T = 2 * C          # tiles per chunk side
G = T + 1          # working grid includes the east column / south row of neighbors

MASK64 = (1 << 64) - 1

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _splitmix(x):
    x = (x + 0x9E3779B97F4A7C15) & MASK64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
    return x ^ (x >> 31)


def mix(*values):
    h = 0x1234567
    for v in values:
        h = _splitmix(h ^ (v & MASK64))
    return h


def edge_openings(seed, kind, cx, cy):
    """Cell indices (0..C-1) that open across an edge.
    kind 1 = west edge of chunk (cx, cy); kind 2 = north edge of chunk (cx, cy)."""
    rng = random.Random(mix(seed, kind, cx, cy))
    k = rng.randint(*config.EDGE_OPENINGS)
    seg = C / k
    out = []
    for s in range(k):
        lo = int(s * seg)
        hi = int((s + 1) * seg) - 2          # keep a gap so no two are adjacent
        out.append(rng.randint(lo, max(lo, hi)))
    return out


class ChunkData:
    __slots__ = ("cx", "cy", "tiles", "coins", "items", "dens", "den_tiles")

    def __init__(self, cx, cy):
        self.cx = cx
        self.cy = cy
        self.tiles = bytearray(T * T)      # 1 = wall, 0 = floor
        self.coins = bytearray(T * T)      # 1 = coin present
        self.items = {}                    # (lx, ly) -> "ammo" | "treasure"
        self.dens = []                     # (lx, ly, beast_type)
        self.den_tiles = {}                # (lx, ly) -> beast_type


def generate_chunk(seed, cx, cy, start_cell=None):
    """Build one chunk. start_cell is the (i, j) maze cell of the start, if it lies here."""
    rng = random.Random(mix(seed, 7, cx, cy))
    g = bytearray([1]) * (G * G)

    def idx(x, y):
        return y * G + x

    def cell_tile(i, j):
        return 2 * i + 1, 2 * j + 1

    # --- 1. border openings -------------------------------------------------
    west = edge_openings(seed, 1, cx, cy)
    east = edge_openings(seed, 1, cx + 1, cy)
    north = edge_openings(seed, 2, cx, cy)
    south = edge_openings(seed, 2, cx, cy + 1)
    for j in west:
        g[idx(0, 2 * j + 1)] = 0
    for j in east:
        g[idx(T, 2 * j + 1)] = 0
    for i in north:
        g[idx(2 * i + 1, 0)] = 0
    for i in south:
        g[idx(2 * i + 1, T)] = 0

    # --- 2. pick den cells (kept out of the main maze, attached afterwards) --
    is_den = bytearray(C * C)
    dens = []
    n_dens = rng.randint(*config.DENS_PER_CHUNK)
    tries = 0
    while len(dens) < n_dens and tries < 200:
        tries += 1
        i, j = rng.randint(2, C - 3), rng.randint(2, C - 3)
        if start_cell and max(abs(i - start_cell[0]), abs(j - start_cell[1])) < config.DEN_MIN_START_CELLS:
            continue
        if any(max(abs(i - a), abs(j - b)) < 2 for a, b in dens):
            continue
        dens.append((i, j))
        is_den[j * C + i] = 1

    # --- 3. perfect maze over the non-den cells (iterative backtracker) -----
    visited = bytearray(is_den)
    si, sj = start_cell if start_cell else (rng.randrange(C), rng.randrange(C))
    while is_den[sj * C + si]:
        si, sj = rng.randrange(C), rng.randrange(C)
    g[idx(2 * si + 1, 2 * sj + 1)] = 0
    visited[sj * C + si] = 1
    stack = [(si, sj)]
    while stack:
        i, j = stack[-1]
        nbrs = []
        for dx, dy in DIRS:
            ni, nj = i + dx, j + dy
            if 0 <= ni < C and 0 <= nj < C and not visited[nj * C + ni]:
                nbrs.append((ni, nj, dx, dy))
        if not nbrs:
            stack.pop()
            continue
        ni, nj, dx, dy = rng.choice(nbrs)
        tx, ty = cell_tile(i, j)
        g[idx(tx + dx, ty + dy)] = 0
        g[idx(tx + 2 * dx, ty + 2 * dy)] = 0
        visited[nj * C + ni] = 1
        stack.append((ni, nj))

    # attach each den to one neighbouring maze cell: a 1-tile room off a path
    den_list = []
    types = rng.sample(list(config.BEAST_TYPES), len(dens))
    for (i, j), btype in zip(dens, types):
        tx, ty = cell_tile(i, j)
        g[idx(tx, ty)] = 0
        dx, dy = rng.choice(DIRS)
        g[idx(tx + dx, ty + dy)] = 0
        den_list.append((tx, ty, btype))

    def open_dirs(i, j):
        tx, ty = cell_tile(i, j)
        return [(dx, dy) for dx, dy in DIRS if g[idx(tx + dx, ty + dy)] == 0]

    def makes_room(wx, wy):
        """Would opening wall tile (wx, wy) create a 2x2 open area?"""
        if wx % 2 == 0:      # vertical wall between horizontal neighbours
            pillars = ((wx, wy - 1), (wx, wy + 1))
        else:
            pillars = ((wx - 1, wy), (wx + 1, wy))
        for px, py in pillars:
            open_count = 0
            for dx, dy in DIRS:
                x, y = px + dx, py + dy
                if (x, y) == (wx, wy):
                    continue
                if 0 <= x < G and 0 <= y < G and g[idx(x, y)] == 0:
                    open_count += 1
            if open_count == 3:
                return True
        return False

    def carve_extra(i, j, prefer_dead=True):
        tx, ty = cell_tile(i, j)
        cands = []
        for dx, dy in DIRS:
            ni, nj = i + dx, j + dy
            if not (0 <= ni < C and 0 <= nj < C) or is_den[nj * C + ni]:
                continue
            wx, wy = tx + dx, ty + dy
            if g[idx(wx, wy)] == 0 or makes_room(wx, wy):
                continue
            cands.append((ni, nj, wx, wy))
        if not cands:
            return False
        if prefer_dead:
            dead = [c for c in cands if len(open_dirs(c[0], c[1])) == 1]
            if dead:
                cands = dead
        _ni, _nj, wx, wy = rng.choice(cands)
        g[idx(wx, wy)] = 0
        return True

    # --- 4. start area: at least 3 exits ------------------------------------
    if start_cell:
        for _ in range(4):
            if len(open_dirs(*start_cell)) >= 3:
                break
            carve_extra(*start_cell, prefer_dead=False)

    # --- 5. braiding: remove most dead ends ---------------------------------
    order = [(i, j) for j in range(C) for i in range(C) if not is_den[j * C + i]]
    rng.shuffle(order)
    for i, j in order:
        if len(open_dirs(i, j)) == 1 and rng.random() < config.BRAID_CHANCE:
            carve_extra(i, j)

    # --- 6. ammo at the end of deep dead ends --------------------------------
    def branch_length(i, j):
        """Cells from a dead end back to its first junction, or 0 if it leaves the chunk."""
        prev = None
        length = 1
        ci, cj = i, j
        while length < 200:
            dirs = open_dirs(ci, cj)
            nxt = None
            for dx, dy in dirs:
                ni, nj = ci + dx, cj + dy
                if (ni, nj) == prev:
                    continue
                nxt = (ni, nj)
                break
            if nxt is None:
                return length
            ni, nj = nxt
            if not (0 <= ni < C and 0 <= nj < C):
                return 0                       # runs out through a border opening
            if is_den[nj * C + ni]:
                return length
            n = len(open_dirs(ni, nj))
            if n >= 3:
                return length
            prev = (ci, cj)
            ci, cj = ni, nj
            length += 1
        return length

    items = {}
    deep = []
    for i, j in order:
        if start_cell and (i, j) == tuple(start_cell):
            continue
        if not (2 <= i < C - 2 and 1 <= j < C - 1):
            continue                           # away from chunk edges: avoids clusters across chunks
        if len(open_dirs(i, j)) == 1 and branch_length(i, j) >= config.AMMO_MIN_BRANCH:
            deep.append((i, j))
    n_ammo = rng.choices(range(len(config.AMMO_PER_CHUNK_WEIGHTS)), weights=config.AMMO_PER_CHUNK_WEIGHTS)[0]
    rng.shuffle(deep)
    placed = []
    for i, j in deep:
        if len(placed) >= n_ammo:
            break
        if any(abs(i - a) + abs(j - b) < config.AMMO_MIN_SPACING_CELLS for a, b in placed):
            continue
        placed.append((i, j))
        items[cell_tile(i, j)] = "ammo"

    # --- 7. treasure, deep inside the maze ------------------------------------
    sx, sy = config.TREASURE_CHUNK_STEP
    if cx % sx == 0 and cy % sy == 0 and rng.random() < config.TREASURE_CHANCE:
        dist = [-1] * (C * C)
        q = deque()
        for j in west:
            q.append((0, j))
        for j in east:
            q.append((C - 1, j))
        for i in north:
            q.append((i, 0))
        for i in south:
            q.append((i, C - 1))
        for i, j in q:
            dist[j * C + i] = 0
        while q:
            i, j = q.popleft()
            d = dist[j * C + i]
            for dx, dy in open_dirs(i, j):
                ni, nj = i + dx, j + dy
                if 0 <= ni < C and 0 <= nj < C and dist[nj * C + ni] < 0:
                    dist[nj * C + ni] = d + 1
                    q.append((ni, nj))
        # A small window in the middle of the chunk keeps any two treasures more than a
        # screen apart: chunks with treasure are 2 chunks apart across, and the window is
        # only 2 tiles tall, so treasures in chunks above/below are ~a screen apart too.
        ilo, ihi = C // 2 - 4, C // 2 + 3
        jlo, jhi = C // 2 - 1, C // 2 + 1
        cands = []
        for j in range(jlo, jhi):
            for i in range(ilo, ihi):
                if is_den[j * C + i] or cell_tile(i, j) in items:
                    continue
                if start_cell and (i, j) == tuple(start_cell):
                    continue
                cands.append((dist[j * C + i], i, j))
        if cands:
            cands.sort(reverse=True)
            top = cands[:max(1, len(cands) // 4)]
            _d, i, j = rng.choice(top)
            items[cell_tile(i, j)] = "treasure"

    # --- 8. build the chunk --------------------------------------------------
    ch = ChunkData(cx, cy)
    for y in range(T):
        row = y * G
        ch.tiles[y * T:(y + 1) * T] = g[row:row + T]
    ch.dens = den_list
    ch.den_tiles = {(x, y): t for x, y, t in den_list}
    ch.items = items
    start_tile = cell_tile(*start_cell) if start_cell else None
    for k in range(T * T):
        if ch.tiles[k] == 0:
            pos = (k % T, k // T)
            if pos in ch.den_tiles or pos in items or pos == start_tile:
                continue
            ch.coins[k] = 1
    return ch
