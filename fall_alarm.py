"""Local alarm for Raspberry Pi OS. Never changes system mixer settings."""
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from threading import Lock, Thread

import numpy as np


def write_alarm(path):
    """Six seconds of alternating tones, with short fades to prevent clicks."""
    rate = 44100
    t = np.arange(int(.30 * rate)) / rate
    envelope = np.clip(np.minimum(t, .30 - t) / .005, 0, 1)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for _ in range(4):
            for hz in (880, 1320, 880, 1320):
                tone = np.sin(2 * np.pi * hz * t) * envelope * 30000
                wav.writeframes(tone.astype("<i2").tobytes())
            wav.writeframes(bytes(2 * len(t)))


class FallAlarm:
    def __init__(self):
        self.players = [path for name in ("pw-play", "paplay", "aplay")
                        if (path := shutil.which(name))]
        self.busy = Lock()
        if not self.players:
            print("WARNING: Audible alarm unavailable. Install alsa-utils on the Pi "
                  "and restart the app. Terminal alerts remain enabled.", file=sys.stderr, flush=True)

    def play(self):
        """Try available players in order. Return success for the speaker test."""
        if not self.players:
            return False
        try:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "fall.wav"
                write_alarm(path)
                for player in self.players:
                    try:
                        subprocess.run([player, str(path)], check=True, timeout=10,
                                       stdin=subprocess.DEVNULL)
                        return True
                    except (OSError, subprocess.SubprocessError) as exc:
                        print(f"Audio player failed: {exc}", file=sys.stderr, flush=True)
        except (OSError, wave.Error) as exc:
            print(f"Cannot prepare alarm: {exc}", file=sys.stderr, flush=True)
        print("WARNING: Alarm playback failed. Check the Pi audio output.", file=sys.stderr, flush=True)
        return False

    def _worker(self):
        try:
            self.play()
        finally:
            self.busy.release()

    def trigger(self):
        """Keep inference running and avoid overlapping alarms."""
        if not self.players or not self.busy.acquire(blocking=False):
            return
        try:
            Thread(target=self._worker, name="fall-alarm", daemon=False).start()
        except RuntimeError as exc:
            self.busy.release()
            print(f"Cannot start alarm: {exc}", file=sys.stderr, flush=True)
