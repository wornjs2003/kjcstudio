#!/usr/bin/env python3
# 우리말 이름: 매일 점검 알림 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""매일 점검 요약을 알림 한 통으로 — 처음엔 날마다 · 이어서 스무 번 제대로 보내진 뒤엔 비정상인 날만.

룰북 일하는 방식 「매일 점검 알림 — 처음엔 날마다 · 스무 번 제대로 간 뒤엔 비정상만」 의 도구 몫.

    python3 tools/sweep-notify.py            오늘 요약으로 보낼지 가르고 보냄(스위치가 켜져야 보냄)
    python3 tools/sweep-notify.py --dry      가르기만 · 보낼 글을 찍음(보내지 않음 · 셈 안 바꿈)
    python3 tools/sweep-notify.py --state    지금 셈(이어서 보낸 수 · 넘어갔나)
    python3 tools/sweep-notify.py --reset    셈을 처음부터(재권님 「안 왔다」 하실 때)

- 보내기는 텔레그램을 직접 부르지 않고 8765 의 주소 한 곳(SEND_PATH)에 청한다 — 서버 안에서 보내는 쪽인가 문턱 · 조용한 시간 · 보낸 글 기록을 거친다
  그 주소는 서버 일 카드가 만든다 — 없으면 「안 보냄 — 주소 없음」 으로 기록하고 셈을 처음부터(이어서가 깨짐)
- 스위치 ON — 새 스위치는 기본 꺼짐 · 켜기는 재권님 지시(룰 5번) · 시험은 KJC_SWEEP_NOTIFY=on
- 기록 logs/sweep-notify.log(한 줄씩) · 셈 logs/sweep-notify.json
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOG = os.path.join(ROOT, "logs", "sweep-notify.log")
STATE = os.path.join(ROOT, "logs", "sweep-notify.json")
SEND_URL = (os.environ.get("KJC_SWEEP_URL") or "http://127.0.0.1:8765").rstrip("/")   # 보내기를 청할 서버(보드 주소와 따로)
FAIL_LOG = os.path.join(ROOT, "logs", "sweep-notify-fail.log")   # 보내기 실패 — 작업우선순위 읽기 훅이 넣음(알림으로 못 알리는 날)
SEND_PATH = "/api/sweep/notify"   # 서버 일 카드가 만들 주소 — 아직 없음
STABLE_N = 20                     # 이어서 제대로 보내진 수 — 넘으면 비정상만(재권님 「20번 정상동작하면」)
HEAD = "[점검]"
ON = os.environ.get("KJC_SWEEP_NOTIFY") == "on"   # 기본 꺼짐 — 켜기는 재권님 지시


def summary():
    """오늘 매일 점검 요약 한 줄 — 매일 점검 도구 --summary 한 곳. 못 얻으면 None."""
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, "daily-sweep.py"), "--summary"], capture_output=True, text=True, timeout=60)
        out = r.stdout.strip()
        return out or None
    except (OSError, subprocess.SubprocessError):
        return None


def pairs_today():
    """오늘 훅 쌍 결과(tools/hook-pairs.py 가 쓴 logs/hook-pairs.json) — 오늘 것이 아니거나 못 읽으면 None(「못 잼」)."""
    try:
        with open(os.path.join(ROOT, "logs", "hook-pairs.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if str(d.get("at", "")).startswith(time.strftime("%Y-%m-%d")) else None


def dead_today():
    """오늘 훅 고장 줄 수 — 훅 고장 감싸개 기록(logs/hook-dead.log) 한 곳. 못 읽으면 0(기록 파일이 없으면 고장 없음)."""
    p = os.path.join(ROOT, "logs", "hook-dead.log")
    try:
        with open(p, encoding="utf-8") as f:
            return sum(1 for l in f if l.startswith(time.strftime("%Y-%m-%d")))
    except OSError:
        return 0


def abnormal(line):
    """요약이 비정상인가 — 돌려줌: 까닭 목록(빈 목록이면 정상). 요약이 없으면 「점검이 안 돈 날」."""
    if not line:
        return ["점검이 안 돈 날(요약 없음)"]
    why = []
    today = time.strftime("%Y-%m-%d")
    if today not in line:
        why.append("오늘 요약 아님 — 점검이 안 돈 날")
    import re
    # 걸림이 하나라도 있으면 비정상 — 안정화 될 때까지(재권님 「안정화 될때까지 가 로한다」 12-10 16:27 · 장부 답 107) · 「재권님 손」 만으로 좁히는 때는 재권님 말씀
    g = re.search(r"걸림 (\d+)", line)
    if g and int(g.group(1)) > 0:
        why.append("걸림 %s" % g.group(1))
    m = re.search(r"못 잼 (\d+)", line)
    if m and int(m.group(1)) > 0:
        why.append("못 잼 %s" % m.group(1))
    n = dead_today()
    if n:
        why.append("훅 고장 기록 %d" % n)
    pr = pairs_today()
    if pr is None:
        why.append("훅 쌍 못 잼(오늘 결과 없음)")
    elif pr.get("dead") or pr.get("off"):
        why.append("훅 %d 가운데 죽음 %d · 어긋남 %d" % (pr.get("hooks", 0), len(pr.get("dead") or []), pr.get("off", 0)))
    if "보드 못 봄" in line:
        why.append("보드 못 봄")
    return why


def load():
    try:
        with open(STATE, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(STATE + ".tmp", STATE)


def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M"), msg))


def send(text):
    """8765 주소에 한 통 청함 — 돌려줌: (보냄인가, 까닭)."""
    req = urllib.request.Request(SEND_URL + SEND_PATH, data=json.dumps({"text": text}, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = json.loads(r.read().decode("utf-8") or "{}")
            return bool(body.get("sent")), body.get("why") or ""
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False, "주소 없음"
        try:                          # 서버는 막을 때도 본문에 {"sent":false,"why"} 를 줌(개발1 54063b4)
            why = json.loads(e.read().decode("utf-8") or "{}").get("why")
        except (OSError, ValueError):
            why = None
        return False, "HTTP %d%s" % (e.code, " · " + why if why else "")
    except (OSError, ValueError) as e:
        return False, type(e).__name__


def fail_note(msg):
    """보내기 실패 한 줄 — 작업우선순위 읽기 훅이 넣는 기록에."""
    try:
        with open(FAIL_LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M"), msg))
    except OSError:
        pass


def decide(state, why):
    """보낼까 · 무슨 글 — 돌려줌: (보낼 글 또는 None, 넘어가기 글인가)."""
    stable = state.get("stable")
    if stable and not why:
        return None, False          # 넘어간 뒤 정상인 날은 안 보냄(현황판 한 줄)
    head = "%s %s" % (HEAD, "비정상 — " + " · ".join(why) if why else "정상")
    return head, False


def main(argv):
    if len(argv) > 1 or (argv and argv[0] not in ("--state", "--dry", "--reset")):
        print(__doc__)
        return 2
    if argv and argv[0] == "--reset":
        d = load()
        d.update(run=0, stable=False)
        save(d)
        log("셈 처음부터 — 손(재권님 「안 왔다」)")
        print("셈 처음부터 — 다시 날마다 알립니다")
        return 0
    if argv and argv[0] == "--state":
        d = load()
        print("이어서 보낸 수 %d / %d · %s" % (d.get("run", 0), STABLE_N, "넘어감(비정상만)" if d.get("stable") else "처음(날마다)"))
        return 0
    dry = bool(argv and argv[0] == "--dry")
    line = summary()
    why = abnormal(line)
    state = load()
    text, _ = decide(state, why)
    if text is None:
        if not dry:
            log("정상 — 안 보냄(넘어간 뒤 · 현황판 한 줄 자리)")
        print("안 보냄 — 넘어간 뒤 정상인 날(현황판 한 줄)")
        return 0
    body = text + ("\n" + line if line else "")
    if dry or not ON:
        print(("보낼 글(--dry)" if dry else "안 보냄 — 스위치 꺼짐(켜기는 재권님 지시)") + "\n" + body)
        return 0
    ok, reason = send(body)
    if ok:
        state["run"] = state.get("run", 0) + 1
        log("보냄 · 이어서 %d" % state["run"])
        if not state.get("stable") and state["run"] >= STABLE_N:
            ok2, why2 = send("%s 이어서 %d 번 제대로 보내졌습니다 — 이제 비정상인 날만 알립니다" % (HEAD, STABLE_N))
            if ok2:
                state["stable"] = True
                log("넘어감 — 비정상만")
            else:                     # 넘어가기 글만 못 감 — 다음 날 다시 보냄(셈은 그대로) · 실패는 남김
                log("넘어가기 글 안 보냄 — %s · 다음 날 다시" % why2)
                fail_note("넘어가기 글 보내기 실패 — %s" % why2)
    else:
        state["run"] = 0              # 이어서가 깨짐 — 셈을 처음부터
        log("안 보냄 — %s · 셈 처음부터" % reason)
        fail_note("매일 점검 알림 보내기 실패 — %s" % reason)
        print("안 보냄 — %s(보내기 실패한 날은 현황판 · 작업우선순위 보고 길)" % reason)
    save(state)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
