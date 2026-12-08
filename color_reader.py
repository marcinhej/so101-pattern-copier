"""Read the colors of the 4 pattern slots (P1..P4) from a webcam.

    python color_reader.py              live view with labels
    python color_reader.py --camera 1   use another camera (the choice is remembered)
    python color_reader.py --list       show which camera numbers work

In the window:
    click   mark the centers of P1, P2, P3, P4, in that order (first run, or after pressing r)
    l       LEARN: with one block in each slot, type the 4 color names; they are remembered
    r       reset the slot positions and click them again
    c       forget all learned colors
    q       quit

Colors are recognized by comparing with the examples you taught using "l", so teach them
under the same lighting you will demo in.
"""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

VISION_FILE = Path(__file__).resolve().parent / "vision.json"
PATCH = 9            # half-size in pixels of the square sampled around each slot center
UNKNOWN_DIST = 45.0  # farther than this from every learned color = "unknown"
EMPTY_CHROMA = 14.0  # less colorful than this = an empty spot (bare table or tape)
SLOT_NAMES = ["P1", "P2", "P3", "P4", "S1", "S2", "S3", "S4"]  # S1..S4 are optional


def load_cfg() -> dict:
    cfg = {"camera": 0, "slots": [], "colors": {}}
    if VISION_FILE.exists():
        cfg.update(json.loads(VISION_FILE.read_text()))
    return cfg


def save_cfg(cfg: dict) -> None:
    VISION_FILE.write_text(json.dumps(cfg, indent=2))


def open_camera(index: int):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise SystemExit(f"Camera {index} did not open. Try: python color_reader.py --list")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    for _ in range(8):  # let exposure settle
        cap.read()
    return cap


def sample_lab(frame, xy) -> np.ndarray:
    """Median color of a small patch around xy, in Lab (a perceptual color space)."""
    x, y = int(xy[0]), int(xy[1])
    h, w = frame.shape[:2]
    patch = frame[max(0, y - PATCH):min(h, y + PATCH + 1), max(0, x - PATCH):min(w, x + PATCH + 1)]
    lab = cv2.cvtColor(patch, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    return np.median(lab, axis=0)


def classify(lab: np.ndarray, colors: dict) -> tuple[str, float]:
    """Name of the nearest learned color and its distance. Brightness counts half, so shadows matter less."""
    # Grey table and black tape have almost no colorfulness; every block has a lot.
    chroma = float(np.hypot(lab[1] - 128.0, lab[2] - 128.0))
    if chroma < EMPTY_CHROMA:
        return "empty", chroma
    best, best_d = "unknown", 1e9
    for name, examples in colors.items():
        if name == "empty":
            continue
        for ex in examples:
            d = float(np.sqrt((0.5 * (lab[0] - ex[0])) ** 2 + (lab[1] - ex[1]) ** 2 + (lab[2] - ex[2]) ** 2))
            if d < best_d:
                best, best_d = name, d
    if best_d > UNKNOWN_DIST:
        return "unknown", best_d
    return best, best_d


def read_slots(cap, cfg: dict, frames: int = 8) -> tuple[list[str], list[np.ndarray]]:
    """Read every slot over several frames and return (names, average Lab values)."""
    samples = [[] for _ in cfg["slots"]]
    for _ in range(frames):
        ok, frame = cap.read()
        if not ok:
            continue
        for i, xy in enumerate(cfg["slots"]):
            samples[i].append(sample_lab(frame, xy))
    labs = [np.median(np.array(s), axis=0) for s in samples]
    return [classify(lab, cfg["colors"])[0] for lab in labs], labs


def read_pattern() -> list[str]:
    """Used by main.py: open the camera, read P1..P4 once, close it."""
    cfg = load_cfg()
    if len(cfg["slots"]) < 4:
        raise SystemExit("Slots are not marked yet. Run color_reader.py and click P1..P4.")
    if not cfg["colors"]:
        raise SystemExit("No colors learned yet. Run color_reader.py and press l.")
    cap = open_camera(cfg["camera"])
    try:
        names, _ = read_slots(cap, cfg, frames=12)
    finally:
        cap.release()
    return names[:4]


def draw_labels(frame, cfg: dict, names: list[str]):
    """Draw a box and 'P1: blue' style label on each spot. Returns the same picture, marked up."""
    for i, (x, y) in enumerate(cfg["slots"]):
        text = f"{SLOT_NAMES[i]}: {names[i]}" if i < len(names) else SLOT_NAMES[i]
        cv2.rectangle(frame, (x - PATCH, y - PATCH), (x + PATCH, y + PATCH), (255, 255, 255), 2)
        cv2.putText(frame, text, (x - 30, y - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
        cv2.putText(frame, text, (x - 30, y - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    return frame


def read_scene(save_to=None) -> tuple[list[str], list[str] | None]:
    """Pattern colors (P1..P4) and, if the supply slots were clicked too, supply colors (S1..S4).

    If save_to is a file path, the picture the colors were read from is saved there with labels drawn on.
    """
    cfg = load_cfg()
    if len(cfg["slots"]) < 4:
        raise SystemExit("Slots are not marked yet. Run color_reader.py and click P1..P4.")
    if not cfg["colors"]:
        raise SystemExit("No colors learned yet. Run color_reader.py and press l.")
    cap = open_camera(cfg["camera"])
    try:
        names, _ = read_slots(cap, cfg, frames=12)
        if save_to is not None:
            ok, frame = cap.read()
            if ok:
                cv2.imwrite(str(save_to), draw_labels(frame, cfg, names))
    finally:
        cap.release()
    return names[:4], (names[4:8] if len(names) >= 8 else None)


def list_cameras() -> None:
    for i in range(5):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        ok = cap.isOpened() and cap.read()[0]
        print(f"camera {i}: {'works' if ok else 'no'}")
        cap.release()


def live_view(cfg: dict) -> None:
    import tkinter as tk
    from tkinter import simpledialog

    from PIL import Image, ImageTk

    cap = open_camera(cfg["camera"])
    root = tk.Tk()
    root.title("Color reader  |  click P1..P4   l=learn   r=reset slots   c=clear colors   q=quit")
    label = tk.Label(root)
    label.pack()
    status = tk.Label(root, font=("Segoe UI", 12), anchor="w", justify="left")
    status.pack(fill="x")
    state = {"labs": [], "names": []}

    def on_click(event):
        if len(cfg["slots"]) < 8:
            cfg["slots"].append([event.x, event.y])
            save_cfg(cfg)

    def on_key(event):
        key = event.keysym.lower()
        if key == "q":
            root.destroy()
        elif key == "r":
            cfg["slots"] = []
            save_cfg(cfg)
        elif key == "c":
            cfg["colors"] = {}
            save_cfg(cfg)
        elif key == "l" and len(state["labs"]) >= 4:
            labs = [lab.tolist() for lab in state["labs"][:4]]
            text = simpledialog.askstring(
                "Learn colors",
                "Type the colors now in P1, P2, P3, P4, separated by spaces.\n"
                "Use - for a slot to ignore.   Example:  red green blue yellow",
                parent=root,
            )
            if text:
                names = text.replace(",", " ").lower().split()
                if len(names) != 4:
                    status.config(text=f"Need exactly 4 names, got {len(names)}. Press l to try again.")
                    return
                for name, lab in zip(names, labs):
                    if name != "-":
                        cfg["colors"].setdefault(name, []).append([round(v, 1) for v in lab])
                save_cfg(cfg)

    def tick():
        ok, frame = cap.read()
        if ok:
            if len(cfg["slots"]) >= 4:
                state["labs"] = [sample_lab(frame, xy) for xy in cfg["slots"]]
                state["names"] = [classify(lab, cfg["colors"])[0] for lab in state["labs"]]
            for i, (x, y) in enumerate(cfg["slots"]):
                cv2.rectangle(frame, (x - PATCH, y - PATCH), (x + PATCH, y + PATCH), (255, 255, 255), 2)
                text = SLOT_NAMES[i]
                if i < len(state["names"]) and cfg["colors"]:
                    text += ": " + state["names"][i]
                cv2.putText(frame, text, (x - 30, y - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
                cv2.putText(frame, text, (x - 30, y - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            if len(cfg["slots"]) < 4:
                msg = f"Click the center of {SLOT_NAMES[len(cfg['slots'])]}"
            elif not cfg["colors"]:
                msg = "Put one block in each slot, then press l to teach the color names"
            else:
                msg = "Pattern: " + "  ".join(state["names"][:4])
                if len(cfg["slots"]) == 8:
                    msg += "    Supply: " + "  ".join(state["names"][4:8])
                else:
                    msg += f"    (optional: click {SLOT_NAMES[len(cfg['slots'])]} to read the supply row too)"
            status.config(text=msg)
            img = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
            label.config(image=img)
            label.image = img
        root.after(60, tick)

    label.bind("<Button-1>", on_click)
    root.bind("<Key>", on_key)
    tick()
    root.mainloop()
    cap.release()


def main() -> None:
    cfg = load_cfg()
    if "--list" in sys.argv:
        list_cameras()
        return
    if "--camera" in sys.argv:
        cfg["camera"] = int(sys.argv[sys.argv.index("--camera") + 1])
        cfg["slots"] = []  # a different camera sees the slots somewhere else
        save_cfg(cfg)
    live_view(cfg)
    time.sleep(0.2)
    cfg = load_cfg()
    print(f"Saved to {VISION_FILE.name}: {len(cfg['slots'])}/4 slots marked, colors learned: {list(cfg['colors']) or 'none'}")


if __name__ == "__main__":
    main()
