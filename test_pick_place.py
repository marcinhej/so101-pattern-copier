"""Pick a block from one spot and place it on another, using the taught poses.

    python test_pick_place.py            S1 -> B1
    python test_pick_place.py S3 B2      S3 -> B2
    python test_pick_place.py --visit    just hover over every taught spot (no grabbing)
"""
import sys
import time

from arm_common import (
    BUILD_SPOTS, GRIP_SQUEEZE, GRIP_TIME_S, GRIPPER, SUPPLY_SPOTS, load_poses,
    make_follower, missing_poses, move_to, send_joints,
)


def grip_values(poses: dict) -> tuple[float, float]:
    """(open, closed) gripper commands. Closed goes a little past the taught value for a firm hold."""
    g_open = poses["grip_open"][GRIPPER]
    g_closed = poses["grip_closed"][GRIPPER]
    return g_open, g_closed + (g_closed - g_open) * GRIP_SQUEEZE


def set_gripper(robot, value: float) -> None:
    send_joints(robot, {GRIPPER: value})
    time.sleep(GRIP_TIME_S)


def go_home(robot, poses: dict) -> None:
    move_to(robot, poses["home"])


def pick(robot, poses: dict, spot: str) -> None:
    g_open, g_closed = grip_values(poses)
    set_gripper(robot, g_open)
    move_to(robot, poses[f"{spot}_up"])
    move_to(robot, poses[f"{spot}_down"])
    set_gripper(robot, g_closed)
    move_to(robot, poses[f"{spot}_up"])


def place(robot, poses: dict, spot: str) -> None:
    g_open, _ = grip_values(poses)
    move_to(robot, poses[f"{spot}_up"])
    move_to(robot, poses[f"{spot}_down"])
    set_gripper(robot, g_open)
    move_to(robot, poses[f"{spot}_up"])


def pick_and_place(robot, poses: dict, src: str, dst: str) -> None:
    print(f"  {src} -> {dst}")
    pick(robot, poses, src)
    place(robot, poses, dst)


def main() -> None:
    poses = load_poses()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    visit = "--visit" in sys.argv
    if visit:
        spots = [s for s in SUPPLY_SPOTS + BUILD_SPOTS if f"{s}_up" in poses]
        need = ["home"] if "home" not in poses else []
    else:
        src = args[0] if len(args) >= 1 else "S1"
        dst = args[1] if len(args) >= 2 else "B1"
        need = missing_poses(poses, [src, dst])
    if need:
        raise SystemExit(f"These poses are not taught yet: {need}\nRun: python teach_poses.py {' '.join(need)}")

    robot = make_follower()
    robot.connect()
    try:
        go_home(robot, poses)
        if visit:
            for s in spots:
                print("  hovering over", s)
                move_to(robot, poses[f"{s}_up"])
                time.sleep(0.5)
        else:
            pick_and_place(robot, poses, src, dst)
        go_home(robot, poses)
        print("Done. The arm goes limp in 2 seconds.")
        time.sleep(2)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    main()
