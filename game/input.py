"""Keyboard + gamepad merged into one set of actions.

process(event) turns one pygame event into a list of action names. held_dir() gives
the direction currently held (most recently pressed key wins; gamepad if no key).
"""
import pygame

KEY_DIRS = {
    pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
}
WASD_DIRS = {pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right"}

BTN_A, BTN_B, BTN_X, BTN_Y, BTN_BACK, BTN_START = 0, 1, 2, 3, 6, 7
STICK_DEADZONE = 0.4
TRIGGER_AXIS = 5


class Input:
    def __init__(self):
        self.key_stack = []
        self.text_mode = False
        self.joysticks = {}
        self.hat_dir = {}
        self.stick_dir = {}
        self.trigger_down = {}
        self.fire_sources = set()    # what is holding fire down: "key", ("btn", id), ("trig", id)

    # --- state ----------------------------------------------------------------
    def held_dir(self):
        if self.key_stack:
            return self.key_stack[-1]
        for d in self.hat_dir.values():
            if d:
                return d
        for d in self.stick_dir.values():
            if d:
                return d
        return None

    def fire_held(self):
        return bool(self.fire_sources)

    def clear(self):
        self.key_stack.clear()
        self.fire_sources.clear()

    def _fire_down(self, src):
        was = bool(self.fire_sources)
        self.fire_sources.add(src)
        return [] if was else ["fire"]

    def _fire_up(self, src):
        if src not in self.fire_sources:
            return []
        self.fire_sources.discard(src)
        return [] if self.fire_sources else ["fire_release"]

    # --- events ---------------------------------------------------------------
    def process(self, ev):
        acts = []
        t = ev.type
        if t == pygame.KEYDOWN:
            k = ev.key
            d = KEY_DIRS.get(k) or (None if self.text_mode else WASD_DIRS.get(k))
            if d:
                if d in self.key_stack:
                    self.key_stack.remove(d)
                self.key_stack.append(d)
                acts.append(d)
            if self.text_mode:
                if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    acts.append("confirm")
                elif k == pygame.K_ESCAPE:
                    acts.append("back")
                elif k == pygame.K_BACKSPACE:
                    acts.append("backspace")
                elif ev.unicode and ev.unicode.isprintable() and not d:
                    acts.append(("text", ev.unicode))
                return acts
            if k == pygame.K_SPACE:
                acts += self._fire_down("key") + ["confirm"]
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                acts.append("confirm")
            elif k == pygame.K_ESCAPE:
                acts += ["back", "pause", "esc"]
            elif k == pygame.K_p:
                acts.append("pause")
            elif k == pygame.K_q:
                acts.append("quit")
            elif k == pygame.K_m:
                acts.append("mute")
            elif k == pygame.K_F11:
                acts.append("fullscreen")
            elif k == pygame.K_DELETE:
                acts.append("clear")
            if k == pygame.K_s:
                acts.append("seed")
        elif t == pygame.KEYUP:
            if ev.key == pygame.K_SPACE:
                acts += self._fire_up("key")
            for table in (KEY_DIRS, WASD_DIRS):
                d = table.get(ev.key)
                if d and d in self.key_stack and not self._other_key_holds(ev.key, d):
                    self.key_stack.remove(d)
        elif t == pygame.WINDOWFOCUSLOST:
            self.clear()
        elif t == pygame.JOYDEVICEADDED:
            try:
                j = pygame.joystick.Joystick(ev.device_index)
                self.joysticks[j.get_instance_id()] = j
            except pygame.error:
                pass
        elif t == pygame.JOYDEVICEREMOVED:
            iid = ev.instance_id
            self.joysticks.pop(iid, None)
            self.hat_dir.pop(iid, None)
            self.stick_dir.pop(iid, None)
            self.fire_sources.discard(("btn", iid))
            self.fire_sources.discard(("trig", iid))
        elif t == pygame.JOYBUTTONDOWN:
            b = ev.button
            if b == BTN_A:
                acts += self._fire_down(("btn", ev.instance_id)) + ["confirm"]
            elif b == BTN_B:
                acts.append("back")
            elif b == BTN_Y:
                acts.append("seed")
            elif b == BTN_START:
                acts += ["pause", "start"]
            elif b == BTN_BACK:
                acts.append("back")
        elif t == pygame.JOYBUTTONUP:
            if ev.button == BTN_A:
                acts += self._fire_up(("btn", ev.instance_id))
        elif t == pygame.JOYHATMOTION:
            x, y = ev.value
            d = None
            if y > 0:
                d = "up"
            elif y < 0:
                d = "down"
            elif x < 0:
                d = "left"
            elif x > 0:
                d = "right"
            if d and d != self.hat_dir.get(ev.instance_id):
                acts.append(d)
            self.hat_dir[ev.instance_id] = d
        elif t == pygame.JOYAXISMOTION:
            iid = ev.instance_id
            j = self.joysticks.get(iid)
            if j is None:
                return acts
            if ev.axis in (0, 1):
                ax = j.get_axis(0)
                ay = j.get_axis(1)
                d = None
                if max(abs(ax), abs(ay)) > STICK_DEADZONE:
                    if abs(ax) > abs(ay):
                        d = "right" if ax > 0 else "left"
                    else:
                        d = "down" if ay > 0 else "up"
                if d and d != self.stick_dir.get(iid):
                    acts.append(d)
                self.stick_dir[iid] = d
            elif ev.axis == TRIGGER_AXIS:
                down = ev.value > 0.5
                if down and not self.trigger_down.get(iid):
                    acts += self._fire_down(("trig", iid))
                elif not down and self.trigger_down.get(iid):
                    acts += self._fire_up(("trig", iid))
                self.trigger_down[iid] = down
        return acts

    @staticmethod
    def _other_key_holds(released, d):
        """True if the other key mapped to the same direction is still held."""
        pressed = pygame.key.get_pressed()
        for table in (KEY_DIRS, WASD_DIRS):
            for k, kd in table.items():
                if kd == d and k != released and pressed[k]:
                    return True
        return False
