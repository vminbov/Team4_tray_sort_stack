"""지금 로봇 자세에서 손목 카메라가 얼마나 기울었는지 보고, 카메라가 수직(작업대를 똑바로 내려다봄)이 되는 끝단 자세를 계산한다.

로봇 상태만 읽고 움직이지 않는다. 아무 파일도 쓰지 않는다.
실행: py -3.11 find_vertical.py       카메라 광축을 수직으로
      py -3.11 find_vertical.py tcp   TCP(그리퍼 축)를 수직으로 (Rx 180, Ry 0. 홈 포즈 기준)
      (code_stack/D6 폴더에서. robot.json의 ip, eye_in_hand.json을 쓴다)

카메라는 6번 축 앞 링크에 달려 있어서 6번 축이 아니라 4·5번 축(손목 기울기)으로 방향이 바뀐다.
그래서 계산한 자세로 펜던트 직선 이동(MoveL)을 하면 컨트롤러가 관절값을 정하는데, 그때 6번 축도 조금 바뀌어 한 번에 딱 맞지 않을 수 있다.
펜던트로 옮긴 뒤 이 프로그램을 다시 실행해 「카메라 기울기」가 0.3° 이하가 될 때까지 1~3번 되풀이한다.
그때 화면의 「지금 관절값」이 카메라가 수직인 관절값이다.
주의: eye_in_hand.json(손-눈 보정)이 지금 카메라 장착 상태와 맞아야 결과가 맞다. 카메라를 다시 달았다면 대략값으로만 쓴다.
"""

import importlib
import json
import math
import sys
from pathlib import Path

import numpy as np

home_mod = importlib.import_module("1_save_home")  # read_real, pose_matrix를 그대로 쓴다
TILT_OK_DEG = 0.3


def flange_cam(joints) -> np.ndarray:
    """eye_in_hand.json의 T_flange_cam을 지금 6번 축 각도에 맞춰 돌린다(범위 검사 없이. 1_save_home.load_flange_cam과 같은 식)."""
    data = json.loads(Path("eye_in_hand.json").read_text(encoding="utf-8"))
    t = np.array(data["T_flange_cam"], dtype=float)
    sign, ref = data.get("joint6_sign"), data.get("joint6_deg")
    if sign in (1, -1) and isinstance(ref, (int, float)):
        turn = math.radians(-sign * (joints[5] - ref))
        back = np.eye(4)
        back[:2, :2] = [[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]]
        t = back @ t
    return t


def euler_xyz(r: np.ndarray) -> tuple[float, float, float]:
    """R = Rz @ Ry @ Rx 에서 (rx, ry, rz) 도. 펜던트·robot_io와 같은 기준."""
    ry = math.asin(max(-1.0, min(1.0, -r[2, 0])))
    rx = math.atan2(r[2, 1], r[2, 2])
    rz = math.atan2(r[1, 0], r[0, 0])
    return tuple(math.degrees(a) for a in (rx, ry, rz))


def rotation_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """단위 벡터 a를 b로 돌리는 가장 작은 회전 행렬(로드리게스)."""
    v, c = np.cross(a, b), float(np.dot(a, b))
    s = np.linalg.norm(v)
    if s < 1e-9:
        return np.eye(3)
    k = v / s
    kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    ang = math.atan2(s, c)
    return np.eye(3) + math.sin(ang) * kx + (1 - math.cos(ang)) * kx @ kx


def main() -> None:
    robot = json.loads(Path("robot.json").read_text(encoding="utf-8"))
    pose, joints = home_mod.read_real(robot["ip"])
    t_tool = home_mod.pose_matrix(pose)
    t_cam = t_tool @ flange_cam(joints)
    z_cam = t_cam[:3, 2] / np.linalg.norm(t_cam[:3, 2])  # 카메라 광축(보는 방향)의 베이스 성분
    down = np.array([0.0, 0.0, -1.0])
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(z_cam, down))))))

    print("지금 관절값(°):  " + "  ".join(f"J{i + 1} {j:8.3f}" for i, j in enumerate(joints)))
    print(f"지금 끝단 자세:  X {pose.x_mm:.1f}  Y {pose.y_mm:.1f}  Z {pose.z_mm:.1f}  Rx {pose.rotation_deg[0]:.2f}  Ry {pose.rotation_deg[1]:.2f}  Rz {pose.rotation_deg[2]:.2f}")
    print(f"카메라 광축(베이스): ({z_cam[0]:+.3f}, {z_cam[1]:+.3f}, {z_cam[2]:+.3f})  카메라 기울기 {tilt:.2f}°  (0°가 수직)")
    print(f"카메라 위치(베이스): X {t_cam[0, 3]:.1f}  Y {t_cam[1, 3]:.1f}  Z {t_cam[2, 3]:.1f} mm  → 작업대(약 Z −22)까지 약 {t_cam[2, 3] + 22:.0f} mm")

    z_tool = t_tool[:3, 2]
    tool_tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(z_tool, down))))))
    print(f"TCP 축(베이스): ({z_tool[0]:+.3f}, {z_tool[1]:+.3f}, {z_tool[2]:+.3f})  TCP 기울기 {tool_tilt:.2f}°  (0°가 수직)")
    if len(sys.argv) > 1 and sys.argv[1] == "tcp":
        if tool_tilt <= TILT_OK_DEG:
            print(f"\n판정: TCP가 수직입니다(기울기 {tool_tilt:.2f}° ≤ {TILT_OK_DEG}°). 위 「지금 관절값」을 홈 포즈 후보로 쓰면 됩니다. 이때 카메라 기울기는 {tilt:.2f}°입니다.")
            return
        rz = pose.rotation_deg[2]
        print("\nTCP를 수직으로 하려면 끝단 자세를 이렇게 바꿉니다(위치 X, Y, Z와 Rz는 그대로):")
        print(f"  X {pose.x_mm:.1f}  Y {pose.y_mm:.1f}  Z {pose.z_mm:.1f}  Rx 180.00  Ry 0.00  Rz {rz:.2f}")
        print("펜던트에서 이 자세로 직선 이동(MoveL, 저속)한 뒤 python find_vertical.py tcp를 다시 실행하세요.")
        return

    if tilt <= TILT_OK_DEG:
        print(f"\n판정: 카메라가 수직입니다(기울기 {tilt:.2f}° ≤ {TILT_OK_DEG}°). 위 「지금 관절값」을 홈 포즈 후보로 쓰면 됩니다.")
        return
    r_new = rotation_between(z_cam, down) @ t_tool[:3, :3]  # 카메라 광축을 수직으로 돌리는 만큼 끝단도 돌린다(위치는 그대로)
    rx, ry, rz = euler_xyz(r_new)
    print(f"\n카메라를 수직으로 하려면 끝단 자세를 이렇게 바꿉니다(위치 X, Y, Z는 그대로):")
    print(f"  X {pose.x_mm:.1f}  Y {pose.y_mm:.1f}  Z {pose.z_mm:.1f}  Rx {rx:.2f}  Ry {ry:.2f}  Rz {rz:.2f}")
    print("펜던트에서 이 자세로 직선 이동(MoveL, 저속)한 뒤 이 프로그램을 다시 실행하세요. 기울기가 0.3° 이하가 될 때까지 되풀이합니다.")


if __name__ == "__main__":
    main()
