"""Teach the arm its positions by moving the leader. The follower copies it live.

    python teach_poses.py                  teach every pose that is still missing
    python teach_poses.py --all            re-teach everything
    python teach_poses.py S2_down B1_down  re-teach just these

For each pose: steer the follower there with the leader, then press ENTER to save.
Keys:  ENTER = save   s = skip this pose   q = quit (what you saved is kept)
"""
import json
import msvcrt
import sys
import time

from arm_common import (
    ARM_JOINTS, GRIPPER, POSES_FILE, make_follower, make_leader, move_to,
    read_joints, required_pose_names, save_poses,
)

HELP = {
    "home": "a safe resting pose: arm folded low, clear of the blocks and NOT blocking the camera",
    "grip_open": "open the gripper just wide enough to drop over a block (arm position doesn't matter)",
    "grip_closed": "put a block between the jaws and squeeze the trigger until it is held (arm position doesn't matter)",
}


def describe(name: str) -> str:
    if name in HELP:
        return HELP[name]
    spot, height = name.split("_")
    if height == "up":
        return f"hover about 8 cm straight above {spot}, gripper pointing down"
    return f"lower onto {spot} so the open jaws are around where a block sits, just above the table"


def wait_key(leader, follower) -> str:
    """Mirror the leader on the follower until a key is pressed; return that key."""
    while True:
        follower.send_action(leader.get_action())
        if msvcrt.kbhit():
            key = msvcrt.getch()
            if key in (b"\r", b"\n"):
                return "save"
            if key in (b"s", b"S"):
                return "skip"
            if key in (b"q", b"Q", b"\x03"):
                return "quit"
        time.sleep(1 / 60)


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    poses = json.loads(POSES_FILE.read_text()) if POSES_FILE.exists() else {}
    if args:
        todo = args
        unknown = [a for a in todo if a not in required_pose_names()]
        if unknown:
            raise SystemExit(f"Unknown pose name(s): {unknown}\nValid names: {required_pose_names()}")
    elif "--all" in sys.argv:
        todo = required_pose_names()
    else:
        todo = [n for n in required_pose_names() if n not in poses]
    if not todo:
        print("Every pose is already taught. Use --all to redo them, or name the ones to redo.")
        return

    leader, follower = make_leader(), make_follower()
    leader.connect()
    follower.connect()
    try:
        print("\nMoving the follower gently to match the leader...")
        first = leader.get_action()
        move_to(follower, {k.removesuffix(".pos"): v for k, v in first.items()}, seconds=2.0)
        print(f"{len(todo)} pose(s) to teach.  ENTER = save   s = skip   q = quit\n")
        for i, name in enumerate(todo, 1):
            print(f"[{i}/{len(todo)}] {name}: {describe(name)}")
            print("        ...press ENTER when the follower is there", end="", flush=True)
            key = wait_key(leader, follower)
            if key == "quit":
                print("\nStopping early.")
                break
            if key == "skip":
                print("  (skipped)")
                continue
            time.sleep(0.2)
            now = read_joints(follower)
            if name.startswith("grip_"):
                poses[name] = {GRIPPER: round(now[GRIPPER], 2)}
            else:
                poses[name] = {j: round(now[j], 2) for j in ARM_JOINTS}
            save_poses(poses)
            print(f"  saved {poses[name]}")
    finally:
        print("\nLetting go: support the follower, it goes limp now.")
        time.sleep(1.5)
        follower.disconnect()
        leader.disconnect()
    still = [n for n in required_pose_names() if n not in poses]
    print(f"Saved to {POSES_FILE}.", f"Still missing: {still}" if still else "All poses taught.")


if __name__ == "__main__":
    main()
