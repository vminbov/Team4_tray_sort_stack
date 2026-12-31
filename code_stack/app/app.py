"""샘플 자동 분류 앱 — 「시작」 한 번으로 작업 영역의 샘플을 모두 클래스별 정리 칸에 옮긴다.

실행: cd code_stack\\app
      py -3.11 app.py real        실제 장비 (카메라, HCR-3A, 그리퍼). 비상정지 버튼 옆에 한 사람
      py -3.11 app.py             시험: 촬영·검출·좌표변환만 실제로 하고, D8은 연습 로봇으로 한 번만 돈다(로봇이 움직이지 않는다)
      브라우저에서 http://127.0.0.1:8770 이 열린다

한 바퀴 (작업 영역이 빌 때까지 반복):
  1 촬영     D5 1_capture_scene.py   홈 포즈에서 찍는다
  2 검출     D5 2_pick_target.py     작업 영역의 샘플 하나를 고른다(정리 칸 EXCLUDE_PX는 뺀다). 없으면 끝
  3 좌표변환 D6 2_to_base.py
  4 집기·놓기 D8 1_pick_place.py real   쌓기 높이(D7 stack.py, 칸 개수는 사진으로 센다)와 놓을 때 벌림도 D8 그대로다
- 물체를 하나 옮길 때마다 다시 찍으므로, 앞 물체를 집다 옆 물체가 밀려도 지금 위치로 간다
- 「정지」는 지금 하는 단계를 끝낸 뒤 멈춘다. 로봇을 바로 세우려면 펜던트 비상정지를 누른다
- 화면 아래 「진행 계획」에 샘플 하나의 14단계를 쓰고, 지금 하는 단계를 칠한다(D8이 PICK_AUTO일 때 내는 @@ 줄로 안다)
- 어느 단계든 실패하면 그 자리에서 멈추고 이유를 화면에 낸다. 4단계에서 멈췄으면 D8 출력대로 펜던트로 정리한 뒤 다시 「시작」
- D5~D8 파일은 고치지 않는다. D8에는 PICK_AUTO=1을 넘겨 시뮬레이션 창과 Enter 확인을 건너뛴다
"""

import json
import re
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # code_stack
D5, D6, D8 = ROOT / "D5", ROOT / "D6", ROOT / "D8"
RESULT_IMAGE = D5 / "captures" / "target.png"  # 2_pick_target.py가 검출 결과를 그린 사진
PORT = 8770
MAX_PICKS = 12  # 정리 칸 4개 × 3단. 이만큼 옮기면 작업 영역에 샘플이 남아도 멈춘다
NO_TARGET = "작업 영역에 옮길 샘플이 없습니다"  # 2_pick_target.py가 목표가 없을 때 내는 말
LOG_LINES = 300
# 12/31: 화면 「진행 계획」의 단계. (D8이 알리는 이름 또는 앱 단계, 화면 이름, 설명)
PLAN = [
    ("shot", "촬영", "홈 포즈에서 작업대를 찍습니다"),
    ("detect", "검출", "작업 영역에서 옮길 샘플을 고릅니다"),
    ("base", "좌표 변환", "사진 속 위치를 로봇 좌표로 바꿉니다"),
    ("check", "경로·집기 전 검사", "세 턱이 내려갈 자리와 경로를 확인합니다"),
    ("open", "그리퍼 벌리기", "샘플 크기에 맞게 벌립니다"),
    ("wp1", "샘플 위로 이동", ""),
    ("wp2", "집는 높이로 내려가기", ""),
    ("grip", "그리퍼 닫기", "샘플을 쥡니다"),
    ("wp3", "들어 올리기", ""),
    ("wp4", "정리 칸 위로 이동", "칸 앞자리를 거쳐 들어갑니다"),
    ("wp5", "놓는 높이로 내려가기", ""),
    ("release", "그리퍼 벌리기", "샘플을 놓습니다"),
    ("wp6", "올라오기", ""),
    ("home", "홈 포즈로 복귀", "칸 앞자리로 빠져나와 돌아옵니다"),
]
PLAN_KEYS = [k for k, _, _ in PLAN]
ZONE_NAME = {"sample_REC_70": "사각 70 칸", "sample_REC_50": "사각 50 칸", "sample_CIR_70": "원형 70 칸", "sample_CIR_50": "원형 50 칸"}

REAL = "real" in sys.argv[1:]


class Runner:
    """자동 반복을 한 스레드에서 돌린다. 화면은 state()만 읽는다."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = False
        self.stop_asked = False
        self.status = "대기"  # 대기 / 실행 중 / 정지 중 / 완료 / 멈춤
        self.step = ""
        self.message = "로봇이 홈 포즈에 있고 비상정지 옆에 사람이 있으면 「시작」을 누르세요."
        self.current = ""
        self.sample_n = 0  # 지금 몇 번째 샘플인가
        self.plan_at = -1  # PLAN에서 지금 하는 단계 번호
        self.plan_failed = False
        self.level = ""  # 쌓기 몇 번째인가(D8 출력)
        self.picks: list[dict] = []
        self.log: list[str] = []
        self.image_t = 0.0

    # ---------- 화면 ----------

    def state(self) -> dict:
        with self.lock:
            return {
                "real": REAL, "running": self.running, "status": self.status, "step": self.step, "message": self.message,
                "current": self.current, "picks": self.picks[-20:], "counts": dict(Counter(p["name"] for p in self.picks if p["ok"])),
                "log": self.log[-80:], "image_t": self.image_t,
                "plan": [{"name": n, "note": d} for _, n, d in PLAN], "plan_at": self.plan_at, "plan_failed": self.plan_failed,
                "sample_n": self.sample_n, "zone": ZONE_NAME.get(self.current, ""), "level": self.level,
            }

    def _say(self, **kw) -> None:
        with self.lock:
            for k, v in kw.items():
                setattr(self, k, v)

    def _add_log(self, line: str) -> None:
        with self.lock:
            self.log.append(line)
            del self.log[:-LOG_LINES]

    # ---------- 시작·정지 ----------

    def start(self) -> str:
        with self.lock:
            if self.running:
                return "이미 실행 중입니다."
            self.running, self.stop_asked, self.status = True, False, "실행 중"
            self.picks, self.log = [], []
        threading.Thread(target=self._loop, daemon=True).start()
        return ""

    def stop(self) -> str:
        with self.lock:
            if not self.running:
                return "실행 중이 아닙니다."
            self.stop_asked, self.status = True, "정지 중"
            self.message = "지금 단계를 끝내고 멈춥니다. 로봇을 바로 세우려면 펜던트 비상정지를 누르세요."
        return ""

    # ---------- 단계 실행 ----------

    def _goto(self, key: str) -> None:
        if key in PLAN_KEYS:
            i = PLAN_KEYS.index(key)
            _, name, note = PLAN[i]
            self._say(plan_at=i, message=f"{self.sample_n}번째 샘플 · {name}" + (f": {note}" if note else ""))

    def _run(self, name: str, folder: Path, args: list[str], auto: bool = False, key: str = "") -> tuple[bool, str]:
        """스크립트 하나를 실행하고 출력을 기록에 붙인다. (성공, 마지막 줄). D8의 '@@이름' 줄은 진행 계획 단계로 쓴다."""
        self._say(step=name)
        if key:
            self._goto(key)
        self._add_log(f"── {name}: {folder.name}\\{' '.join(args)}")
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
        if auto:
            env["PICK_AUTO"] = "1"
        proc = subprocess.Popen(
            [sys.executable, *args], cwd=folder, env=env, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        try:  # 1_capture_scene.py의 카메라 번호·Enter 질문에 답한다(카메라 하나면 0번)
            proc.stdin.write("0\n\n\n\n")
            proc.stdin.close()
        except OSError:
            pass
        last = ""
        for line in proc.stdout:
            line = line.rstrip()
            if line.startswith("@@"):
                self._goto(line[2:].strip())
                continue
            found = re.search(r"(\d+)번째로 놓습니다", line)
            if found:
                self._say(level=f"{found.group(1)}단째")
            if line.strip():
                last = line
                self._add_log(line)
        proc.wait()
        return proc.returncode == 0, last

    def _loop(self) -> None:
        try:
            self._cycle_all()
        except Exception as e:  # 앱 자체 오류. 로봇은 D8이 끝난 상태 그대로다
            self._say(status="멈춤", message=f"앱 오류: {e}")
        finally:
            self._say(running=False, step="")

    def _cycle_all(self) -> None:
        for n in range(1, MAX_PICKS + 1):
            if self.stop_asked:
                self._say(status="멈춤", message=f"「정지」로 멈췄습니다. 옮긴 샘플 {self._done()}개.")
                return
            self._say(message=f"{n}번째 샘플: 촬영합니다.", current="", sample_n=n, plan_failed=False, level="")
            ok, last = self._run("촬영", D5, ["1_capture_scene.py"], key="shot")
            if not ok:
                return self._fail("촬영", last)

            ok, last = self._run("검출", D5, ["2_pick_target.py"], key="detect")
            self._say(image_t=time.time())
            if not ok and NO_TARGET in last:
                self._say(status="완료", message=f"작업 영역에 샘플이 더 없습니다. 옮긴 샘플 {self._done()}개.", plan_at=-1, sample_n=0)
                return
            if not ok:
                return self._fail("검출", last)
            target = json.loads((D5 / "target.json").read_text(encoding="utf-8"))
            name = target.get("name", "?")
            self._say(current=name, message=f"{n}번째 샘플: {name} (한 변 {target.get('side_mm', '?')} mm)을 집으러 갑니다.")

            ok, last = self._run("좌표변환", D6, ["2_to_base.py"], key="base")
            if not ok:
                return self._fail("좌표변환", last)

            start = time.monotonic()
            ok, last = self._run("집기·놓기", D8, ["1_pick_place.py", *(["real"] if REAL else [])], auto=True, key="check")
            pick = {"time": datetime.now().strftime("%H:%M:%S"), "name": name, "ok": ok, "seconds": round(time.monotonic() - start, 1), "note": "" if ok else last}
            with self.lock:
                self.picks.append(pick)
            if not ok:
                return self._fail("집기·놓기", last + " — 펜던트로 로봇과 그리퍼를 정리한 뒤 다시 「시작」")
            self._say(plan_at=len(PLAN))  # 모든 단계 끝
            if not REAL:
                self._say(status="완료", message="시험 모드라 한 바퀴만 돌았습니다(로봇은 움직이지 않았습니다). 실제로 옮기려면 app.py real로 실행하세요.")
                return
        self._say(status="완료", message=f"{MAX_PICKS}개를 옮겨 멈췄습니다(정리 칸 4개 × 3단). 칸을 비운 뒤 다시 「시작」.")

    def _done(self) -> int:
        return sum(p["ok"] for p in self.picks)

    def _fail(self, step: str, last: str) -> None:
        self._say(plan_failed=True, status="멈춤", message=f"{step}에서 멈췄습니다: {last or '이유를 알 수 없습니다. 아래 기록을 보세요.'}")


RUNNER = Runner()

PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>샘플 자동 분류</title>
<style>
:root{--bg:#f4f5f7;--card:#fff;--ink:#1d2330;--sub:#5b6475;--line:#dde1e8;--go:#1f7a4d;--stop:#b3261e;--run:#1a5fb4;--runbg:#e7effb;--done:#1f7a4d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "Malgun Gothic",system-ui,sans-serif}
header{display:flex;align-items:center;gap:16px;padding:14px 20px;background:var(--card);border-bottom:1px solid var(--line)}
h1{font-size:19px;margin:0}.mode{font-size:13px;padding:2px 10px;border-radius:99px;background:#fdecea;color:var(--stop)}
.mode.test{background:#e8eefb;color:var(--run)}
main{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:16px;padding:16px 20px;max-width:1400px;margin:auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
#shot{display:block;width:100%;aspect-ratio:5/4;border-radius:6px;background:#222;object-fit:contain}
.status{font-size:22px;font-weight:700}.status.run{color:var(--run)}.status.done{color:var(--go)}.status.fail{color:var(--stop)}
.msg{color:var(--sub);margin:6px 0 12px}
.btns{display:flex;gap:10px}button{flex:1;font:inherit;font-size:17px;font-weight:700;padding:14px;border:0;border-radius:8px;color:#fff;cursor:pointer}
#start{background:var(--go)}#stop{background:var(--stop)}button:disabled{opacity:.35;cursor:default}
h2{font-size:14px;margin:16px 0 6px;color:var(--sub)}
table{width:100%;border-collapse:collapse;font-size:14px}td{padding:4px 2px;border-bottom:1px solid var(--line)}td.n{text-align:right;font-variant-numeric:tabular-nums}
.bad{color:var(--stop)}.hint{font-size:13px;color:var(--sub);margin-top:10px}
.plan{grid-column:1/-1}
.planhead{display:flex;flex-wrap:wrap;align-items:baseline;gap:10px;margin-bottom:12px}
.planhead b{font-size:18px}.tag{font-size:13px;padding:2px 10px;border-radius:99px;background:#eef0f4;color:var(--sub)}
.groups{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.group h3{margin:0 0 6px;font-size:13px;color:var(--sub);font-weight:700}
.step{display:flex;gap:10px;align-items:flex-start;padding:8px 10px;border-radius:8px;border:1px solid transparent;margin-bottom:4px;color:var(--sub)}
.step .ic{flex:none;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-size:12px;font-weight:700;background:#eef0f4;color:var(--sub)}
.step .t{font-weight:700}.step .d{font-size:12.5px}
.step.done{color:var(--ink)}.step.done .ic{background:var(--done);color:#fff}
.step.now{background:var(--runbg);border-color:var(--run);color:var(--ink)}.step.now .ic{background:var(--run);color:#fff;animation:pulse 1.2s infinite}
.step.fail{background:#fdecea;border-color:var(--stop);color:var(--ink)}.step.fail .ic{background:var(--stop);color:#fff}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(26,95,180,.5)}50%{box-shadow:0 0 0 6px rgba(26,95,180,0)}}
details{margin-top:12px}summary{cursor:pointer;color:var(--sub);font-size:13px}
pre{margin:8px 0 0;max-height:240px;overflow:auto;font:12px/1.45 Consolas,monospace;background:#11151c;color:#cfd6e2;padding:10px;border-radius:6px;white-space:pre-wrap}
@media (max-width:900px){main{grid-template-columns:1fr}.groups{grid-template-columns:1fr}}
</style></head><body>
<header><h1>샘플 자동 분류</h1><span id="mode" class="mode"></span></header>
<main>
<section class="card"><img id="shot" alt="검출 결과"></section>
<aside>
<div class="card">
<div id="status" class="status">대기</div><div id="msg" class="msg"></div>
<div class="btns"><button id="start">시작</button><button id="stop">정지</button></div>
<div class="hint">「정지」는 지금 단계를 끝내고 멈춥니다. 바로 세우려면 펜던트 비상정지.</div>
</div>
<div class="card" style="margin-top:16px">
<h2 style="margin-top:0">클래스별로 옮긴 개수</h2><table id="counts"></table>
<h2>옮긴 순서</h2><table id="picks"></table>
</div>
</aside>
<section class="card plan">
<div class="planhead"><b id="ptitle">진행 계획</b><span id="pclass" class="tag" hidden></span><span id="pzone" class="tag" hidden></span><span id="plevel" class="tag" hidden></span></div>
<div class="groups" id="groups"></div>
<details><summary>자세한 실행 기록</summary><pre id="log"></pre></details>
</section>
</main>
<script>
const CLASSES=["sample_REC_70","sample_REC_50","sample_CIR_70","sample_CIR_50"];
const GROUPS=[["보기",0,4],["집기",4,9],["놓기",9,14]];
const $=id=>document.getElementById(id);let shotT=-1;
async function post(p){const r=await fetch(p,{method:"POST"});const j=await r.json();if(j.error)alert(j.error);tick();}
$("start").onclick=()=>{if(confirm("로봇이 홈 포즈에 있고 비상정지 옆에 사람이 있습니까?"))post("/api/start")};
$("stop").onclick=()=>post("/api/stop");
const esc=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
function tagShow(id,text){$(id).hidden=!text;$(id).textContent=text||"";}
function drawPlan(s){
 const at=s.plan_at;
 $("groups").innerHTML=GROUPS.map(([g,a,b])=>`<div class="group"><h3>${g}</h3>`+s.plan.slice(a,b).map((p,j)=>{
  const i=a+j;let c="",ic=i+1;
  if(at>=0&&i<at){c="done";ic="✓"}else if(i===at){c=s.plan_failed?"fail":"now";ic=s.plan_failed?"✕":i+1}
  return `<div class="step ${c}"><span class="ic">${ic}</span><span><div class="t">${esc(p.name)}</div>${p.note?`<div class="d">${esc(p.note)}</div>`:""}</span></div>`}).join("")+"</div>").join("");
 $("ptitle").textContent=s.sample_n?`${s.sample_n}번째 샘플`:(s.status==="완료"?"모두 끝났습니다":"진행 계획");
 tagShow("pclass",s.current);tagShow("pzone",s.zone?"→ "+s.zone:"");tagShow("plevel",s.level);
}
async function tick(){
 let s;try{s=await (await fetch("/api/state")).json()}catch(e){$("msg").textContent="앱과 연결이 끊겼습니다. 터미널을 확인하세요.";return}
 $("mode").textContent=s.real?"실제 장비":"시험 (로봇 안 움직임)";$("mode").className="mode"+(s.real?"":" test");
 $("status").textContent=s.status;$("status").className="status "+({"실행 중":"run","정지 중":"run","완료":"done","멈춤":"fail"}[s.status]||"");
 $("msg").textContent=s.message;$("start").disabled=s.running;$("stop").disabled=!s.running;
 if(s.image_t!==shotT){shotT=s.image_t;$("shot").src="/api/image?t="+s.image_t;}
 $("counts").innerHTML=CLASSES.map(c=>`<tr><td>${c}</td><td class="n">${s.counts[c]||0}</td></tr>`).join("");
 $("picks").innerHTML=s.picks.slice().reverse().map(p=>`<tr><td>${p.time}</td><td>${esc(p.name)}</td><td class="n ${p.ok?"":"bad"}">${p.ok?p.seconds+" s":"실패"}</td></tr>`).join("")||"<tr><td>아직 없음</td></tr>";
 drawPlan(s);
 const box=$("log"),end=box.scrollTop+box.clientHeight>=box.scrollHeight-20;box.textContent=s.log.join("\\n");if(end)box.scrollTop=box.scrollHeight;
}
setInterval(tick,700);tick();
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # 요청마다 찍는 줄은 끈다
        pass

    def _json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/":
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/state":
            self._json(RUNNER.state())
        elif path == "/api/image":
            if not RESULT_IMAGE.exists():
                self.send_error(404)
                return
            body = RESULT_IMAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):  # 다른 사이트가 로봇을 움직이지 못하게
            self._json({"error": "허용되지 않은 요청입니다."}, 403)
            return
        path = self.path.split("?")[0]
        if path == "/api/start":
            self._json({"error": RUNNER.start()})
        elif path == "/api/stop":
            self._json({"error": RUNNER.stop()})
        else:
            self.send_error(404)


def main() -> None:
    for need in (D5 / "1_capture_scene.py", D5 / "2_pick_target.py", D6 / "2_to_base.py", D8 / "1_pick_place.py"):
        if not need.exists():
            raise SystemExit(f"{need}가 없습니다. app 폴더를 code_stack 안에 두세요.")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}"
    print(f"{'실제 장비' if REAL else '시험(로봇 안 움직임)'} 모드. 브라우저에서 {url} 을 엽니다. 끝내려면 이 창에서 Ctrl+C")
    if "--no-browser" not in sys.argv:
        import webbrowser
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("앱을 끝냅니다.")


if __name__ == "__main__":
    main()
