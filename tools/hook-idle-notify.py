#!/usr/bin/env python3
# 우리말 이름: 빈 창 알림 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""세션이 일 없이 멈추면 작업우선순위에 알린다 — 훅 (2026-11-20 지시).

재권님 말씀 그대로다 — 「세션이 멈추면 자동으로 작업우선순위에 메세지 안보내나? 이거 하네스로 만들어야 하지않나?」
→ 작업우선순위 안 (가) 보낼 때 idle 알림 구독 · (나) Stop 훅 → 「나 로해」(14:54).

**한 파일 · 두 자리**
    Stop                         쓰는 쪽 — 모든 세션(작업우선순위 · 홈페이지_정리 · qa 빼고). 답 끝이 「지금 답하실 것은 없습니다」 이고
                                 확인란(▶)이 없으며 보드에 그 담당의 doing 카드가 0 이면 logs/idle.log 에 「HH:MM <세션> 들고 있는 것 없음」 한 줄.
                                 같은 세션은 일을 다시 잡기 전까지 한 번만 적는다(logs/idle-state.json).
    UserPromptSubmit · PreToolUse 읽는 쪽 — 작업우선순위만. 아직 안 넣은 줄을 그 세션 문맥에 넣는다(logs/idle-read.json 에 어디까지 읽었나).

**다음 일을 주기 전에 재권님께 먼저 여쭙는 것은 따로 훅이다** — tools/hook-assign-ask.py(작업우선순위 카드 「훅 — 작업우선순위가 세션에 일을 주기 전에」).

**왜 기록 파일인가** — 훅에서 다른 세션에 메시지를 넣는 길을 재 보았다(14:55). Claude Code 세션 소켓의 넣는 꼴은 문서가 없어 짐작해
쓰지 않았고(「추측 금지 규칙」), `herdr agent prompt` 는 그 창에 재권님이 친 것처럼 들어가 쓰지 않는다. 그래서 작업우선순위가 다음에
도구를 부르거나 말씀을 받을 때 넣는다 — 작업우선순위는 메시지로 자주 깨므로 늦어도 그 다음 턴이다.
끝 가름(「지금 답하실 것은 없습니다」 · 확인란)은 tools/hook-confirm-box.py 한 곳 · 담당 · doing 셈은 tools/board-card.py 한 곳 ·
세션 이름은 tools/session-addr.py 한 곳.

`KJC_IDLE_HOOK=look|off` — 알리기만(막는 일이 없다). 못 읽으면(herdr · 보드) 조용히 지나가고 logs/idle-notify.log 에 한 줄.
"""
import importlib.util
import json
import re
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


MODE = os.environ.get("KJC_IDLE_HOOK", "look")
READER = seat_names.seat_who("총관리", ("작업우선순위",))   # 담당 파일 못 읽으면 옛 이름
RELAY_ON = os.environ.get("KJC_SAY_RELAY", "on") == "on"   # 다른 창 답 · 말씀 넣기 — qa 재생 뒤 켬 · 끄려면 KJC_SAY_RELAY=off
RELAY_DESK = seat_names.seat_who("총관리 직속 · 창구", ("홈페이지_정리",))     # 담당 파일 못 읽으면 옛 이름 · 창구 — 걸러 넣음(카드 도구 RELAY_DESK 와 같은 이름)
RELAY_MAX = 8                   # 한 번에 넣는 줄 수 — 넘치면 「외 N줄 — 장부 카드」
CLEAR_MARK = "비워져 새로 시작"   # 시작 훅(tools/hook-session-start.py)의 CLEAR_MARK 와 같은 표시
SID = re.compile(r"\[세션 ([^\]]+)\]")
NEXT_MARK = "다음 카드 있음"   # 쓰는 쪽 · 읽는 쪽이 같은 표시로 가른다
DOING_FRESH_H = 3        # 이만큼 안 고친 doing 카드는 「들고 있는 것」 으로 안 센다(시간) — 카드 updatedAt 셈
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.environ.get("KJC_IDLE_LOGDIR") or os.path.join(os.path.dirname(HERE), "logs")   # 시험은 다른 폴더로 — 진짜 기록에 가짜 줄이 안 들어가게
IDLE_LOG = os.path.join(LOGS, "idle.log")
DEAD_LOG = os.path.join(LOGS, "hook-dead.log")   # 훅 고장 감싸개(tools/hook_guard.py)가 쓰는 기록
SWEEP_FAIL_LOG = os.path.join(LOGS, "sweep-notify-fail.log")   # 매일 점검 알림 도구(tools/sweep-notify.py)가 쓰는 보내기 실패 기록
RELAY_LOG = os.path.join(LOGS, "say-relay.log")   # 말씀 넣기 훅(카드 도구 cmd_say)이 쓰는 다른 창 답 · 말씀 기록
STATE = os.path.join(LOGS, "idle-state.json")
READ = os.path.join(LOGS, "idle-read.json")


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def note(msg):
    try:
        os.makedirs(LOGS, exist_ok=True)
        with open(os.path.join(LOGS, "idle-notify.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def jload(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jsave(path, v):
    os.makedirs(LOGS, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False)
    os.replace(tmp, path)


def short(name):
    return name[len("주식페이지_"):] if name.startswith("주식페이지_") else name


def skip():
    """뺀 창 목록 — tools/hook-keep-going.py 의 SKIP 한 곳에서 가져온다."""
    return load("keep_going", "hook-keep-going.py").SKIP


def writer(data, me):
    if me in skip():
        return
    cb = load("confirm_box", "hook-confirm-box.py")
    text = data.get("last_assistant_message") or cb.last_text(data.get("transcript_path") or "") or ""
    tail = text[-400:]
    idle_end = bool(cb.NONE_RE.search(tail)) and not cb.box_lines(text) and not cb.HELD_RE.search(tail)   # 줄로 감싼 「답 기다림(…)」 은 답 기다림이라 빈 창이 아니다(12-08)
    state = jload(STATE, {})
    if not idle_end:
        return                                  # 물음 · 진행 중 답 — 상태는 그대로(물을 때마다 다시 알리지 않게 · qa 재생 11-20)
    try:
        bc = load("board_card", "board-card.py")
        doc, _ = bc.read()
        # 묵은 doing 은 안 센다 — 카드를 안 닫고 멈춘 세션이 많아 그대로 세면 이 훅이 영영 안 돈다(qa 재생 11-20 — 44 번 자리 · 0 번 적힘)
        fresh = time.time() * 1000 - DOING_FRESH_H * 3600 * 1000
        doing = sum(1 for t in bc.mine(doc, short(me)) if (t.get("updatedAt") or 0) >= fresh)
        kg = load("keep_going", "hook-keep-going.py")       # 다음 업무 카드 셈 · 상태 줄 셈은 이어 가기 훅 한 곳
        todo = []                               # 후보 — 그 담당 todo 중 미뤄 둔 것(「뒤에 진행」 · 「홀딩」) 빼고 · 차례 번호 먼저(작업우선순위 검토 11-20)
        for t in bc.tasks(doc):
            if t.get("column") != "todo" or bc.who_of(t) != short(me):
                continue
            last = kg.state_line(t)
            if kg.STATE.search(last) and not kg.RELEASE.search(last):
                continue
            todo.append((t.get("rank") if isinstance(t.get("rank"), (int, float)) else 1e9, t.get("text", "")[:40]))
        todo = [x[1] for x in sorted(todo)[:3]]
        nxt = kg.next_cards(bc, doc, short(me))
    except Exception as e:
        note("보드 못 읽음 %s %s" % (me, type(e).__name__))
        return
    if doing:
        if state.get(me) == "idle":
            state[me] = "busy"
            jsave(STATE, state)
        return
    today = time.strftime("%Y-%m-%d")
    if state.get(me) == "idle" and state.get(me + "@day") == today:
        return                                  # 이미 알렸다 — 일을 다시 잡거나(doing 생김) 날이 바뀌기 전까지 한 번
    with open(IDLE_LOG, "a", encoding="utf-8") as f:
        if nxt:                                 # 재권님이 이미 주신 카드 — 후보를 여쭐 일이 아니라 그 카드로 깨운다
            f.write("%s %s %s %d · 첫 카드 「%s」\n" % (time.strftime("%Y-%m-%d %H:%M"), me, NEXT_MARK, len(nxt), nxt[0][1]))
        else:
            f.write("%s %s 들고 있는 것 없음(진행 중 카드 0 · 답 끝 「지금 답하실 것은 없습니다」) · 후보 %s\n"
                    % (time.strftime("%Y-%m-%d %H:%M"), me, " / ".join("「%s」" % x for x in todo) if todo else "없음(todo 카드 0)"))
    state[me] = "idle"
    state[me + "@day"] = today
    jsave(STATE, state)


def new_lines(path, key, read=None):
    """기록 파일에서 지난번 읽은 뒤 더해진 오늘 줄(날짜 뗌) — 어디까지 읽었나는 read(기본 READ)의 key 칸. 파일이 없으면 빈 목록."""
    read = read or READ
    try:
        size = os.path.getsize(path)
    except OSError:
        return []
    mark = jload(read, {})
    pos = mark.get(key, 0)
    if pos > size:
        pos = 0                                 # 파일이 새로 생겼다
    if pos == size:
        return []
    with open(path, "rb") as f:
        f.seek(pos)
        new = f.read().decode("utf-8", "ignore")
    mark[key] = size
    jsave(read, mark)
    today = time.strftime("%Y-%m-%d")
    return [l[11:] for l in new.splitlines() if l.startswith(today)]   # 오늘 것만 · 날짜는 떼고


def relay_lines(me):
    """넣을 다른 창 답 · 말씀 줄 — 읽은 자리 열쇠는 세션마다 따로 · 작업우선순위는 제 창 밖 전부 · 창구는 거른 것만."""
    out = []
    for l in new_lines(RELAY_LOG, "pos", os.path.join(LOGS, "relay-read-%s.json" % re.sub(r"[^\w-]", "_", me))):   # 세션마다 따로 — 두 읽기가 같은 파일을 덮지 않게
        hm, _, js = l.partition("\t")
        try:
            r = json.loads(js)
        except ValueError:
            continue
        if r.get("win") == me or (me == RELAY_DESK and not r.get("desk")):
            continue
        pq = r.get("pairs") or []
        tail = (" — 닫힌 물음일 수 있음(짐작 · 그 창 물음 없음): " if r.get("guess") else " — 닫힌 물음: ") + " / ".join("%s (카드 %s)" % (p["q"], p["card"]) for p in pq) if pq else ((" — " + (r.get("unpaired") or "짝 못 찾음")) if r.get("kind") == "답" else "")
        out.append("%s %s 창 %s 「%s」%s" % (hm, r.get("win"), r.get("kind"), r.get("text"), tail))
    if len(out) > RELAY_MAX:
        out = out[:RELAY_MAX] + ["외 %d줄 — 장부 카드 `python3 tools/board-card.py \"말씀 장부\" --show`" % (len(out) - RELAY_MAX)]
    return out


def relay_part(lines):
    return ("[다른 창 답 · 말씀 — tools/hook-say-ledger.py 가 쓰고 이 훅이 넣음] 재권님이 다른 창에서 하신 답 · 말씀입니다. 닫힌 물음은 「답 기다림」 으로 다시 내지 않습니다"
            "(루트 「재권님께 직접 받은 답도 알린다」).\n  · " + "\n  · ".join(lines))


def reader(event):
    relay = relay_lines(READER) if RELAY_ON else []
    dead = new_lines(DEAD_LOG, "dead_pos")    # 훅 고장으로 멈춘 세션 — 늘 넣는다(재권님께 바로 보고)
    dead += new_lines(SWEEP_FAIL_LOG, "sweep_pos")   # 매일 점검 알림 보내기 실패 — 알림으로 못 알리는 날(같은 길로 바로 보고)
    lines = new_lines(IDLE_LOG, "pos")
    if not (lines or dead or relay):
        return
    wk = load("wake_sessions", "wake-sessions.py")
    cleared = [l for l in lines if CLEAR_MARK in l]           # 시작 훅이 남긴 비움 알림 줄 — 늘 넣는다(깨우기와 따로)
    lines = [l for l in lines if l not in cleared]
    wake = [l for l in lines if wk.is_wake_line(l)]           # 시작 훅이 남긴 깨우기 줄 — 후보 여쭐 일이 아니다
    nxt = [l for l in lines if l not in wake and NEXT_MARK in l]
    idle = [l for l in lines if l not in wake and l not in nxt]
    if wake and wk.alive():
        wake = []                                             # 세션 밖 주기 작업이 돌고 있으면 그쪽이 깨운다 — 두 번 깨우지 않게
    sids = {m.group(1) for l in wake for m in [SID.search(l)] if m}
    cleared = [l for l in cleared if not (SID.search(l) and SID.search(l).group(1) in sids)]   # 깨우기 줄로 이미 넣는 세션은 한 번만
    if not (wake or idle or nxt or cleared or dead or relay):
        return
    parts = [relay_part(relay)] if relay else []
    if dead:
        parts.append("[훅 고장 · 알림 실패 — tools/hook_guard.py · tools/sweep-notify.py] 아래 세션이 막는 훅의 고장으로 그 자리에서 멈췄거나 매일 점검 알림 보내기가 실패했습니다. 재권님께 바로 보고하고 룰팀(개념정의)에 고침을 청합니다 · "
                     "고친 뒤 깨우기가 그 세션을 다시 돌립니다(루트 「총칙 — 일하는 절차」 막는 훅 고장 줄).\n  · " + "\n  · ".join(dead))
    if cleared:
        parts.append("[비운 세션 — 알림만 · tools/hook-session-start.py] 아래 세션이 /clear 로 비워져 새로 시작했습니다 — 그 창 상태를 말할 때 이 줄을 먼저 봅니다"
                     "(그 창에 /clear 를 다시 청하지 않습니다 · 깨우기는 세션 밖 주기 작업 몫).\n  · " + "\n  · ".join(cleared))
    if nxt:
        parts.append("[다음 카드로 깨울 세션 — 자동 · tools/hook-idle-notify.py] 아래 세션이 재권님이 주신 다음 업무 카드를 든 채 멈췄습니다. "
                     "후보를 여쭙지 않고 그 세션에 「카드 「<첫 카드>」 를 이어 가십시오」 한 줄을 보내 깨웁니다"
                     "(룰북 일하는방식 「이어 갈 카드가 남았으면」 · 「이어 가기 기준」).\n  · " + "\n  · ".join(nxt))
    if wake:
        parts.append("[깨울 세션 — 자동 · tools/hook-session-start.py] 아래 세션이 /clear 뒤 열린 카드를 든 채 멈췄습니다. 그 세션에 「열린 카드 이어 가십시오」 한 줄을 보내 깨웁니다"
                     "(후보를 여쭐 일이 아닙니다 — 룰 「이어 갈 카드가 남았으면 「없습니다」 로 끝내지 않는다」 4번).\n  · " + "\n  · ".join(wake))
    if idle:
        parts.append("[멈춘 세션 — 자동 · tools/hook-idle-notify.py] 아래 세션이 일 없이 멈췄습니다. 줄 일은 바로 주지 않고 후보를 ▶ 로 재권님께 먼저 여쭙니다(tools/hook-assign-ask.py)"
                     "(올리기 전에 현황판 · 그 창 기록 끝을 다시 읽습니다 — 룰 「다른 창의 물음 · 상태는 그 자리에서 읽고 올린다」).\n  · " + "\n  · ".join(idle))
    text = "\n".join(parts)
    ev = event if event in ("UserPromptSubmit", "PreToolUse") else "PreToolUse"
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, "additionalContext": text}}, ensure_ascii=False))


def main():
    try:
        load("hook_main_copy", "hook_main_copy.py").run_main_copy(__file__)   # 개발 폴더 판으로 돌아 기록도 개발 폴더 logs/ 한 곳에 쌓인다
    except Exception:
        pass
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off":
        return 0
    event = data.get("hook_event_name") or ""
    try:
        sa = load("session_addr", "session-addr.py")
        lb = sa.labels()
    except Exception:
        lb = None
    if not lb:
        note("herdr 못 읽음")
        return 0
    me = (lb.get(data.get("session_id") or "") or ("", ""))[0]
    if not me or me.startswith("?"):
        return 0
    try:
        if event == "Stop":
            if not data.get("stop_hook_active"):
                writer(data, me)
        elif me == READER:
            reader(event)
        elif me == RELAY_DESK and RELAY_ON:
            desk = relay_lines(RELAY_DESK)
            if desk:
                ev = event if event in ("UserPromptSubmit", "PreToolUse") else "PreToolUse"
                print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, "additionalContext": relay_part(desk)}}, ensure_ascii=False))
    except Exception as e:
        note("%s %s %s" % (event, me, type(e).__name__))
    return 0


if __name__ == "__main__":
    sys.exit(main())
