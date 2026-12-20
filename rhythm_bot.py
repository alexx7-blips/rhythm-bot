"""
WASD rhythm minigame bot (Windows).  Needs: pip install mss numpy pydirectinput keyboard

  F6  start / stop        F7  print live lane values (tuning)        F8  quit
Run the game in borderless/windowed-fullscreen on your main monitor, open the minigame, press F6.
Run this script as Administrator if the keys don't reach the game.
"""
import time, sys, threading
import numpy as np, mss, keyboard, pydirectinput

pydirectinput.PAUSE = 0

# ---------------- CONFIG (all positions are fractions of the screen, so any resolution works) ----------------
LANES   = ["w", "a", "s", "d"]
LANE_X  = [0.4219, 0.4740, 0.5260, 0.5781]   # centre of each key column (fraction of width)
KEY_Y   = 0.924                              # y of the key row (fraction of height)
SENSE_Y = 0.835                              # y where a falling note is spotted (above the keys)
FALL_PX = 0.592                              # note fall speed, fraction of screen height per second (~640px @1080p)
TUNE    = 0.130                              # extra seconds before pressing so the note is ON the key. Pressing EARLY -> raise it, LATE -> lower it (try steps of 0.02)
PATCH   = 0.010                              # half-size of sampled square (fraction of height)
THRESH  = 18                                 # colour change needed to count as a note; lower = more sensitive
COOLDOWN = 0.11                              # min seconds between presses on the same lane
HOLD    = 0.035                              # how long each key is held down
MONITOR = 1                                  # 1 = primary monitor
# -------------------------------------------------------------------------------------------------------------

DELAY = max(0.0, (KEY_Y - SENSE_Y) / FALL_PX + TUNE)   # seconds between spotting a note and pressing

class Lanes:
    """Per-lane background tracking + note detection. Pure logic, no I/O, so it can be tested on video."""
    def __init__(self):
        self.base = [None] * 4
        self.last = [-9.0] * 4
    def update(self, samples, t):
        """samples: 4 RGB means. returns list of lanes that should be scheduled."""
        hits = []
        for i, s in enumerate(samples):
            s = np.asarray(s, dtype=float)
            if self.base[i] is None:
                self.base[i] = s.copy(); continue
            diff = np.abs(s - self.base[i]).sum() / 3
            if diff > THRESH:
                if t - self.last[i] > COOLDOWN:
                    hits.append(i)
                self.last[i] = t            # keep cooldown alive while the note covers the patch
            else:
                self.base[i] += 0.05 * (s - self.base[i])   # follow slow background changes only when idle
        return hits

def grab_regions(sct, mon):
    W, H = mon["width"], mon["height"]
    r = max(2, int(PATCH * H))
    out = []
    boxes = []
    for fx in LANE_X:
        cx, cy = int(fx * W), int(SENSE_Y * H)
        boxes.append({"left": mon["left"] + cx - r, "top": mon["top"] + cy - r, "width": 2 * r, "height": 2 * r})
    # one grab covering the whole sense row is faster than 4 grabs
    left = min(b["left"] for b in boxes); right = max(b["left"] + b["width"] for b in boxes)
    row = {"left": left, "top": boxes[0]["top"], "width": right - left, "height": 2 * r}
    return row, [(b["left"] - left, b["width"]) for b in boxes]

def main():
    running = False; debug = False; quit_ = False
    def tog():
        nonlocal running; running = not running; print("RUNNING" if running else "PAUSED")
    def dbg():
        nonlocal debug; debug = not debug
    def q():
        nonlocal quit_; quit_ = True
    keyboard.add_hotkey("f6", tog); keyboard.add_hotkey("f7", dbg); keyboard.add_hotkey("f8", q)

    def press(key):
        pydirectinput.keyDown(key); time.sleep(HOLD); pydirectinput.keyUp(key)
    def later(key):
        time.sleep(DELAY); press(key)

    print(f"Ready. delay={DELAY*1000:.0f} ms. F6 start/stop, F7 debug, F8 quit.")
    lanes = Lanes()
    with mss.mss() as sct:
        mon = sct.monitors[MONITOR]
        row, cols = grab_regions(sct, mon)
        while not quit_:
            t = time.perf_counter()
            if not running:
                lanes = Lanes(); time.sleep(0.05); continue
            img = np.asarray(sct.grab(row))[:, :, :3][:, :, ::-1]      # BGRA -> RGB
            samples = [img[:, x:x + w].reshape(-1, 3).mean(0) for x, w in cols]
            if debug:
                print(" | ".join("%3d,%3d,%3d" % tuple(s) for s in samples))
            for i in lanes.update(samples, t):
                threading.Thread(target=later, args=(LANES[i],), daemon=True).start()
            time.sleep(max(0, 1 / 240 - (time.perf_counter() - t)))
    print("bye")

if __name__ == "__main__":
    main()
