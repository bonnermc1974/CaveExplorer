"""Main loop and game states: splash, seed entry, countdown, play, paused, dying,
game over, name entry."""
import math
import random
import sys

import pygame

import config
from game.highscores import HighScores
from game.input import Input
from game.render import Renderer
from game.session import Session
from game.sound import Sounds
from game.world import World

LETTERS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
DIGITS = "0123456789"


class TextEntry:
    """Keyboard typing, or gamepad: up/down change the last character, right adds one,
    left deletes one."""

    def __init__(self, charset, maxlen, text=""):
        self.charset = charset
        self.maxlen = maxlen
        self.text = text

    def handle(self, act):
        if isinstance(act, tuple) and act[0] == "text":
            ch = act[1].upper()
            if ch in self.charset and len(self.text) < self.maxlen:
                self.text += ch
        elif act in ("backspace", "left"):
            self.text = self.text[:-1]
        elif act == "right":
            if len(self.text) < self.maxlen:
                self.text += self.charset[1] if self.charset[0] == " " else self.charset[0]
        elif act in ("up", "down"):
            if not self.text:
                self.text = self.charset[1] if self.charset[0] == " " else self.charset[0]
                return
            c = self.text[-1]
            i = self.charset.find(c)
            i = (i + (1 if act == "up" else -1)) % len(self.charset)
            self.text = self.text[:-1] + self.charset[i]


class App:
    def __init__(self):
        self.fullscreen = config.FULLSCREEN
        self._make_screen()
        pygame.display.set_caption("Cave Explorer")
        pygame.joystick.init()
        self.clock = pygame.time.Clock()
        self.sounds = Sounds()
        self.input = Input()
        self.aimed = False
        self.scores = HighScores(config.HIGHSCORE_FILE)
        self.state = "splash"
        self.seed_text = ""
        self.entry = None
        self.session = None
        self.timer = 0.0
        self.cam = [0.0, 0.0]
        self.splash_world = World(20261213)
        self.splash_t = 0.0
        self.running = True

    # --- display ------------------------------------------------------------------
    def _make_screen(self):
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(config.WINDOWED_SIZE)
        self.sw, self.sh = self.screen.get_size()
        self.renderer = Renderer((self.sw, self.sh))
        h = self.sh
        name = "consolas"
        self.f_title = pygame.font.SysFont(name, h // 9, bold=True)
        self.f_big = pygame.font.SysFont(name, h // 6, bold=True)
        self.f_mid = pygame.font.SysFont(name, h // 22, bold=True)
        self.f_small = pygame.font.SysFont(name, h // 36)
        self.f_hud = pygame.font.SysFont(name, max(14, h // 40), bold=True)
        self.f_pop = pygame.font.SysFont(name, max(12, int(self.renderer.ts * 0.7)), bold=True)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._make_screen()
        if self.session:
            self._snap_camera()

    # --- main loop ----------------------------------------------------------------
    def run(self):
        while self.running:
            dt = min(0.05, self.clock.tick(config.FPS) / 1000.0)
            self.input.text_mode = self.state in ("seed", "name")
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.running = False
                    continue
                for act in self.input.process(ev):
                    self.handle(act)
            self.update(dt)
            self.draw()
            pygame.display.flip()

    # --- actions ------------------------------------------------------------------
    def handle(self, act):
        st = self.state
        if act == "fullscreen":
            self.toggle_fullscreen()
            return
        if act == "mute" and st not in ("seed", "name"):
            self.sounds.toggle_mute()
            return
        if st == "splash":
            if act in ("confirm", "start"):
                self.new_game()
            elif act == "seed":
                self.entry = TextEntry(DIGITS, 9, self.seed_text)
                self.state = "seed"
            elif act == "clear":
                self.seed_text = ""
            elif act == "esc":
                self.running = False
        elif st == "seed":
            if act in ("confirm", "start"):
                self.seed_text = self.entry.text.lstrip("0") or ("0" if self.entry.text else "")
                self.state = "splash"
            elif act == "back" and not self.entry.text:
                self.state = "splash"
            elif act == "back":
                self.entry.text = ""
            else:
                self.entry.handle(act)
        elif st in ("play", "countdown"):
            if act == "pause":
                self.paused_from = st
                self.state = "paused"
                self.input.clear()
            elif act == "fire":
                self.aimed = False               # fire held: plant and aim
            elif act in ("up", "down", "left", "right") and st == "play" and self.input.fire_held():
                self.session.fire(act)           # turn on the spot and shoot that way
                self.aimed = True
            elif act == "fire_release" and st == "play" and not self.aimed:
                self.session.fire()              # quick tap: shoot the way you face
        elif st == "paused":
            if act == "pause":
                self.state = self.paused_from
            elif act in ("quit", "back"):
                self.session = None
                self.state = "splash"
        elif st == "gameover":
            if act in ("confirm", "start") and self.timer > 1.5:
                self._after_gameover()
        elif st == "name":
            if act in ("confirm", "start"):
                name = self.entry.text.strip() or "EXPLORER"
                self.scores.add(name, self.session.score, self.session.seed)
                self.session = None
                self.state = "splash"
            else:
                self.entry.handle(act)

    def new_game(self):
        seed = int(self.seed_text) if self.seed_text else random.randrange(1, 1_000_000_000)
        self.session = Session(seed, self.sounds)
        self._snap_camera()
        self.state = "countdown"
        self.timer = 3.0

    def _after_gameover(self):
        if self.scores.qualifies(self.session.score):
            self.entry = TextEntry(LETTERS, config.NAME_MAX_LEN)
            self.state = "name"
        else:
            self.session = None
            self.state = "splash"

    # --- update -------------------------------------------------------------------
    def update(self, dt):
        st = self.state
        s = self.session
        if st == "splash" or st == "seed":
            self.splash_t += dt
            return
        if st == "countdown":
            self.timer -= dt
            s.update_effects_only(dt)
            if self.timer <= 0:
                self.state = "play"
                s.invuln = config.INVULNERABLE_TIME
        elif st == "play":
            if s.update(dt, self.input.held_dir(), self.input.fire_held()) == "died":
                self.state = "dying"
                self.timer = config.DEATH_ANIM_TIME
                self.sounds.play("die")
        elif st == "dying":
            self.timer -= dt
            s.update_effects_only(dt)
            if self.timer <= 0:
                s.lives -= 1
                if s.lives > 0:
                    s.respawn()
                    self._snap_camera()
                    self.state = "countdown"
                    self.timer = 3.0
                else:
                    self.state = "gameover"
                    self.timer = 0.0
                    self.sounds.play("gameover")
        elif st == "gameover":
            self.timer += dt
            if self.timer >= 5.0:
                self._after_gameover()
        if s and st in ("play", "countdown", "dying"):
            for tx, ty in s.coin_events:
                self.renderer.repaint_tile(s.world, tx, ty)
            s.coin_events.clear()
            self._follow_camera(dt)

    def _player_px(self):
        x, y = self.session.player.pos
        return self.renderer.tile_center_px(x, y)

    def _snap_camera(self):
        self.cam = list(self._player_px())

    def _follow_camera(self, dt):
        tx, ty = self._player_px()
        k = min(1.0, dt * 8.0)
        self.cam[0] += (tx - self.cam[0]) * k
        self.cam[1] += (ty - self.cam[1]) * k

    # --- drawing ------------------------------------------------------------------
    def draw(self):
        self.screen.fill(config.COLOR_BG)
        st = self.state
        if st in ("splash", "seed"):
            self.draw_splash()
            return
        self.draw_game()
        if st == "countdown":
            n = max(1, math.ceil(self.timer))
            self._center_text(str(n), self.f_big, (255, 240, 200), self.sh // 2 - self.sh // 10)
        elif st == "paused":
            self._dim(140)
            self._center_text("PAUSED", self.f_title, (255, 240, 200), self.sh // 2 - self.sh // 8)
            self._center_text("Seed: %d" % self.session.seed, self.f_mid, (220, 210, 190), self.sh // 2)
            self._center_text("P / Esc / Start: resume      Q / (B): quit to title      M: mute",
                              self.f_small, (200, 190, 170), self.sh // 2 + self.sh // 12)
        elif st == "gameover":
            self._dim(150)
            self._center_text("GAME OVER", self.f_title, (255, 120, 100), self.sh // 2 - self.sh // 6)
            self._center_text("Score: {:,}".format(self.session.score), self.f_mid, (255, 240, 200), self.sh // 2 - self.sh // 30)
            self._center_text("Seed: %d" % self.session.seed, self.f_mid, (200, 190, 170), self.sh // 2 + self.sh // 25)
        elif st == "name":
            self._dim(170)
            self._center_text("NEW HIGH SCORE!", self.f_title, (255, 220, 90), self.sh // 2 - self.sh // 5)
            self._center_text("Score: {:,}".format(self.session.score), self.f_mid, (255, 240, 200), self.sh // 2 - self.sh // 14)
            blink = "_" if int(pygame.time.get_ticks() / 400) % 2 == 0 else " "
            self._center_text("Name: " + self.entry.text + blink, self.f_mid, (255, 255, 255), self.sh // 2)
            self._center_text("Type your name, Enter to save.   Gamepad: up/down letter, right next, left delete, A/Start save",
                              self.f_small, (200, 190, 170), self.sh // 2 + self.sh // 12)

    def _dim(self, alpha):
        ov = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, alpha))
        self.screen.blit(ov, (0, 0))

    def _center_text(self, text, font, color, y):
        img = font.render(text, True, color)
        self.screen.blit(img, ((self.sw - img.get_width()) // 2, y))

    def draw_game(self):
        s = self.session
        r = self.renderer
        cam = self.cam
        scr = self.screen
        r.draw_cave(scr, s.world, cam)
        r.draw_items(scr, s.world, cam, s.time)
        for (wx, wy) in s.webs:
            r.draw_web(scr, cam, wx, wy)
        for b in s.bullets:
            r.draw_bullet(scr, cam, b)
        for b in s.beasts:
            x, y = b.pos
            if b.state == "track":
                r.draw_sonar(scr, cam, x, y, s.time)
            if b.hit_flash > 0 and int(b.hit_flash * 30) % 2 == 0:
                continue
            frame = int(b.anim * 10) % 4
            r.draw_sprite(scr, cam, b.kind, b.facing, frame, x, y, config.BEAST_SIZE[b.kind])
        p = s.player
        x, y = p.pos
        if self.state == "dying":
            k = max(0.0, self.timer / config.DEATH_ANIM_TIME)
            facing = ("up", "right", "down", "left")[int((1 - k) * 12) % 4]
            r.draw_sprite(scr, cam, "explorer", facing, 0, x, y, 0.3 + 0.7 * k, int(255 * k))
        else:
            visible = s.invuln <= 0 or self.state == "countdown" or int(s.invuln * 10) % 2 == 0
            if visible:
                frame = int(p.anim * 10) % 4 if p.moving else 0
                r.draw_sprite(scr, cam, "explorer", p.facing, frame, x, y)
            if s.stuck > 0:
                r.draw_web(scr, cam, x, y, 1.5)
        ox, oy = r.offset(cam)
        ts = r.ts
        for q in s.particles:
            a = 1 - q[4] / q[5]
            pygame.draw.circle(scr, q[6], (int(ox + q[0] * ts + ts / 2), int(oy + q[1] * ts + ts / 2)), max(1, int(ts * 0.18 * a + 1)))
        for pp in s.popups:
            img = self.f_pop.render(pp[2], True, pp[4])
            img.set_alpha(int(255 * max(0.0, 1 - pp[3] / 0.9)))
            scr.blit(img, (int(ox + pp[0] * ts + ts / 2 - img.get_width() / 2), int(oy + pp[1] * ts - img.get_height())))
        self.draw_hud()

    def draw_hud(self):
        s = self.session
        f = self.f_hud
        h = f.get_height() + 12
        bar = pygame.Surface((self.sw, h), pygame.SRCALPHA)
        bar.fill(config.COLOR_HUD_BG)
        self.screen.blit(bar, (0, 0))
        y = 6
        x = 16
        col = config.COLOR_TEXT

        def text(t, c=col):
            nonlocal x
            img = f.render(t, True, c)
            self.screen.blit(img, (x, y))
            x += img.get_width() + 30

        text("SCORE {:,}".format(s.score), (255, 230, 150))
        # lives
        img = f.render("LIVES", True, col)
        self.screen.blit(img, (x, y))
        x += img.get_width() + 8
        icon = self.renderer.sprites.get("explorer", "up", 0, f.get_height())
        for _ in range(min(s.lives, 8)):
            self.screen.blit(icon, (x, y))
            x += f.get_height() + 2
        x += 28
        # ammo
        img = f.render("AMMO", True, col)
        self.screen.blit(img, (x, y))
        x += img.get_width() + 8
        bh = f.get_height()
        for i in range(config.MAX_BULLETS):
            c = (250, 210, 80) if i < s.ammo else (80, 70, 60)
            pygame.draw.rect(self.screen, c, (x, y + bh // 5, max(4, bh // 4), bh * 3 // 5), border_radius=2)
            x += max(4, bh // 4) + 5
        x += 28
        nb = s.next_beast_in
        beasts = "BEASTS %d/%d" % (len(s.beasts), s.beast_limit)
        if nb is not None:
            beasts += "  +1 in %d:%02d" % (int(nb) // 60, int(nb) % 60)
        text(beasts, (255, 170, 150))
        text("DEPTH %d" % s.depth)
        if s.stuck > 0:
            text("STUCK IN WEB %.1f" % s.stuck, (235, 235, 255))
        if self.sounds.muted:
            text("MUTED", (160, 160, 160))

    def draw_splash(self):
        r = self.renderer
        t = self.splash_t
        cam = (r.tile_center_px(40 * math.sin(t * 0.05) + t * 2.0, 20 * math.cos(t * 0.07) + 33))
        self.splash_world.ensure_around(int(cam[0] // r.ts), int(cam[1] // r.ts), budget=2)
        r.draw_cave(self.screen, self.splash_world, cam)
        self._dim(165)
        sh = self.sh
        self._center_text("CAVE EXPLORER", self.f_title, (255, 215, 110), sh // 12)
        self._center_text("Collect coins, find treasure, shoot the beasts. The cave never ends.",
                          self.f_small, (220, 205, 180), sh // 12 + self.f_title.get_height() + 6)
        # high scores
        y = sh // 3
        self._center_text("HIGH SCORES", self.f_mid, (255, 240, 200), y)
        y += self.f_mid.get_height() + 10
        if not self.scores.entries:
            self._center_text("(none yet)", self.f_small, (180, 170, 150), y)
        for i, e in enumerate(self.scores.entries):
            line = "%2d.  %-12s %10s   seed %d" % (i + 1, e["name"], "{:,}".format(e["score"]), e["seed"])
            self._center_text(line, self.f_small, (230, 220, 200), y)
            y += self.f_small.get_height() + 4
        # prompts
        y = sh - sh // 4
        blink = int(pygame.time.get_ticks() / 500) % 2 == 0
        if self.state == "seed":
            cur = "_" if blink else " "
            self._center_text("Seed: " + self.entry.text + cur, self.f_mid, (255, 255, 255), y)
            self._center_text("Type digits, Enter to set, Esc to clear/cancel   (gamepad: up/down digit, right next, A set)",
                              self.f_small, (200, 190, 170), y + self.f_mid.get_height() + 10)
            return
        if blink:
            self._center_text("Press ENTER / SPACE / (A) to start", self.f_mid, (255, 255, 255), y)
        seed = ("Seed: %s   (S / Y to change, Del to clear)" % self.seed_text) if self.seed_text \
            else "Seed: random   (S / Y to set one)"
        self._center_text(seed, self.f_small, (210, 200, 180), y + self.f_mid.get_height() + 12)
        self._center_text("Move: arrows / WASD / D-pad / stick    Fire: tap Space / (A)    Aim: hold fire + direction    Pause: P / Esc / Start    "
                          "Mute: M    F11: window    Esc: quit",
                          self.f_small, (180, 170, 150), y + self.f_mid.get_height() + 16 + self.f_small.get_height())
