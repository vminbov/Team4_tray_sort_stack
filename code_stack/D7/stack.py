"""D7 확장 — 크기별 정리 자리에 샘플을 쌓는다. 지금 몇 개 쌓였는지를 stack_count.json에 기록한다.

place.json의 by_class 자리에 아래 두 값을 넣으면 그 자리는 쌓는 자리가 된다. 없으면 지금처럼 같은 높이에 놓는다.
    "stack_step_mm": 30.0   샘플 하나를 더 올릴 때 높아지는 높이(mm). 몸통 30 mm (받침 5 mm는 아래 샘플 안에 들어간다)
    "stack_max": 3          그 자리에 쌓을 최대 개수
z_mm는 정리 자리(십자선)에 샘플 하나만 두고 python 1_save_place.py class로 저장한 윗면 Z다.
n개가 쌓여 있으면 다음 샘플은 윗면 Z = z_mm + n × stack_step_mm에 놓는다.

실행: python stack.py          자리마다 쌓인 개수를 보여 준다
      python stack.py reset    모두 0으로 (정리 구역을 손으로 비운 뒤)
      python stack.py reset 1_cont70   그 자리만 0으로
"""

import json
import sys
from pathlib import Path

STACK_PATH = Path(__file__).with_name("stack_count.json")
PLACE_PATH = Path(__file__).with_name("place.json")


def load_counts() -> dict[str, int]:
    if not STACK_PATH.exists():
        return {}
    data = json.loads(STACK_PATH.read_text(encoding="utf-8"))
    return {str(k): int(v) for k, v in data.items()}


def save_counts(counts: dict[str, int]) -> None:
    STACK_PATH.write_text(json.dumps(counts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


FIRST_MM = 35.0  # 12/31: 샘플 1개 높이. 칸에서 잰 높이 h로 개수를 센다: h < FIRST_MM/2면 0개, 아니면 1 + round((h − FIRST_MM) / stack_step_mm)
MEASURE_R_MM = 15.0  # 칸 가운데에서 이 반지름 안의 점으로 높이를 잰다(샘플 안쪽 바닥이 아니라 테두리가 섞이게 조금 넓게)


def measured_count(spot: dict) -> tuple[int, float] | None:
    """12/31: 방금 찍은 D5 장면 depth로 정리 칸에 지금 몇 개가 쌓였는지 센다. (개수, 잰 높이 mm). 잴 수 없으면 None.

    칸 가운데(x_mm, y_mm) 둘레 점들의 베이스 Z 중 높은 쪽(97%)을 쓴다. 샘플은 위가 열린 용기라 가운데는 안쪽 바닥이 보이기 때문이다."""
    import cv2
    import numpy as np

    root = Path(__file__).resolve().parent.parent
    try:
        target = json.loads((root / "D5" / "target.json").read_text(encoding="utf-8"))
        k = json.loads((root / "D6" / "intrinsics.json").read_text(encoding="utf-8"))
        t = np.array(json.loads((root / "D6" / "T_base_cam.json").read_text(encoding="utf-8"))["T_base_cam"], dtype=float)
        table = float(json.loads((root / "D6" / "base_target.json").read_text(encoding="utf-8"))["table_z_mm"])
        depth = cv2.imread(str(root / "D5" / target["depth"]), cv2.IMREAD_UNCHANGED)
    except (OSError, KeyError, ValueError):
        return None
    if depth is None:
        return None
    r_mm = MEASURE_R_MM + 30.0  # 테두리까지 들어오게 칸 가운데에서 45 mm 안을 본다
    center = np.linalg.inv(t) @ np.array([spot["x_mm"], spot["y_mm"], table, 1.0])
    u0, v0 = k["fx"] * center[0] / center[2] + k["cx"], k["fy"] * center[1] / center[2] + k["cy"]
    half = int(r_mm * k["fx"] / center[2]) + 2
    h, w = depth.shape[:2]
    us, vs = np.meshgrid(np.arange(max(0, int(u0) - half), min(w, int(u0) + half)), np.arange(max(0, int(v0) - half), min(h, int(v0) + half)))
    z = depth[vs, us].astype(float)
    ok = np.isfinite(z) & (z > 0)
    if ok.sum() < 50:
        return None
    us, vs, z = us[ok], vs[ok], z[ok]
    cam = np.stack([(us - k["cx"]) * z / k["fx"], (vs - k["cy"]) * z / k["fy"], z, np.ones_like(z)])
    base = (t @ cam)[:3]
    near = np.hypot(base[0] - spot["x_mm"], base[1] - spot["y_mm"]) <= r_mm
    if near.sum() < 50:
        return None
    height = float(np.percentile(base[2][near], 97)) - table
    if height < FIRST_MM / 2:
        return 0, height
    return 1 + max(0, round((height - FIRST_MM) / float(spot.get("stack_step_mm", 30.0)))), height


def is_stack(spot: dict) -> bool:
    return "stack_step_mm" in spot and "stack_max" in spot


def stacked_spot(spot: dict, name: str) -> tuple[dict, int]:
    """쌓는 자리면 지금 개수 n만큼 윗면 Z를 올린 자리와 n을 돌려준다. 가득 찼으면 멈춘다. 쌓는 자리가 아니면 (spot, 0)."""
    if not is_stack(spot):
        return spot, 0
    n, n_max = load_counts().get(name, 0), int(spot["stack_max"])
    seen = measured_count(spot)  # 12/31: 사진으로 센 개수를 기록보다 먼저 쓴다(손으로 칸을 비우거나 채워도 맞게)
    if seen is not None:
        if seen[0] != n:
            print(f"쌓기: 사진으로 센 '{name}' 칸 개수 {seen[0]}개(높이 {seen[1]:.0f} mm)가 기록 {n}개와 달라 사진 값을 씁니다.")
            counts = load_counts()
            counts[name] = seen[0]
            save_counts(counts)
        n = seen[0]
    else:
        print(f"쌓기: '{name}' 칸 높이를 사진으로 재지 못해 기록 {n}개를 씁니다.")
    if n >= n_max:
        raise SystemExit(f"'{name}' 정리 자리가 가득 찼습니다({n}/{n_max}개). 정리 구역을 비우고 D7에서 python stack.py reset {name}을 실행하세요.")
    top = float(spot["z_mm"]) + n * float(spot["stack_step_mm"])
    print(f"쌓기: '{name}' 자리에 {n}개가 있어 {n + 1}번째로 놓습니다. 놓을 곳 윗면 Z {spot['z_mm']:.1f} → {top:.1f} mm (최대 {n_max}개)")
    return {**spot, "z_mm": top}, n


def add_one(name: str) -> int:
    counts = load_counts()
    counts[name] = counts.get(name, 0) + 1
    save_counts(counts)
    return counts[name]


def reset(name: str | None = None) -> None:
    counts = load_counts()
    if name is None:
        counts = {k: 0 for k in counts}
    else:
        counts[name] = 0
    save_counts(counts)


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "reset":
        reset(args[1] if len(args) > 1 else None)
        print("초기화했습니다.")
    place = json.loads(PLACE_PATH.read_text(encoding="utf-8")) if PLACE_PATH.exists() else {}
    counts = load_counts()
    for name, spot in (place.get("by_class") or {}).items():
        if is_stack(spot):
            print(f"{name}: {counts.get(name, 0)}/{spot['stack_max']}개  (윗면 Z {spot['z_mm']} + {spot['stack_step_mm']} mm씩)")
        else:
            print(f"{name}: 쌓지 않는 자리")


if __name__ == "__main__":
    main()
