"""Full demo: read the 4-color pattern with the camera, then rebuild it with the arm.

    python main.py                          use SUPPLY_COLORS below
    python main.py red blue green yellow    say what is on S1 S2 S3 S4 this run
    python main.py --dry                    read and plan only; the arm does not move

Before running: blocks on S1..S4 (any order), pattern on P1..P4, B1..B4 empty,
arm resting at its home pose so it does not block the camera.

Version 2: if a pattern color has no matching supply block, that spot is left empty and
the rest of the pattern is still built (version 1 refused to start).
"""
import os
import sys
import time
from pathlib import Path

from arm_common import BUILD_SPOTS, SUPPLY_SPOTS, load_poses, make_follower, missing_poses
from color_reader import read_scene
from test_pick_place import go_home, pick_and_place

# The picture the camera read from, with labels drawn on. Overwritten on every run.
SNAPSHOT = Path(__file__).resolve().parent / "last_view.jpg"

# The colors of the blocks you put on S1, S2, S3, S4, in that order. Always lay them out the same way.
SUPPLY_COLORS = ["blue", "red", "purple", "yellow"]  # only used if the camera can't see the supply row


def make_plan(pattern: list[str], supply: list[str]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """For each pattern slot, choose an unused supply block of that color.

    Returns (plan, skipped): plan is a list of (from, to, color) moves; skipped lists, in words,
    every pattern slot that could not be filled. A slot that can't be filled is left out and the
    rest of the pattern is still built.
    """
    # Only real, recognized blocks can be used: ignore empty spots and colors the camera doesn't know.
    free = [(spot, color) for spot, color in zip(SUPPLY_SPOTS, supply) if color not in ("empty", "unknown")]
    plan, skipped = [], []
    for build_spot, color in zip(BUILD_SPOTS, pattern):
        if color == "empty":
            continue  # a gap in the pattern stays a gap in the copy
        if color == "unknown":
            skipped.append(f"{build_spot}: the camera could not recognize the pattern color")
            continue
        match = next((item for item in free if item[1] == color), None)
        if match is None:
            skipped.append(f"{build_spot}: needs {color}, but no free supply block has that color")
            continue
        free.remove(match)
        plan.append((match[0], build_spot, color))
    return plan, skipped


def main() -> None:
    args = [a.lower() for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv

    print("Reading the pattern from the camera...")
    pattern, seen_supply = read_scene(save_to=SNAPSHOT)
    if SNAPSHOT.exists() and "--no-picture" not in sys.argv:
        try:
            os.startfile(SNAPSHOT)  # pop the labeled picture open in the default photo viewer
        except OSError:
            pass  # a missing viewer must never stop the demo
    if len(args) == 4:
        supply, source = args, "typed on the command line"
    elif seen_supply is not None:
        supply, source = seen_supply, "read by the camera"
    else:
        supply, source = SUPPLY_COLORS, "from SUPPLY_COLORS in main.py"
    print("  Pattern (P1..P4):", "  ".join(pattern))
    print("  Supply  (S1..S4):", "  ".join(supply), f"  [{source}]")

    plan, skipped = make_plan(pattern, supply)
    print("\nPlan:")
    for src, dst, color in plan:
        print(f"  {color:<8} {src} -> {dst}")
    if skipped:
        print("\nLeaving these spots empty:")
        for reason in skipped:
            print("  " + reason)
    if not plan:
        print("\nNothing can be built: no supply block matches the pattern.")
        return
    if dry:
        print("\n(dry run: the arm stays still)")
        return

    poses = load_poses()
    need = missing_poses(poses)
    if need:
        raise SystemExit(f"These poses are not taught yet: {need}\nRun: python teach_poses.py")

    input("\nClear the area around the arm, then press ENTER to build (Ctrl+C to cancel)...")
    robot = make_follower()
    robot.connect()
    try:
        go_home(robot, poses)
        for src, dst, _ in plan:
            pick_and_place(robot, poses, src, dst)
        go_home(robot, poses)
        done = "Pattern rebuilt." if not skipped else f"Built {len(plan)} of {len(plan) + len(skipped)} blocks; the rest had no matching supply block."
        print(f"\n{done} The arm goes limp in 2 seconds.")
        time.sleep(2)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    main()
