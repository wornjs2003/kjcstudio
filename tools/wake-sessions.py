#!/usr/bin/env python3
# 우리말 이름: 멈춘 세션 깨우기
"""/clear · 압축 뒤 열린 카드를 든 채 멈춘 세션의 창에 「이어 가십시오」 한 줄을 넣는다 — 세션 밖 맥 주기 작업.

받는 것   logs/idle.log 의 깨우기 줄(tools/hook-session-start.py 가 씀)
하는 것   그 세션 창이 쉬는 중 · 재권님이 보는 창이 아님 · 입력 칸이 빔 · 깨우기 줄 뒤로 세션이 안 움직였을 때만(기록의 말 · 답 줄 시각)
          herdr 로 WAKE_MARK 로 시작하는 한 줄을 넣는다
남기는 것 logs/wake.log 에 넣음 · 기다림 · 그만둠과 그 까닭 · logs/wake-state.json 에 읽은 자리 · 기다리는 줄 · 마지막으로 돈 시각
덧 일(KJC_WAKE=send 일 때만) — 1분마다 기록기 한 줄(logs/load/<날짜>.log · 부하 · 스왑 · 처리 장치 큰 셋) · 07:10 뒤 그날 한 번 매일 점검 → 점검 알림을 띄움
          · 04:30 뒤 그날 한 번 새벽 정리(tools/headless-sweep.py — 주인 없이 남은 헤드리스 크롬 닫기) → 시안 자리 날마다 사본(tools/mockup-keep.py --backup)
          (새 주기 작업 등록 없이 이 바퀴에 얹음)

세션 안에서 돌지 않는 까닭 — 깨울 쪽이 세션이면 그 세션이 멈췄을 때 아무도 안 깨운다(작업우선순위 자기 /clear).
`KJC_WAKE=send` 일 때만 넣는다 · 그 밖은 넣을 것을 기록에만 적는다(기본 · 시험).
종료 0 돎 · 2 herdr 를 못 읽음.

    python3 tools/wake-sessions.py --now <세션 id>   시작 훅이 /clear 때 띄운다 — NOW_STEP 초 뒤부터 그 세션 줄만 본다(NOW_S 초까지)

/clear 는 보고 있는 창이어도 넣는다 — 손으로 친 /clear 는 늘 보고 있는 창이라 「보는 창 건너뜀」 에 늘 걸린다.
입력 칸이 차 있으면(치는 중) 넣지 않는 것은 그대로다.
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


WAKE_MARK = "[자동 깨우기"          # 넣는 줄의 머리 — 확인란 훅 · 빈 창 알림 훅이 이것으로 재권님 말씀과 가른다
GIVEUP_MIN = 30                     # 이만큼 못 넣으면 그만둔다(분) — 그 사이 재권님이나 다른 세션이 깨웠을 것
QUIET = ("idle", "done")            # herdr 창 상태 중 「입력을 기다림」 — 턴을 마친 창은 done 으로 뜬다
NOW_S = 30                          # --now 가 그 세션 줄을 보는 길이(초) — 지나면 1분 주기 작업에 맡긴다
NOW_STEP = 2                        # --now 가 처음 기다림 · 다시 보는 간격(초)
TODAY_EVERY_MIN = 15                # 오늘 우선 표가 있으면 이 간격으로 작업우선순위를 깨워 상시 체크(분) — 짐작 값 · 재권님께 다음에 여쭘(룰북 일하는 방식 「오늘 우선」)
TODAY_WHO = seat_names.seat_who("총관리", ("작업우선순위",))   # 담당 파일 못 읽으면 옛 이름
CARDLESS = seat_names.seat_all("참모", ("토론",))   # 카드 줄을 작업우선순위가 대신 쓰는 대화 자리 — 깨우기는 다른 세션과 같고 글만 다름 · 담당 파일 못 읽으면 옛 이름
ALIVE_S = 180                       # 마지막으로 돈 뒤 이만큼 안이면 「돌고 있다」(초) — 빈 창 알림 훅이 깨우기 줄을 넘길지 가른다
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.environ.get("KJC_WAKE_LOGDIR") or os.path.join(os.path.dirname(HERE), "logs")
IDLE_LOG = os.path.join(LOGS, "idle.log")
STATE = os.path.join(LOGS, "wake-state.json")
WAKE_LOG = os.path.join(LOGS, "wake.log")
LOCK = os.path.join(LOGS, "wake.lock")   # 1분 주기 작업과 --now 가 상태 파일을 함께 쓰지 않게
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
DIM = re.compile(r"\x1b\[(?:[0-9]+;)*2(?:;[0-9]+)*m.*?(?:\x1b\[(?:0|22)?m|$)")   # 흐린 글 한 토막 — 끝 표시(0m · 22m · m)까지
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


ACTIVE_TYPES = ("user", "assistant")   # 세션이 정말 움직인 기록 줄 — 시각 없는 내부 기록 · 훅 첨부 줄은 움직임이 아니다
TAIL_BYTES = 1 << 20                    # 마지막 움직임을 찾으려고 기록 끝에서 읽는 양


def _stamp(ts):
    """기록 줄 시각(UTC ISO 꼴) → 초 · 못 읽으면 None."""
    import calendar
    try:
        return calendar.timegm(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")) + float("0" + ts[19:23].rstrip("Z"))
    except (TypeError, ValueError):
        return None


def last_activity(sid):
    """세션이 마지막으로 정말 움직인 시각(말 · 답 · 도구 결과 줄) — 두 계정 폴더 어디든 · 못 찾으면 None.
    파일 고친 시각은 쓰지 않는다 — 쉬는 창에도 시각 없는 내부 기록 줄이 붙어 「움직였음」 으로 잘못 읽힌다."""
    best = None
    for p in glob.glob(os.path.expanduser("~/.claude*/projects/*/%s.jsonl" % sid)):
        try:
            with open(p, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - TAIL_BYTES))
                lines = f.read().splitlines()
        except OSError:
            continue
        for raw in reversed(lines):
            try:
                r = json.loads(raw.decode("utf-8", "ignore"))
            except ValueError:
                continue
            if r.get("type") in ACTIVE_TYPES and not r.get("isSidechain"):
                t = _stamp(r.get("timestamp"))
                if t is not None:
                    best = t if best is None else max(best, t)
                    break
    return best


def input_empty(pane):
    """창 입력 칸이 비었나 — True · False · None(못 잼). 입력 줄은 「❯」 로 시작한다."""
    out = herdr(["pane", "read", pane, "--source", "visible", "--lines", "30", "--format", "ansi"])
    if out is None:
        return None
    rows = []
    for l in out.splitlines():
        l = DIM.sub("", l)                  # 흐린 글(입력 칸의 추천 문구)은 친 글이 아니다
        l = ANSI.sub("", l).strip()
        if l.startswith("❯"):
            rows.append(l)
    if not rows:
        return None
    return rows[-1] == "❯"


def idle_logs():
    """깨우기 줄이 적힐 수 있는 기록 — 개발 폴더 것 + 작업 폴더마다(옛 시작 훅은 자기 폴더 logs/ 에 적는다). 폴더 목록은 git 이 센다."""
    out = [IDLE_LOG]
    lst = subprocess.run(["git", "-C", os.path.dirname(HERE), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, timeout=5).stdout if not os.environ.get("KJC_WAKE_LOGDIR") else ""
    for l in lst.splitlines():
        if l.startswith("worktree "):
            p = os.path.join(l[len("worktree "):], "logs", "idle.log")
            if p not in out and os.path.exists(p):
                out.append(p)
    return out


def read_new(state):
    """기록마다 지난번 뒤 새로 붙은 깨우기 줄을 기다리는 목록에 더한다. 처음 보는 기록은 끝부터 읽는다(지난 줄로 깨우지 않음)."""
    pos = state.get("pos")
    if not isinstance(pos, dict):
        state["pos"] = pos = {IDLE_LOG: pos} if isinstance(pos, int) else {}
    try:
        paths = idle_logs()
    except Exception:
        paths = [IDLE_LOG]
    for path in paths:
        read_one(state, pos, path)


def read_one(state, pos, path):
    try:
        size = os.path.getsize(path)
    except OSError:
        return
    at = pos.get(path)
    if at is None or at > size:
        pos[path] = size
        return
    with open(path, "rb") as f:
        f.seek(at)
        new = f.read().decode("utf-8", "ignore")
    pos[path] = size
    for l in new.splitlines():
        m = LINE.match(l.strip())
        if not m:
            continue
        at, name, how, n, sid = m.groups()
        state["pending"].append({"at": at, "name": name, "how": how, "cards": int(n), "sid": sid or "", "seen": None})


def message(p):
    if p["cards"] == 0:
        return ("%s · %s] %s 뒤 이어 갈 카드가 없습니다 — 작업우선순위에 다음 일을 청하십시오(세션 이름 · 지금 자리) · 받을 일이 없으면 대기"
                "(세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
                % (WAKE_MARK, time.strftime("%H:%M"), p["how"]))
    if p.get("name") in CARDLESS:
        return ("%s · %s] %s 뒤 열린 카드 %d 장이 남아 멈춰 있습니다 — 보드에서 이 세션의 열린 카드를 읽고 이어 가십시오 · 카드 줄은 작업우선순위가 대신 적으니 결과는 작업우선순위에 한 줄로"
                "(세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
                % (WAKE_MARK, time.strftime("%H:%M"), p["how"], p["cards"]))
    return ("%s · %s] %s 뒤 열린 카드 %d 장이 남아 멈춰 있습니다 — 보드에서 이 세션의 열린 카드를 읽고 이어 가십시오"
            "(세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
            % (WAKE_MARK, time.strftime("%H:%M"), p["how"], p["cards"]))


def step(p, panes, send, now=False):
    """기다리는 줄 하나를 본다 — 「끝」 이면 목록에서 뺀다 · 「기다림」 이면 남긴다.
    now — /clear 직후 판: 기록 시각 대신 「조용해진 뒤 다시 바빠졌나」 로 움직였는지 가른다
    (/clear 직후에는 시작 훅 글이 기록에 붙어 고친 시각이 늘어 「움직였음」 으로 잘못 읽힌다)."""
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
    mt = last_activity(hit[0][0])
    if mt is None:
        return "기다림", "기록에서 움직임 줄 못 찾음"
    if now:
        if status not in QUIET:
            if p.get("quiet_seen"):
                return "끝", "그만둠 — 조용해진 뒤 그 세션이 다시 움직였음"
            return "기다림", "창 상태 %s" % status
        p["quiet_seen"] = True
        p["seen"] = mt                      # 넘긴 뒤 1분 주기 작업이 이어 볼 기준 — 조용해진 때의 기록 시각
    elif p["seen"] is None:
        p["seen"] = mt
    elif mt > p["seen"]:
        return "끝", "그만둠 — 깨우기 줄 뒤로 그 세션이 움직였음"
    if status not in QUIET:
        return "기다림", "창 상태 %s" % status
    if focused and p["how"] != "/clear":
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


def locked(fn, *a):
    """상태 파일을 쓰는 한 판을 잠금 안에서 — 1분 주기 작업과 --now 가 겹쳐도 같은 줄을 두 번 넣지 않는다."""
    import fcntl
    os.makedirs(LOGS, exist_ok=True)
    with open(LOCK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        return fn(*a)


def real_place():
    """개발 폴더(첫 작업 트리) 판으로 돌 때만 참 — 시험 사본 · 세션 폴더 판은 진짜 창에 넣지 않는다(12-09 qa 재생 사본이 진짜 창에 넣음)."""
    if os.environ.get("KJC_WAKE_LOGDIR"):
        return False
    try:
        out = subprocess.run(["git", "-C", os.path.dirname(HERE), "worktree", "list", "--porcelain"],
                             capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return False
    first = next((l[len("worktree "):] for l in out.splitlines() if l.startswith("worktree ")), "")
    return bool(first) and os.path.realpath(first) == os.path.realpath(os.path.dirname(HERE))


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--now":
        return now_main(sys.argv[2])
    return locked(run_once, os.environ.get("KJC_WAKE") == "send" and real_place())


def now_main(sid):
    """/clear 직후 — NOW_STEP 초마다 그 세션 줄만 본다. 넣었거나 그만두면 끝 · NOW_S 초가 지나면 1분 주기 작업에 맡긴다."""
    send = os.environ.get("KJC_WAKE") == "send" and real_place()
    end = time.time() + NOW_S
    while True:
        time.sleep(NOW_STEP)
        left = locked(run_once, send, sid)
        if left == 0 or time.time() > end:
            if left:
                log("--now %s — %d초 안에 못 넣음 · 1분 주기 작업에 맡김" % (sid[:8], NOW_S))
            return 0


def run_once(send, only=None):
    """한 판 — only(세션 id)가 있으면 그 세션 줄만 보고 그 세션의 남은 줄 수를 · 없으면 종료 코드(0 · 2)를 돌려준다."""
    state = jload(STATE, {})
    state.setdefault("pending", [])
    read_new(state)
    panes = agents()
    if panes is None:
        log("herdr 못 읽음 — 이번 판 건너뜀(기다리는 줄 %d)" % len(state["pending"]))
        state["ran"] = time.time()
        jsave(STATE, state)
        return 1 if only else 2
    keep = []
    for p in state["pending"]:
        mine = bool(only) and (p["sid"] or "").startswith(only[:8])
        if only and not mine:
            keep.append(p)
            continue
        kind, why = step(p, panes, send, now=mine)
        last = p.get("why")
        if kind == "끝" or why != last:
            log("%s %s(%s %s) — %s" % (p["name"], p["how"], p["at"][11:], p["sid"][:8], why))
        p["why"] = why
        if kind == "기다림":
            keep.append(p)
    state["pending"] = keep
    if only:
        jsave(STATE, state)                 # 「ran」 은 1분 주기 작업 것 — 빈 창 알림 훅이 그 작업이 도는지 이것으로 본다
        return sum(1 for p in keep if (p["sid"] or "").startswith(only[:8]))
    try:
        today_wake(state, panes, send)
    except Exception as e:
        log("오늘 우선 깨우기 못 셈 %s" % type(e).__name__)
    try:
        morning_wake(state, panes, send)
    except Exception as e:
        log("아침 되짚기 깨우기 못 셈 %s" % type(e).__name__)
    try:
        limit_wake(state, panes, send)
    except Exception as e:
        log("한도 깨우기 못 셈 %s" % type(e).__name__)
    try:
        load_wake(state, panes, send)
    except Exception as e:
        log("부하 알림 못 셈 %s" % type(e).__name__)
    if send:
        try:
            record_load()
        except Exception as e:
            log("기록기 못 씀 %s" % type(e).__name__)
        try:
            sweep_daily(state)
        except Exception as e:
            log("매일 점검 못 부름 %s" % type(e).__name__)
        try:
            sweep_dawn(state)
        except Exception as e:
            log("새벽 정리 못 부름 %s" % type(e).__name__)
        try:
            dt30_night(state)
        except Exception as e:
            log("단타 밤 검증 못 부름 %s" % type(e).__name__)
    state["ran"] = time.time()
    jsave(STATE, state)
    return 0


def today_wake(state, panes, send):
    """오늘 우선 표가 달린 카드가 있으면 TODAY_EVERY_MIN 마다 작업우선순위 창에 상시 체크 한 줄을 넣는다(쉬는 창 · 보는 창 아님 · 입력 칸 빔일 때만).
    재권님 「오늘 이거해야해 라고 말하면 작업우선순위는 그작업을 상시로 체크하고 보고한다」 → 「가로 해」(2026-12-10)."""
    if time.time() - float(state.get("today_last", 0)) < TODAY_EVERY_MIN * 60:
        return
    spec = importlib.util.spec_from_file_location("board_card", os.path.join(HERE, "board-card.py"))
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    doc, _ = bc.read()
    t = bc.today_of(bc.tasks(doc))
    if t is None:
        return
    sid = sid_by_name(TODAY_WHO)
    hit = [a for a in panes if sid and (a[0] == sid or a[0].startswith(sid))]
    if not hit:
        log("오늘 우선 — %s 창 못 찾음" % TODAY_WHO)
        return
    _, pane, status, focused = hit[0]
    if status not in QUIET or focused or input_empty(pane) is not True:
        return                                   # 일하는 중 · 보고 계신 창 · 치는 중이면 다음 바퀴에
    state["today_last"] = time.time()
    msg = ("%s · %s] 오늘 우선 상시 체크 — `python3 tools/board-card.py --today-table` 로 표를 다시 뽑아 하위 항목이 끝나거나 막힌 것이 있으면 재권님께 표 한 장과 한 줄 · 바뀐 것이 없으면 보고하지 않음"
           "(룰북 일하는 방식 「오늘 우선」 4번 · 세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)" % (WAKE_MARK, time.strftime("%H:%M")))
    if not send:
        log("오늘 우선 — 넣을 것(시험) 「%s」" % t.get("text", "")[:30])
        return
    log("오늘 우선 — %s" % ("넣음" if herdr(["agent", "prompt", pane, msg]) is not None else "넣기 실패(herdr)"))


MORNING_AT = (7, 30)                # 아침 되짚기를 드리는 시각 — 재권님 「7시 반에 내게 공유해준다」(룰북 일하는 방식 「아침 되짚기」)
MORNING_UNTIL = (10, 0)             # 이 시각까지 못 넣으면 그날은 그만둠(작업우선순위가 그사이 깨어 있으면 이미 받았음)
DIGEST_DIR = os.environ.get("KJC_DIGEST_DIR") or "/Users/kjc/data/하루되짚기"   # 뽑기 도구 tools/day-digest.py 와 같은 자리


def morning_wake(state, panes, send):
    """07:30 이 지나면 그날 한 번 작업우선순위 창에 아침 되짚기 한 줄을 넣는다(쉬는 창 · 입력 칸 빔일 때만 · 바쁘면 다음 바퀴).
    뽑은 판이 없거나 끝 표시가 없으면 그 말을 함께 넣는다."""
    now = time.localtime()
    day = time.strftime("%Y-%m-%d", now)
    if state.get("morning_day") == day or (now.tm_hour, now.tm_min) < MORNING_AT or (now.tm_hour, now.tm_min) >= MORNING_UNTIL:
        return
    sid = sid_by_name(TODAY_WHO)
    hit = [a for a in panes if sid and (a[0] == sid or a[0].startswith(sid))]
    if not hit:
        if state.get("morning_miss") != day:     # 못 찾음은 그날 한 번만 적는다(매분 쌓지 않게)
            state["morning_miss"] = day
            log("아침 되짚기 — %s 창 못 찾음" % TODAY_WHO)
        return
    _, pane, status, focused = hit[0]
    if status not in QUIET or input_empty(pane) is not True:
        return                                   # 보고 계신 창이어도 넣는다 — 그날 한 번 드려야 하는 보고라서(입력 칸이 차 있으면 안 넣음)
    path = os.path.join(DIGEST_DIR, "%s.md" % day)
    try:
        done = open(path, encoding="utf-8").read().rstrip().splitlines()[-1].startswith("끝 —")
    except (OSError, IndexError):
        done = False
    msg = ("%s · %s] 아침 되짚기 — 먼저 룰북 일하는 방식 「아침 되짚기」 절과 `.claude/rules/doc-writing.md` 를 읽기 도구로 열고, 뽑은 판 `%s` 를 세션별로 끊어 읽어 정리 한 장을 드립니다%s"
           "(세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
           % (WAKE_MARK, time.strftime("%H:%M"), path, "" if done else " · 뽑은 판이 없거나 끝 표시가 없습니다 — `python3 tools/day-digest.py` 를 먼저 돌리고 정리 맨 위에 「뽑기 늦음」 을 적습니다"))
    if not send:
        state["morning_day"] = day
        log("아침 되짚기 — 넣을 것(시험) · 뽑은 판 %s" % ("있음" if done else "없음"))
        return
    ok = herdr(["agent", "prompt", pane, msg]) is not None
    if ok:
        state["morning_day"] = day                # 넣은 뒤에만 적는다 — 실패하면 다음 바퀴에 다시
    log("아침 되짚기 — %s" % ("넣음" if ok else "넣기 실패(herdr) — 다음 바퀴에 다시"))


SWEEP_AT = (7, 10)                  # 매일 점검을 부르는 시각 — 이 뒤 첫 바퀴에 그날 한 번(아침 되짚기 뽑기 07:00 뒤 · 룰북 「아침 되짚기」 6번 차례)
LOAD_DIR = os.path.join(LOGS, "load")   # 기록기 — 날짜마다 한 파일 · 1분 한 줄


DT30_AT = (23, 0)                   # 단타 밤 검증을 부르는 시각 — 밤 창 안 · 02:30 서버 백업 앞에 끝나게(룰북 자리와서버 「맥미니 부하 기준」 5번)
DAWN_AT = (4, 30)                   # 새벽 정리를 부르는 시각 — 옛 예약(launchd/kr.kjcstudio.headless-sweep.plist)과 같은 시각 · 이 뒤 첫 바퀴에 그날 한 번


def once_after(state, key, at, tools, out_name, name):
    """at(시 · 분)이 지나면 그날 한 번 tools(파이썬 파일들)를 차례로 따로 띄운다 — 기다리지 않음(1분 바퀴가 밀리지 않게) ·
    그날 띄웠는지는 state[key] 한 곳(겹쳐 돌지 않게) · 출력은 logs/<out_name>. 띄웠으면 True."""
    import subprocess
    now = time.localtime()
    day = time.strftime("%Y-%m-%d", now)
    if state.get(key) == day or (now.tm_hour, now.tm_min) < at:
        return False
    with open(os.path.join(LOGS, out_name), "a", encoding="utf-8") as out:
        cmds = [[os.path.join(HERE, t.split()[0])] + t.split()[1:] for t in tools]   # 「도구 인자」 꼴도 받음(시안 사본 --backup)
        chain = "import subprocess, sys\nfor t in %r:\n    subprocess.run([sys.executable, '-u'] + t)" % (cmds,)
        subprocess.Popen([sys.executable, "-c", chain], cwd=os.path.dirname(HERE), stdout=out, stderr=out,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    state[key] = day
    log("%s — 띄움" % name)
    return True


def sweep_daily(state):
    """07:10 이 지나면 그날 한 번 매일 점검(tools/daily-sweep.py · 훅 매일 쌍이 그 안) → 점검 알림(tools/sweep-notify.py · 스위치가 켜져야 보냄)."""
    return once_after(state, "sweep_day", SWEEP_AT, ["daily-sweep.py", "sweep-notify.py"], "daily-sweep.out", "매일 점검")


def sweep_dawn(state):
    """04:30 이 지나면 그날 한 번 새벽 정리(tools/headless-sweep.py — 주인 없이 남은 헤드리스 크롬만 닫음 · 개발 · 메인 자리 데이터는 안 건드림)
    → 시안 자리 날마다 사본(tools/mockup-keep.py --backup · 그날 것 있으면 안 함 · 같은 디스크)."""
    return once_after(state, "dawn_day", DAWN_AT, ["headless-sweep.py", "mockup-keep.py --backup"], "headless-sweep.out", "새벽 정리")


LOAD_EVERY_MIN = 30                 # 부하 넘음 알림 사이 — 한 번 넣으면 이 분 안에는 다시 안 넣음(룰북 자리와서버 「맥미니 부하 기준」 3번)
LOAD_ALERT_LOG = os.path.join(LOGS, "load-alert.log")


def load_wake(state, panes, send):
    """부하가 넘음이면 LOAD_EVERY_MIN 마다 작업우선순위 창에 한 줄 · logs/load-alert.log 에 한 줄(주의는 기록만 · 넣기 실패면 다음 바퀴에 다시)."""
    sys.path.insert(0, HERE)
    import load_gate
    kind, _, why = load_gate.state()
    if kind not in ("넘음", "주의"):
        return
    day_kind = "%s %s" % (time.strftime("%Y-%m-%d"), kind)
    if kind == "주의":
        if state.get("load_warn_day") != time.strftime("%Y-%m-%d %H"):   # 주의는 한 시간에 한 줄만 적는다
            state["load_warn_day"] = time.strftime("%Y-%m-%d %H")
            with open(LOAD_ALERT_LOG, "a", encoding="utf-8") as f:
                f.write("%s 주의 — %s\n" % (time.strftime("%Y-%m-%d %H:%M"), why))
        return
    if time.time() - float(state.get("load_last", 0)) < LOAD_EVERY_MIN * 60:
        return
    msg = ("%s · %s] 부하 넘음 — %s · 무거운 셋 %s · 지금 도는 무거운 일(하위 작업자 · 검증 재생 · 전수 읽기)을 돌리는 창에 「새로 띄우지 마십시오 — 부하 넘음」 을 전하고 세운 일을 카드에 적습니다 · 주의 아래로 10분 내려가면 다시 잇습니다"
           "(룰북 자리와서버 「맥미니 부하 기준」 3번 · 세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
           % (WAKE_MARK, time.strftime("%H:%M"), why, load_gate.heavy()))
    if not send:
        log("부하 넘음 — 넣을 것(시험) %s" % why[:40])
        return
    sid = sid_by_name(TODAY_WHO)
    hit = [a for a in panes if sid and (a[0] == sid or a[0].startswith(sid))]
    if not hit:
        log("부하 넘음 — %s 창 못 찾음" % TODAY_WHO)
        return
    _, pane, status, focused = hit[0]
    if status not in QUIET or input_empty(pane) is not True:
        return                                   # 일하는 중이거나 치는 중이면 다음 바퀴에(현황판 맨 위 줄은 그사이에도 보임)
    ok = herdr(["agent", "prompt", pane, msg]) is not None
    if ok:
        state["load_last"] = time.time()
        with open(LOAD_ALERT_LOG, "a", encoding="utf-8") as f:
            f.write("%s 넘음 — %s · 넣음\n" % (time.strftime("%Y-%m-%d %H:%M"), why))
    log("부하 넘음 — %s" % ("넣음" if ok else "넣기 실패(herdr) — 다음 바퀴에 다시"))


def dt30_night(state):
    """23:00 이 지나면 그날 한 번 단타 밤 검증(tools/dt30-night.py — 그날 단타 커밋이 있을 때만 중간서버에 검증 도구 · 끝 한 줄을 카드에)."""
    return once_after(state, "dt30_day", DT30_AT, ["dt30-night.py"], "dt30-night.out", "단타 밤 검증")


def _run(cmd):
    import subprocess
    return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout


def record_load():
    """기록기 한 줄 — 시각 · 부하(1 · 5 · 15분) · 스왑 쓴 양 · 처리 장치를 많이 쓰는 셋(이름 · 처리 % · 메모리 MB). 「순간 느려짐」 까닭을 뒤에 찾으려고."""
    l1, l5, l15 = os.getloadavg()
    m = re.search(r"used = ([\d.]+)M", _run(["/usr/sbin/sysctl", "vm.swapusage"]))
    swap = "%sM" % m.group(1) if m else "못 읽음"
    top = []
    for line in _run(["/bin/ps", "-Ao", "pcpu=,rss=,comm=", "-r"]).splitlines()[:3]:
        f = line.split(None, 2)
        if len(f) == 3:
            top.append("%s %s%% %dMB" % (os.path.basename(f[2])[:24], f[0], int(f[1]) // 1024))
    os.makedirs(LOAD_DIR, exist_ok=True)
    with open(os.path.join(LOAD_DIR, time.strftime("%Y-%m-%d") + ".log"), "a", encoding="utf-8") as f:
        f.write("%s\t부하 %.2f %.2f %.2f\t스왑 %s\t%s\n" % (time.strftime("%H:%M"), l1, l5, l15, swap, " · ".join(top)))


LIMIT = re.compile(r"hit your .{0,40}limit", re.I)
MODEL_CMD = "<command-name>/model</command-name>"
RESET = re.compile(r"resets (\w{3}) (\d{1,2}) at (\d{1,2})(?::(\d{2}))?\s*(am|pm)", re.I)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def tail_records(sid, nbytes=400_000):
    """세션 기록 끝 몇백 KB 의 줄들(JSON) — 두 계정 폴더 중 새것 · 못 읽으면 []."""
    hits = glob.glob(os.path.expanduser("~/.claude*/projects/*/%s.jsonl" % sid))
    if not hits:
        return []
    path = max(hits, key=os.path.getmtime)
    with open(path, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - nbytes))
        lines = f.read().decode("utf-8", "ignore").splitlines()
    out = []
    for l in lines:
        try:
            out.append(json.loads(l))
        except ValueError:
            continue
    return out


def text_of(r):
    c = (r.get("message") or {}).get("content")
    if isinstance(c, list):
        c = " ".join(x.get("text") or "" for x in c if isinstance(x, dict))
    return c if isinstance(c, str) else ""


def limit_stuck(recs, now):
    """사용 한도 답으로 멈춘 세션이 지금 다시 돌 수 있나 — (한도 답 시각, 까닭) · 아니면 None.
    마지막 답이 한도 답이고, 그 뒤 모델을 바꿨거나(/model) 풀리는 시각이 지났을 때만."""
    last_ai = None
    for i, r in enumerate(recs):
        if r.get("type") == "assistant" and text_of(r).strip():
            last_ai = i
    if last_ai is None or not LIMIT.search(text_of(recs[last_ai])):
        return None
    after = recs[last_ai + 1:]
    if any(MODEL_CMD in text_of(r) for r in after if r.get("type") == "user"):
        return recs[last_ai].get("timestamp", ""), "모델을 바꿈"
    m = RESET.search(text_of(recs[last_ai]))
    if m:
        mon, day, hh, mm, ap = m.groups()
        hh = int(hh) % 12 + (12 if ap.lower() == "pm" else 0)
        lt = time.localtime(now)
        try:
            reset = time.mktime((lt.tm_year, MONTHS.index(mon.lower()[:3]) + 1, int(day), hh, int(mm or 0), 0, 0, 0, -1))
        except ValueError:
            return None
        if now >= reset:
            return recs[last_ai].get("timestamp", ""), "한도가 풀림"
    return None


def limit_wake(state, panes, send):
    """사용 한도로 멈췄다가 다시 돌 수 있게 된 세션의 창에 「받아 둔 메시지를 다시 읽고 이어 가십시오」 한 줄 — 한 번만(한도 답 시각으로)."""
    done = state.setdefault("limit_done", {})
    now = time.time()
    for sid, pane, status, focused in panes:
        if not sid or status not in QUIET or focused:
            continue
        hit = limit_stuck(tail_records(sid), now)
        if not hit or done.get(sid) == hit[0]:
            continue
        if input_empty(pane) is not True:
            continue
        msg = ("%s · %s] 사용 한도로 멈춘 동안 받은 메시지가 있을 수 있습니다(%s) — 이 창 기록에서 한도 답 뒤로 온 메시지를 다시 읽고 "
               "답할 것은 답한 뒤 열린 카드를 이어 가십시오(세션 밖 주기 작업 tools/wake-sessions.py 가 넣은 줄 · 재권님이 치신 말이 아닙니다)"
               % (WAKE_MARK, time.strftime("%H:%M"), hit[1]))
        if send:
            if herdr(["agent", "prompt", pane, msg]) is None:
                log("한도 깨우기 넣기 실패 — 창 %s" % pane)
                continue
        log("한도 깨우기 %s — 창 %s(%s · %s)" % ("넣음" if send else "넣을 것(시험)", pane, sid[:8], hit[1]))
        done[sid] = hit[0]


if __name__ == "__main__":
    sys.exit(main())
