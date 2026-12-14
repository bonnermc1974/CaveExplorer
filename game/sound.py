"""Sound effects synthesized in code, so no sound files are needed."""
import array
import math
import random

import pygame

import config


def _env(t, attack, decay):
    a = min(1.0, t / attack) if attack > 0 else 1.0
    return a * math.exp(-t * decay)


class Sounds:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            pygame.mixer.set_num_channels(16)
            self.rate, _fmt, self.channels = pygame.mixer.get_init()
            self._build()
            self.enabled = True
        except Exception as exc:  # no audio device, etc. The game still runs.
            print("Sound disabled:", exc)

    def toggle_mute(self):
        self.muted = not self.muted

    def play(self, name):
        if not self.enabled or self.muted:
            return
        if name == "coin":
            name = random.choice(("coin0", "coin1", "coin2"))
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    # --- synthesis ----------------------------------------------------------
    def _to_sound(self, samples, volume):
        peak = max(1e-6, max(abs(s) for s in samples))
        scale = 32767 * volume * config.SOUND_VOLUME / peak
        data = array.array("h")
        for s in samples:
            v = int(max(-32767, min(32767, s * scale)))
            for _ in range(self.channels):
                data.append(v)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def _pew(self):
        """Classic pew: fast descending square-ish sweep."""
        dur, out, phase = 0.16, [], 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            freq = 1500 * (0.25 ** (t / dur))
            phase += 2 * math.pi * freq / self.rate
            s = math.sin(phase)
            sq = 1.0 if s > 0 else -1.0
            out.append((0.6 * sq + 0.4 * s) * _env(t, 0.002, 14))
        return out

    def _ding(self, freq):
        """Very short, soft, low ding for coins."""
        dur, out = 0.07, []
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            s = math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(2 * math.pi * 2 * freq * t)
            out.append(s * _env(t, 0.003, 45))
        return out

    def _arpeggio(self, notes, step, tail):
        out = []
        total = step * (len(notes) - 1) + tail
        n = int(self.rate * total)
        buf = [0.0] * n
        for k, freq in enumerate(notes):
            start = int(self.rate * step * k)
            for i in range(start, n):
                t = (i - start) / self.rate
                s = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(2 * math.pi * 3 * freq * t)
                buf[i] += s * _env(t, 0.004, 6)
        out.extend(buf)
        return out

    def _chime(self):
        out = []
        for freq in (520, 780):
            for i in range(int(self.rate * 0.08)):
                t = i / self.rate
                out.append(math.sin(2 * math.pi * freq * t) * _env(t, 0.004, 20))
        return out

    def _pop(self, dur, alpha, thump, decay):
        out, y, phase = [], 0.0, 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            y += alpha * (random.uniform(-1, 1) - y)
            freq = thump * (1 - 0.5 * t / dur)
            phase += 2 * math.pi * freq / self.rate
            out.append((y * 2.0 + 0.7 * math.sin(phase)) * _env(t, 0.002, decay))
        return out

    def _sweep(self, dur, f0, f1):
        out, phase = [], 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            phase += 2 * math.pi * (f0 + (f1 - f0) * t / dur) / self.rate
            wob = 1 + 0.3 * math.sin(2 * math.pi * 25 * t)
            out.append(math.sin(phase * wob) * _env(t, 0.005, 8))
        return out

    def _click(self):
        out = []
        for i in range(int(self.rate * 0.03)):
            t = i / self.rate
            out.append(random.uniform(-1, 1) * _env(t, 0.001, 150))
        return out

    def _melody(self, notes):
        out, phase = [], 0.0
        for freq, dur in notes:
            for i in range(int(self.rate * dur)):
                t = i / self.rate
                phase += 2 * math.pi * freq / self.rate
                env = min(1.0, t / 0.02) * min(1.0, (dur - t) / 0.08)
                out.append((math.sin(phase) + 0.25 * math.sin(2 * phase)) * env)
        return out

    def _build(self):
        self.sounds["pew"] = self._to_sound(self._pew(), 0.30)
        for k, f in enumerate((300, 320, 340)):
            self.sounds["coin%d" % k] = self._to_sound(self._ding(f), 0.07)
        self.sounds["treasure"] = self._to_sound(
            self._arpeggio((523, 659, 784, 1047, 1319), 0.09, 0.6), 0.40)
        self.sounds["ammo"] = self._to_sound(self._chime(), 0.30)
        self.sounds["beast_die"] = self._to_sound(self._pop(0.22, 0.2, 120, 16), 0.40)
        self.sounds["empty"] = self._to_sound(self._click(), 0.25)
        self.sounds["die"] = self._to_sound(self._melody(((392, 0.15), (330, 0.15), (262, 0.35))), 0.35)
        self.sounds["gameover"] = self._to_sound(
            self._melody(((523, 0.28), (392, 0.28), (330, 0.28), (262, 0.7))), 0.35)
        self.sounds["web"] = self._to_sound(self._sweep(0.35, 300, 120), 0.30)
        self.sounds["hit"] = self._to_sound(self._pop(0.10, 0.35, 200, 30), 0.35)
        self.sounds["extra_life"] = self._to_sound(self._arpeggio((659, 880, 1319), 0.07, 0.3), 0.3)
