"""Cave Explorer — run this file to play:  python main.py"""
import os
import sys

import pygame

os.chdir(os.path.dirname(os.path.abspath(__file__)))

from game.app import App  # noqa: E402


def main():
    if sys.platform == "win32":
        try:  # use the real monitor resolution, not a DPI-scaled one
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    try:
        App().run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
