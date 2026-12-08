# SO-101 Pattern Copier

**1st place, Bergen Community College Robotics Hack (December 2026), out of 6 teams. Built in 5 hours.**


https://github.com/user-attachments/assets/a7fe0518-97f6-4689-826f-7b6d374335a7


*The arm reading a color pattern and rebuilding it (real speed, 34 s).*

A robot arm that **looks at a row of colored blocks and builds a copy of the pattern**. An overhead webcam reads a 4-block color pattern. The program matches each color to a loose supply block, which can be in any order, and an SO-101 robot arm picks and places the blocks to rebuild the pattern.

---

## Why

Most industrial robot arms are programmed for one narrow, repetitive task. This project keeps the reliability of pre-taught movements but makes the arm **change what it does based on what the camera sees**. The same idea, with more time and training, could sort items by type in a recycling or waste-sorting facility.

## My role

I led the technical build on a team of three:

- **Ran the AI-assisted development.** I directed Claude Code to write the Python, tested every version on the real hardware, and changed the requirements as we learned (for example, making the arm skip a missing color instead of stopping).
- **Calibrated the arms and taught all 19 positions,** guiding a teammate through each adjustment so every grab was clean and precise.
- **Diagnosed the hardware problems:** tracked connection drops down to a USB hub, and fixed a wrist joint that wouldn't follow by measuring its true range of motion and recalibrating from its midpoint.
- **Gave the pitch and live demo** to three judges, including a run where a judge set the blocks in a random order of their choosing.

## How it works

```
   [ P1 ][ P2 ][ P3 ][ P4 ]   ← pattern row: a person sets any color pattern
   [ S1 ][ S2 ][ S3 ][ S4 ]   ← supply row: loose blocks, in any order
   [ B1 ][ B2 ][ B3 ][ B4 ]   ← build row: the arm rebuilds the pattern here
              SO-101 follower arm (clamped to the table)
```

1. **See.** A fixed overhead webcam samples a small patch at each of 8 marked spots (P1–P4, S1–S4). It converts each patch to Lab color space and labels it with the nearest taught color example. A low-saturation patch is read as `empty`.
2. **Decide.** For each pattern cell in order, the program finds an unused supply block of the same color and produces a list of moves (`S2 → B1`, …). If a needed color is missing, that cell is skipped and the reason is printed, and the rest is still built.
3. **Move.** The follower arm replays joint positions that were **taught by demonstration**: a person moves the leader arm by hand to each spot and the position is saved. Moves are smoothly interpolated at 50 Hz.

Before the arm moves, the program shows a labeled snapshot of what the camera saw, prints the plan, and waits for Enter.

![Labeled camera view from a demo run](media/camera-view.jpg)

*The labeled snapshot from a real run. Each white box is a spot the camera samples. The supply row (S1–S4) is in a different order from the pattern (P1–P4), and P2 is empty, so the arm leaves B2 empty in the copy.*

**No machine learning is used.** The design is deliberately scripted and deterministic. In a 5-hour hackathon it was reliable, easy to debug, and fully explainable to the judges. Imitation learning (see [Future work](#future-work)) is the natural next step.

## Hardware

| Item | Detail |
|---|---|
| Arms | SO-101 leader + SO-101 follower ([The Robot Studio / Hugging Face design](https://github.com/TheRobotStudio/SO-ARM100)), 6 Feetech STS3215 servos each |
| Power | Follower 12 V, leader 5 V (separate supplies; USB carries data only) |
| Controller boards | USB serial (WCH CH343), 1,000,000 baud |
| Camera | USB webcam mounted above the table, 640×480 |
| Table | Black tape grid with 3 rows × 4 spots, all within the arm's reach |
| Computer | Windows 11 laptop, CPU only |

## Software

- Python 3.12 (Miniforge conda environment named `lerobot`)
- [Hugging Face LeRobot](https://github.com/huggingface/lerobot) 0.7.1, used for arm communication and calibration
- OpenCV, for camera capture and color conversion
- Tkinter + Pillow, for the live camera view (LeRobot installs the headless OpenCV build, which can't open windows)

## Setup

> ⚠️ This was built for one specific table, camera and laptop. Ports, camera index, taught positions and color examples **must** be redone for your own setup.

1. **Install LeRobot** following the [official guide](https://huggingface.co/docs/lerobot/installation):
   ```powershell
   conda create -y -n lerobot python=3.12
   conda install -y -n lerobot ffmpeg -c conda-forge
   conda activate lerobot
   git clone https://github.com/huggingface/lerobot.git
   cd lerobot
   pip install -e ".[core_scripts,feetech]"
   ```
2. **Find each arm's port** with `lerobot-find-port`, then set `FOLLOWER_PORT`, `LEADER_PORT` and the ids in `arm_common.py`.
3. **Calibrate both arms** (see the [SO-101 guide](https://huggingface.co/docs/lerobot/so101)):
   ```powershell
   lerobot-calibrate --robot.type=so101_follower --robot.port=COM6 --robot.id=team1_follower
   lerobot-calibrate --teleop.type=so101_leader  --teleop.port=COM5 --teleop.id=team1_leader
   ```
4. **Test teleoperation.** The follower should mirror the leader:
   ```powershell
   lerobot-teleoperate --robot.type=so101_follower --robot.port=COM6 --robot.id=team1_follower --teleop.type=so101_leader --teleop.port=COM5 --teleop.id=team1_leader
   ```

## Usage

Run these from this folder with the `lerobot` environment active:

```powershell
python teach_poses.py            # teach 19 positions by moving the leader arm (Enter = save, s = skip, q = quit)
python color_reader.py           # click the 8 spots, then teach color names from real blocks
python test_pick_place.py S1 B1  # move a single block as a test
python main.py --dry             # read the camera and print the plan without moving
python main.py                   # full demo
```

On Windows you can also double-click `Run Demo.bat` or `Show Camera.bat`. Both assume Miniforge is installed in your user profile.

Re-teach individual positions without redoing everything:
```powershell
python teach_poses.py S3_down B1_down
```

## Files

| File | Purpose |
|---|---|
| `arm_common.py` | Ports, ids, motion settings, smooth-move helper |
| `teach_poses.py` | Records positions while the follower mirrors the leader |
| `test_pick_place.py` | Gripper, pick and place functions; single-move test |
| `color_reader.py` | Camera, color classification, live view and teaching UI |
| `main.py` | Full demo: read scene → plan → confirm → execute |
| `poses.json` | Taught arm positions (**example only**, fits our table) |
| `vision.json` | Camera index, spot coordinates, color examples (**example only**) |

## Problems we hit (and fixes)

- **Disconnects and timeouts during calibration.** Both arms were plugged into a USB hub, which made the connection drop now and then. Plugging each arm directly into the laptop fixed the disconnects. Calibration still timed out when the joint sweeps were slow, so we sweep each joint quickly.
- **Wrist wouldn't follow the leader.** LeRobot records only the *middle* of the wrist-roll joint, at the moment you press Enter. Our wrist was resting near an end stop, so that middle was wrong. We measured the wrist's real range (~335°), held it at the true midpoint, and recalibrated.
- **Green read as "unknown".** Every color needs at least one taught example. We added green from the live camera image.
- **Demo stopped when a color was missing.** Version 2 skips that cell, reports it, and builds the rest.

## Limitations

- Blocks must sit on their marks. The arm goes to taught positions and doesn't search for blocks.
- The camera, tape grid and arm base must not move after teaching.
- Big lighting changes can cause misreads.

## Future work

- **Find blocks anywhere** on the table: detect colored regions, map pixels to table coordinates (homography), and compute arm angles with inverse kinematics.
- **Learn instead of program:** record demonstrations with `lerobot-record` and train an imitation-learning policy such as ACT.
- Recognize shapes and real objects, e.g. recyclable vs. compostable items.

## Credits

- Built by Marcin Hejzner with a team of three at the Bergen Community College Robotics Hack.
- Arm control and calibration use [Hugging Face LeRobot](https://github.com/huggingface/lerobot).
- **AI disclosure:** the Python code was written with Claude Code (an AI coding assistant) under my direction: I set the requirements, ran it on the hardware, diagnosed problems and iterated. The organizers allowed and encouraged AI use. Hardware setup, calibration, teaching positions and the pitch were done by hand.

## License

MIT. See [LICENSE](LICENSE).
