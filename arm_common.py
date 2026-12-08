"""Shared settings and helpers for the SO-101 color-pattern demo.

Everything that depends on this particular laptop (ports, calibration ids) lives here.
"""
import json
import math
import time
from pathlib import Path

# ---- This laptop's setup (found during calibration) -------------------------------------
FOLLOWER_PORT = "COM6"
FOLLOWER_ID = "team1_follower"
LEADER_PORT = "COM5"
LEADER_ID = "team1_leader"

# ---- Layout -----------------------------------------------------------------------------
SUPPLY_SPOTS = ["S1", "S2", "S3", "S4"]  # where the loose blocks start
BUILD_SPOTS = ["B1", "B2", "B3", "B4"]   # where the arm rebuilds the pattern
ARM_JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
GRIPPER = "gripper"

# ---- Motion tuning ----------------------------------------------------------------------
SPEED_DEG_PER_S = 70.0   # top joint speed for automatic moves; lower = gentler
MIN_MOVE_S = 0.5         # shortest time any move may take
GRIP_TIME_S = 0.7        # how long to wait for the gripper to open/close
GRIP_SQUEEZE = 0.15      # close this fraction past the taught "closed" value, for a firm hold

HERE = Path(__file__).resolve().parent
POSES_FILE = HERE / "poses.json"


def make_follower():
    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig

    return SO101Follower(SO101FollowerConfig(port=FOLLOWER_PORT, id=FOLLOWER_ID))


def make_leader():
    from lerobot.teleoperators.so_leader import SO101Leader, SO101LeaderConfig

    return SO101Leader(SO101LeaderConfig(port=LEADER_PORT, id=LEADER_ID))


def read_joints(robot) -> dict[str, float]:
    """Current joint positions of the follower, by joint name."""
    obs = robot.get_observation()
    return {k.removesuffix(".pos"): float(v) for k, v in obs.items() if k.endswith(".pos")}


def send_joints(robot, joints: dict[str, float]) -> None:
    robot.send_action({f"{name}.pos": float(val) for name, val in joints.items()})


def move_to(robot, target: dict[str, float], seconds: float | None = None, hz: int = 50) -> None:
    """Glide smoothly from where the arm is now to `target` (only the joints named in it)."""
    start = read_joints(robot)
    names = [n for n in target if n in start]
    if not names:
        return
    biggest = max(abs(target[n] - start[n]) for n in names)
    if seconds is None:
        seconds = max(MIN_MOVE_S, biggest / SPEED_DEG_PER_S)
    steps = max(1, int(seconds * hz))
    for i in range(1, steps + 1):
        s = 0.5 - 0.5 * math.cos(math.pi * i / steps)  # ease in, ease out
        send_joints(robot, {n: start[n] + (target[n] - start[n]) * s for n in names})
        time.sleep(1 / hz)
    time.sleep(0.15)  # let it settle


def load_poses() -> dict:
    if not POSES_FILE.exists():
        raise SystemExit(f"No {POSES_FILE.name} yet. Run teach_poses.py first.")
    return json.loads(POSES_FILE.read_text())


def save_poses(poses: dict) -> None:
    POSES_FILE.write_text(json.dumps(poses, indent=2))


def required_pose_names() -> list[str]:
    names = ["home"]
    for spot in SUPPLY_SPOTS + BUILD_SPOTS:
        names += [f"{spot}_up", f"{spot}_down"]
    return names + ["grip_open", "grip_closed"]


def missing_poses(poses: dict, spots: list[str] | None = None) -> list[str]:
    if spots is None:
        wanted = required_pose_names()
    else:
        wanted = ["home", "grip_open", "grip_closed"] + [f"{s}_{h}" for s in spots for h in ("up", "down")]
    return [n for n in wanted if n not in poses]
