"""All tunable numbers for Cave Explorer. Change values here to adjust the feel."""

# --- Display -----------------------------------------------------------------
FULLSCREEN = True
WINDOWED_SIZE = (1280, 720)
FPS = 60
TILES_ACROSS = 48            # tile px = screen width // TILES_ACROSS (zoom level)
REF_SCREEN_TILES = (48, 27)   # what "one screen" means in gameplay rules
SPRITE_SCALE = 1.05          # characters are drawn this many tiles wide (readability)

# --- World / maze --------------------------------------------------------------
CHUNK_CELLS = 16             # maze cells per chunk side (chunk = 2*CHUNK_CELLS tiles)
EDGE_OPENINGS = (2, 4)       # openings per chunk edge (min, max)
BRAID_CHANCE = 0.70          # chance a dead end gets an extra opening (0.70 = 30% stay)
GEN_RING = 2                 # chunks around the camera chunk kept generated
MAX_GEN_PER_FRAME = 1
SURFACE_CACHE_RING = 2       # chunks around camera kept as pre-drawn surfaces

DENS_PER_CHUNK = (2, 3)
DEN_MIN_START_CELLS = 6

AMMO_MIN_BRANCH = 3          # dead-end branch must be at least this many cells long
AMMO_PER_CHUNK_WEIGHTS = (0, 30, 70)    # chance of 0 / 1 / 2 packs per chunk (limited by suitable dead ends)
AMMO_MIN_SPACING_CELLS = 8   # packs in the same chunk are at least this far apart
TREASURE_CHUNK_STEP = (2, 1)  # treasure only in chunks where cx%2==0 (keeps them a screen apart)
TREASURE_CHANCE = 0.9

# --- Explorer -----------------------------------------------------------------
PLAYER_SPEED = 7.0           # tiles per second
START_LIVES = 3
EXTRA_LIFE_EVERY = 10000
MAX_BULLETS = 5
AMMO_PACK_SIZE = 5
FIRE_COOLDOWN = 0.3
BULLET_SPEED = 21.0          # tiles per second
INVULNERABLE_TIME = 2.0
DEATH_ANIM_TIME = 1.2
HIT_DISTANCE = 0.7           # tiles, explorer <-> beast
BULLET_HIT_DISTANCE = 0.6

# --- Beasts -------------------------------------------------------------------
BEAST_TYPES = ("spider", "wolf", "bear", "bat")
BEAST_SPEED = {"spider": 7.0, "wolf": 8.75, "bear": 7.0, "bat": 5.25}  # wolf 1.25x, bat 0.75x explorer
HIT_STUN_TIME = 1.5          # a beast that survives a bullet (bear) freezes this long
BEAST_HP = {"spider": 1, "wolf": 1, "bear": 2, "bat": 1}              # bullets to kill
BEAST_SIZE = {"spider": 0.85, "wolf": 0.95, "bear": 1.0, "bat": 0.85}
BEAST_COLORS = {
    "spider": (200, 40, 60),
    "wolf": (170, 170, 180),
    "bear": (120, 70, 35),
    "bat": (150, 90, 200),
}
SIGHT_MAX_TILES = 60         # "unlimited" in practice (more than a screen)
BASE_BEASTS = 6              # beasts at the start of each life (types cycle: spider, wolf, bear, bat, spider, wolf)
EXTRA_BEAST_EVERY = 180.0    # seconds alive per extra beast
MAX_BEASTS = 16
RESPAWN_DELAY = (2.0, 3.0)
INITIAL_SPAWN_DELAYS = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5)
SPAWN_MIN_DIST = 10          # tiles from explorer
SPAWN_MAX_DIST = 32          # tiles from explorer
SPAWN_RETRY = 0.5
LEASH_DIST = 36              # tiles (just past the screen edge)
LEASH_TIME = 3.0
WANDER_TOWARD_PLAYER = 0.35  # chance a wandering beast picks the turn that heads toward the explorer
SEARCH_PATH_LIMIT = 400      # BFS node limit when walking to last-seen spot

# spider webs
WEB_INTERVAL = (6.0, 10.0)   # seconds between webs laid by each spider
WEB_STUCK_TIME = 5.0
WEB_LIFETIME = 60.0
MAX_WEBS = 12                # oldest web disappears when a new one would exceed this

# bat sonar
SONAR_RANGE = 16             # tiles (straight-line): inside this the bat knows where you are
SONAR_PATH_LIMIT = 900       # BFS node limit for sonar tracking

# --- Scoring ------------------------------------------------------------------
SCORE_COIN = 5
SCORE_BEAST = 200
SCORE_TREASURE = 1000

# --- Sound --------------------------------------------------------------------
SOUND_VOLUME = 0.8

# --- High scores --------------------------------------------------------------
HIGHSCORE_FILE = "highscores.json"
HIGHSCORE_COUNT = 10
NAME_MAX_LEN = 12

# --- Colors -------------------------------------------------------------------
COLOR_WALL = (62, 58, 56)
COLOR_WALL_TOP = (96, 90, 84)
COLOR_FLOOR = (112, 78, 46)
COLOR_DEN = (70, 46, 28)
COLOR_COIN = (240, 200, 60)
COLOR_BG = (20, 16, 14)
COLOR_TEXT = (240, 230, 210)
COLOR_HUD_BG = (0, 0, 0, 150)
