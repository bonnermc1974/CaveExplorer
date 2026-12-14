"""Persistent top-10 high-score list stored as JSON on this computer."""
import json
import os

import config


class HighScores:
    def __init__(self, path):
        self.path = path
        self.entries = []
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.entries = [{"name": str(e["name"]), "score": int(e["score"]),
                             "seed": int(e.get("seed", 0))} for e in data]
        except (OSError, ValueError, KeyError, TypeError):
            self.entries = []
        self._trim()

    def save(self):
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.entries, f, indent=2)
            os.replace(tmp, self.path)
        except OSError as exc:
            print("Could not save high scores:", exc)

    def _trim(self):
        self.entries.sort(key=lambda e: e["score"], reverse=True)
        del self.entries[config.HIGHSCORE_COUNT:]

    def qualifies(self, score):
        if score <= 0:
            return False
        return len(self.entries) < config.HIGHSCORE_COUNT or score > self.entries[-1]["score"]

    def add(self, name, score, seed):
        self.entries.append({"name": name, "score": score, "seed": seed})
        self._trim()
        self.save()
