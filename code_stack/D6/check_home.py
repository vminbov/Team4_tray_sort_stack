"""지금 로봇 자세를 robot.json에 저장한 홈 포즈와 비교한다. 로봇 상태만 읽고 움직이지 않는다. 아무 파일도 쓰지 않는다.

실행: py -3.11 check_home.py   (code/D6 폴더에서)
판정: 관절 6개가 모두 홈 관절값과 0.5° 안이면 홈 포즈다(robot_io.HOME_TOL_DEG, 3_move_above.py가 쓰는 기준과 같다).
끝단 위치 차이는 참고용이다. 펜던트 TCP 설정을 바꾸면 같은 관절값이라도 끝단 값이 달라진다.
"""

import importlib
import json
from pathlib import Path

import robot_io

home_mod = importlib.import_module("1_save_home")
data = json.loads(Path("robot.json").read_text(encoding="utf-8"))
if not data.get("home_joints_deg"):
    raise SystemExit("robot.json에 홈 포즈가 없습니다.")

pose, joints = home_mod.read_real(data["ip"])
home_j = data["home_joints_deg"]
home_p = data["home_tool_pose"]
now_p = [pose.x_mm, pose.y_mm, pose.z_mm, *pose.rotation_deg]

print("관절   홈(°)      지금(°)    차이(°)")
worst = 0.0
for name, h, n in zip(robot_io.JOINT_NAMES, home_j, joints):
    d = n - h
    worst = max(worst, abs(d))
    print(f"{name:7s}{h:9.3f}  {n:9.3f}  {d:+8.3f}" + ("   <- 0.5° 넘음" if abs(d) > robot_io.HOME_TOL_DEG else ""))

print("\n끝단   홈          지금        차이")
for name, h, n in zip(("X mm", "Y mm", "Z mm", "Rx °", "Ry °", "Rz °"), home_p, now_p):
    print(f"{name:6s}{h:10.2f}  {n:10.2f}  {n - h:+9.2f}")

if worst <= robot_io.HOME_TOL_DEG:
    print(f"\n판정: 홈 포즈입니다 (관절 최대 차이 {worst:.3f}°, 허용 {robot_io.HOME_TOL_DEG}°)")
else:
    print(f"\n판정: 홈 포즈가 아닙니다 (관절 최대 차이 {worst:.3f}°, 허용 {robot_io.HOME_TOL_DEG}°). 펜던트 관절 이동으로 위 홈 관절값에 맞추세요.")
