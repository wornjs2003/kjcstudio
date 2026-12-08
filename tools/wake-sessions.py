#!/usr/bin/env python3
# 우리말 이름: 멈춘 세션 깨우기
"""/clear · 압축 뒤 열린 카드를 든 채 멈춘 세션의 창에 「이어 가십시오」 한 줄을 넣는다 — 세션 밖 맥 주기 작업.

받는 것   logs/idle.log 의 깨우기 줄(tools/hook-session-start.py 가 씀)
하는 것   그 세션 창이 쉬는 중 · 재권님이 보는 창이 아님 · 입력 칸이 빔 · 깨우기 줄 뒤로 기록이 안 늘었을 때만
          herdr 로 WAKE_MARK 로 시작하는 한 줄을 넣는다
남기는 것 logs/wake.log 에 넣음 · 기다림 · 그만둠과 그 까닭 · logs/wake-state.json 에 읽은 자리 · 기다리는 줄 · 마지막으로 돈 시각

세션 안에서 돌지 않는 까닭 — 깨울 쪽이 세션이면 그 세션이 멈췄을 때 아무도 안 깨운다(작업우선순위 자기 /clear).
`KJC_WAKE=send` 일 때만 넣는다 · 그 밖은 넣을 것을 기록에만 적는다(기본 · 시험).
종료 0 돎 · 2 herdr 를 못 읽음.
"""
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WAKE_MARK = "[자동 깨우기"          # 넣는 줄의 머리 — 확인란 훅 · 빈 창 알림 훅이 이것으로 재권님 말씀과 가른다
GIVEUP_MIN = 30                     # 이만큼 못 넣으면 그만둔다(분) — 그 사이 재권님이나 다른 세션이 깨웠을 것
QUIET = ("idle", "done")            # herdr 창 상태 중 「입력을 기다림」 — 턴을 마친 창은 done 으로 뜬다
ALIVE_S = 180                       # 마지막으로 돈 뒤 이만큼 안이면 「돌고 있다」(초) — 빈 창 알림 훅이 깨우기 줄을 넘길지 가른다
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.environ.get("KJC_WAKE_LOGDIR") or os.path.join(os.path.dirname(HERE), "logs")
IDLE_LOG = os.path.join(LOGS, "idle.log")
STATE = os.path.join(LOGS, "wake-state.json")
WAKE_LOG = os.path.join(LOGS, "wake.log")
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (\S+) 새로 시작\((/clear|압축)\) · 열린 카드 (\d+) — 깨워 주십시오.*?(?:\[세션 ([0-9a-f-]+)\])?\s*$")


def is_wake_line(text):
    """idle.log 한 줄(날짜를 뗀 것도)이 깨우기 줄인가 — 빈 창 알림 훅이 같은 셈을 쓴다."""
    return "깨워 주십시오(이어 갈 카드" in text


def alive():
    """주기 작업이 최근에 돌았나 — 상태 파일을 못 읽으면 False."""
    try:
        with open(STATE, encoding="utf-8") as f:
            return time.time() - float(json.load(f).get("ran", 0)) < ALIVE_S
    except Exception:
        return False


def log(msg):
    os.makedirs(LOGS, exist_ok=True)
    with open(WAKE_LOG, "a", encoding="utf-8") as f:
        f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))


def jload(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def jsave(path, v):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False)
    os.replace(tmp, path)


def herdr(args):
    """herdr 명령의 표준 출력 — 못 돌리면 None."""
    try:
        r = subprocess.run(["herdr"] + args, capture_output=True, text=True, timeout=10)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def agents():
    """[(세션 id, 창 id, 상태, 보고 있나)] — 못 읽으면 None."""
    out = herdr(["agent", "list"])
    try:
        rows = json.loads(out)["result"]["agents"]
    except Exception:
        return None
    return [((a.get("agent_session") or {}).get("value") or "", a.get("pane_id") or "",
             a.get("agent_status") or "", bool(a.get("focused"))) for a in rows]


def sid_by_name(name):
    """창 이름 → 세션 id — 이름 셈은 tools/session-addr.py 한 곳. 못 찾으면 빈 글."""
    try:
        spec = importlib.util.spec_from_file_location("session_addr", os.path.join(HERE, "session-addr.py"))
        sa = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sa)
        hits = [sid for sid, (lb, _) in (sa.labels() or {}).items() if lb == name]
    except Exception:
        return ""
    return hits[0] if len(hits) == 1 else ""


def transcript_mtime(sid):
    """세션 기록 파일의 고친 시각 — 두 계정 폴더 어디든 · 못 찾으면 None."""
    hits = glob.glob(os.path.expanduser("~/.claude*/projects/*/%s.jsonl" % sid))
    return max(os.path.getmtime(p) for p in hits) if hits else None


def input_empty(pane):
    """창 입력 칸이 비었나 — True · False · None(못 잼). 입력 줄은 「❯」 로 시작한다."""
    out = herdr(["pane", "read", pane, "--source", "visible", "--lines", "30"])
    if out is None:
        return None
    rows = [l.strip() for l in out.splitlines() if l.strip().startswith("❯")]
    if not rows:
        return None
    return rows[-1] == "❯"


def read_new(state):
    """idle.log 에서 지난번 뒤 새로 붙은 깨우기 줄을 기다리는 목록에 더한다. 처음 돌 때는 끝부터 읽는다(지난 줄로 깨우지 않음)."""
    try:
        size = os.path.getsize(IDLE_LOG)
    except OSError:
        return
    pos = state.get("pos")
    if pos is None or pos > size:
        state["pos"] = size
        return
    with open(IDLE_LOG, "rb") as f:
        f.seek(pos)
        new = f.read().decode("utf-8", "ignore")
    state["pos"] = size
    for l in new.splitlines():
        m = LINE.match(l.strip())
        if not m:
            continue
        at, name, how, n, sid = m.groups()
        state["pending"].append({"at": at, "name": name, "how": how, "cards": int(n), "sid": sid or "", "seen": None})


def message(p):
    return ("%s · %s] %s 뒤 열린 카드 %d 장이 남아 멈춰 있습니다 — 보드에서 이 세션의 열린 카드를 읽고 이어 가십시오"
            "(세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
            % (WAKE_MARK, time.strftime("%H:%M"), p["how"], p["cards"]))


def step(p, panes, send):
    """기다리는 줄 하나를 본다 — 「끝」 이면 목록에서 뺀다 · 「기다림」 이면 남긴다."""
    age_min = (time.time() - time.mktime(time.strptime(p["at"], "%Y-%m-%d %H:%M"))) / 60
    if age_min > GIVEUP_MIN:
        return "끝", "그만둠 — %d분 넘게 못 넣음" % GIVEUP_MIN
    sid = p["sid"] or sid_by_name(p["name"])
    if not sid:
        return "기다림", "세션 id 못 찾음(창 이름으로)"
    hit = [a for a in panes if a[0] == sid or a[0].startswith(sid)]
    if not hit:
        return "끝", "그만둠 — 그 세션 창이 없음(닫혔거나 다시 시작)"
    _, pane, status, focused = hit[0]
    mt = transcript_mtime(hit[0][0])
    if mt is None:
        return "기다림", "기록 파일 못 찾음"
    if p["seen"] is None:
        p["seen"] = mt
    elif mt > p["seen"]:
        return "끝", "그만둠 — 깨우기 줄 뒤로 그 세션이 움직였음"
    if status not in QUIET:
        return "기다림", "창 상태 %s" % status
    if focused:
        return "기다림", "재권님이 보고 계신 창"
    empty = input_empty(pane)
    if empty is not True:
        return "기다림", "입력 칸이 %s" % ("차 있음" if empty is False else "안 읽힘")
    if not send:
        return "끝", "넣을 것(시험 · KJC_WAKE=send 아님) — 창 %s" % pane
    r = herdr(["agent", "prompt", pane, message(p)])
    if r is None:
        return "기다림", "넣기 실패(herdr)"
    return "끝", "넣음 — 창 %s" % pane


def main():
    send = os.environ.get("KJC_WAKE") == "send"
    state = jload(STATE, {})
    state.setdefault("pending", [])
    read_new(state)
    panes = agents()
    if panes is None:
        log("herdr 못 읽음 — 이번 판 건너뜀(기다리는 줄 %d)" % len(state["pending"]))
        state["ran"] = time.time()
        jsave(STATE, state)
        return 2
    keep = []
    for p in state["pending"]:
        kind, why = step(p, panes, send)
        last = p.get("why")
        if kind == "끝" or why != last:
            log("%s %s(%s %s) — %s" % (p["name"], p["how"], p["at"][11:], p["sid"][:8], why))
        p["why"] = why
        if kind == "기다림":
            keep.append(p)
    state["pending"] = keep
    state["ran"] = time.time()
    jsave(STATE, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
