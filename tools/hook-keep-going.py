#!/usr/bin/env python3
# 우리말 이름: 열린 일 이어 가기 훅
"""턴 끝에 이어 갈 카드가 남았는데 「지금 답하실 것은 없습니다」 로 끝내면 돌려보낸다 — Stop 훅 (2026-12-08 · 문안 단계).

재권님(작업우선순위 창 13:32) 「개념정의가 또 쉬고 있다 · 일 안 쉬도록 룰 만들고 검수까지 하라고 했는데」 · 09:43 「클리어하고나면 멈춰있는거
보안하는 방법 찾아. 룰에 넣어서 항상 클리어후 재시동되는 방법을 찾아」 → 작업우선순위 배분(카드 「/clear 뒤 재시동」 첫 몫).

**언제 걸리나** — 마지막 답 끝이 「지금 답하실 것은 없습니다」(확인란 ▶ 없음 · 「걸린 물음」 끝줄 아님)인데 그 세션 담당에
  ① doing 카드가 있고 마지막 메모 줄이 기다림(「대기」 · 「청함」 · 「뒤에 진행」 · 「홀딩」)이 아니다, 또는
  ② 다음 업무 카드(재권님 지시로 작업우선순위가 배분한 카드 — 메모 「배분(작업우선순위)」 줄 · 다 달 때까지는 재권님 말씀 줄 + 「배분」 낱말 짐작)
     중 홀딩 · 멈춰 · 나중에 · 열린 물음 · 안 끝난 카드를 기다리는 「뒤에 진행」 이 아닌 것 — 날짜로 거르지 않는다 · 카드가 아닌 기다림은 하루 지나면 다시 셈
     — 「이어 가기 기준」
이 남아 있으면 그 카드 이름과 함께 「이어 가십시오 · 기다리는 것이면 --after 로 적으십시오」 를 낸다.
/clear 직후 첫 턴 끝도 같은 셈으로 걸린다(「받은 지시는 끝나거나 재권님이 거두실 때까지 보드에 살아 있다」 의 이어 하기).

`KJC_KEEPGO_HOOK=look|block|off` — 기본 알리기만(logs/keep-going.log 에 한 줄) · 막기는 qa 재생 뒤 재권님.
한 턴에 한 번만 막는다(`stop_hook_active`). 끝 가름은 tools/hook-confirm-box.py · 담당 · 카드 셈은 tools/board-card.py ·
세션 이름은 tools/session-addr.py 한 곳에서 가져다 쓴다. 못 읽으면 조용히 지나가고 기록에 한 줄.
"""
import importlib.util
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


MODE = os.environ.get("KJC_KEEPGO_HOOK", "look")
SKIP = seat_names.seat_all("참모", ("토론",)) + seat_names.seat_all("총관리", ("작업우선순위",)) + seat_names.seat_all("총관리 직속 · 창구", ("홈페이지_정리",)) + seat_names.seat_all("qa팀", ("qa",))   # 담당 파일 못 읽으면 옛 이름 · 대화만 하는 창 · 상시 카드로 받는 쪽 · 창구 · qa — 빈 창 알림 훅도 이 목록을 가져다 쓴다
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.environ.get("KJC_KEEPGO_LOGDIR") or os.path.join(os.path.dirname(HERE), "logs")
LOG = os.path.join(LOGS, "keep-going.log")
WAIT = re.compile(r"대기|청함|뒤에 진행|홀딩(?!스)|기다림|기다리|거둠|돌려보냄")   # 「홀딩스」(화면 이름)는 홀딩이 아니다(qa 12-10)
AFTER = re.compile(r"뒤에 진행:\s*(.+)$")
ORDER = re.compile(r"재권님[^「\n]{0,20}「")
ASSIGNED = re.compile(r"^\s*(?:\d\d:\d\d\s+)*배분\(작업우선순위\)\s*—\s*재권님[^\n]*「", re.M)   # 다음 카드 표시 줄 — 줄머리 꼴 + 재권님 말씀(줄 가운데 「배분(작업우선순위) 줄이 없음」 같은 글은 안 셈)
HOLD = re.compile(r"홀딩(?!스)|스톱|거둠|멈춰|나중에")
AFTER_STALE_H = 24                               # 카드가 아닌 기다림(「룰 정리 뒤」 꼴)은 이만큼 지나면 다시 센다 — 풀렸는지는 작업우선순위가 봄
PROMISE = re.compile(r"(그\s*사이|그동안|기다리는\s*동안|기다리며)([^.。\n]{0,80}?)(겠습니다|(?<![가-힣])(?:준비|만들|시작|이어\s*가|이어\s*갑|손대|손을\s*대|고치|고칩)[가-힣]*니다)")   # 한 문장 안에서 앞으로 할 자기 일을 말로 미룬 꼴(qa 시뮬 12-09 — 「겠습니다」 는 움직씨 무엇이든 · 낱말 목록은 「…니다」 로 끝날 때만 · 낱말 앞이 한글이면 안 셈 「재시작」)
NEG = re.compile(r"않|(?<![가-힣])안\s|(?<![가-힣])못|었|았|했")   # 「동안」 의 「안」 은 안 셈       # 부정 · 지난 일이 그 문장에 있으면 안 셈


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def log(line):
    try:
        os.makedirs(LOGS, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
    except OSError:
        pass


def short(name):
    return name[len("주식페이지_"):] if name.startswith("주식페이지_") else name


def last_line(t):
    return ((t.get("memo") or "").strip().splitlines() or [""])[-1]


STATE = re.compile(r"홀딩(?!스)|스톱|뒤에 진행|거둠")          # 상태 줄 — 뒤에 정리 줄(업무 칸 · 배분 줄)이 붙어도 살아 있다
RELEASE = re.compile(r"풀림|홀딩 풀|재개|다시 진행|열 todo → doing")


def state_line(t):
    """카드 상태를 가르는 줄 — 상태 줄 · 풀림 줄 중 마지막 것 · 둘 다 없으면 마지막 줄. 없음은 빈 글."""
    lines = (t.get("memo") or "").strip().splitlines()
    for ln in reversed(lines):
        if STATE.search(ln) or RELEASE.search(ln):
            return ln
    return lines[-1] if lines else ""


def after_state(ll, cards):
    """「뒤에 진행: X」 의 X 가 어떤가 — "done"(X 카드가 다 done · 기다림 풀림) · "wait"(X 카드가 아직 안 끝남 · 재권님 · 홀딩)
    · "free"(X 가 카드가 아닌 기다림) · None(뒤에 진행 줄 아님)."""
    m = AFTER.search(ll)
    if not m:
        return None
    if re.search(r"홀딩|재권님", ll):
        return "wait"                                # 미룸 · 재권님이 고르실 것 — 카드가 아니라 상태다(qa 재생 12-08 ①)
    body = re.split(r"\s+—\s+", m.group(1).strip())[0]
    body = re.sub(r"\s*뒤\s*$", "", body)
    keys = [k.strip()[:16] for k in body.split("·") if len(k.strip()) >= 4]
    hits = [[t for t in cards if key in (t.get("text") or "")] for key in keys]
    if not keys or not any(hits):
        return "free"
    for hit in hits:                                 # 「·」 로 이은 조각은 다 done 일 때만
        if not hit or not all(t.get("column") == "done" for t in hit):
            return "wait"
    return "done"


def after_done(ll, cards):
    return after_state(ll, cards) == "done"


def is_next(memo, bc=None):
    """다음 업무 카드인가 — 재권님 지시로 작업우선순위가 정의(배분)한 카드 · 표시 줄로만 센다(배분 줄 메움이 끝나 낱말 짐작은 걷음)."""
    return bool(getattr(bc, "ASSIGNED_LINE", ASSIGNED).search(memo))   # 꼴은 카드 도구 한 곳 · 옛 판 도구면 이 파일 것


def next_cards(bc, doc, who, cards=None):
    """그 세션의 다음 업무 카드 중 지금 이어 갈 것 — doing · todo 둘 다 · 날짜로 거르지 않는다(「이어 가기 기준」).
    빼는 것 — 홀딩 · 멈춰 · 나중에 · 재권님 답을 기다리는 물음 · 아직 안 끝난 카드를 기다리는 「뒤에 진행」.
    카드가 아닌 기다림은 AFTER_STALE_H 가 지나면 다시 센다. [(열, 제목)] — doing 먼저."""
    cards = cards if cards is not None else bc.tasks(doc)
    now = time.time() * 1000
    out = []
    for t in cards:
        memo = t.get("memo") or ""
        col = t.get("column")
        if col not in ("todo", "doing") or not mine(bc, t, who) or not is_next(memo, bc):
            continue
        ll = state_line(t)
        if (HOLD.search(ll) and not RELEASE.search(ll)) or (HOLD.search(last_line(t)) and not RELEASE.search(last_line(t))) or bc.open_question(memo):
            continue
        st = after_state(ll, cards)
        if st == "wait":
            continue
        if st == "free" and (t.get("updatedAt") or 0) >= now - AFTER_STALE_H * 3600 * 1000:
            continue
        out.append((col, t.get("text", "")[:50]))
    return sorted(out, key=lambda x: x[0] != "doing")


def mine(bc, t, who):
    """담당 라벨이 줄임 이름이든 온 이름(「주식페이지_개발2」)이든 같은 세션으로 셈(qa 시뮬 12-09 — 온 이름 카드가 빠졌다)."""
    return short(bc.who_of(t) or "") == who



ASK_VERBS = r"(?:시뮬레이션|시뮬|재생|검수|재현)"   # 남의 카드에 「<나> … 청」 으로 남는 일의 낱말
ASK_WAIT = re.compile(r"기다림|기다리|끝나면|뒤에 진행|뒤 다음|(?:통과|맞음)\s*뒤")   # 「qa 통과 기다림」 · 「qa 재생 끝나면 다음 묶음」 — 판정이 아니라 기다리는 줄(qa 덧 04b4581)
ASK_DAYS = 2                                       # 이 날 수 안에 움직인 카드의 청만 — 묵은 청으로 이어 가기를 막지 않게(묵은 것은 멈춘 카드 셈 몫)


def asked_of(bc, cards, who):
    """남의 카드(끝나지 않음)에 「<나> … 시뮬 · 재생 · 검수 청」 줄이 있고 그 뒤에 내 판정 줄(통과 · 걸림 · 맞음)이 없는 것 —
    남이 청한 일이 남의 카드에만 있으면 비운 뒤 이어 갈 카드가 0 으로 세어졌다(구멍 23 · qa 12-11 11:09 — 남은 일 다섯)."""
    if not who:
        return []
    # 받는 쪽으로 쓴 꼴만 — 「qa 재생 청함」 · 「qa 에 시뮬 청했」 · 「qa 께 검수 청합니다」 (「개념정의 시뮬 청 —」 은 qa 가 적은 「개념정의가 청한 것」 이라 안 셈)
    ask = re.compile(r"(?<![\w가-힣])%s\s?(?:에게|에|께)?\s?%s[^\n]{0,14}?청(?:함|했|합)" % (re.escape(who), ASK_VERBS))
    done = re.compile(r"(?:검수 (?:통과|걸림)\(%s\)|(?<![\w가-힣])%s[^\n]{0,40}(?:맞음|통과|걸림|뜻대로|끝))" % (re.escape(who), re.escape(who)))
    out = []
    for t in cards:
        if t.get("column") == "done" or mine(bc, t, who) or bc.is_ledger(t):
            continue
        if time.time() - (t.get("updatedAt") or 0) / 1000 > ASK_DAYS * 86400:
            continue
        ls = [x for x in (t.get("memo") or "").splitlines() if x.strip()]
        last = max((i for i, x in enumerate(ls) if ask.search(x)), default=None)
        if last is not None and not any(done.search(x) and not ASK_WAIT.search(x) for x in ls[last + 1:]):
            out.append(("남의 카드에 온 청", t.get("text", "")[:50]))
    return out


def today_subs(bc, cards, who):
    """오늘 우선 카드(남의 카드여도)의 안 끝난 하위 중 내 몫 — 작업 담당이고 작업 끝 전 · 검증 담당이고 작업 끝 뒤.
    오늘 일이 남의 카드 하위에만 있으면 이어 갈 카드가 0 으로 세어져 압축 뒤 아무도 안 깨운다."""
    if not hasattr(bc, "sub_owner"):
        return []
    today = bc.today_of(cards)
    if today is None:
        return []
    out = []
    for s in today.get("subs") or []:
        if s.get("done"):
            continue
        a, b = bc.sub_owner(s)
        a, b = ((bc.label_of(x) or x) if x else x for x in (a, b))   # 하위 꼬리표가 온 이름(주식페이지_개발2)이어도 라벨로 견줌(qa 12-10)
        worked = bc.WORK_DONE in (s.get("text") or "")
        if a == who and not worked:
            out.append(("오늘 우선 하위 · 작업", bc.sub_body(s)[:50]))
        elif b == who and worked:
            out.append(("오늘 우선 하위 · 검증", bc.sub_body(s)[:50]))
    return out


def left_cards(bc, doc, who):
    """이어 갈 카드 이름들 — doing(기다림 아님) · 다음 업무 카드(next_cards) · 앞 일이 끝난 todo."""
    out = []
    cards = bc.tasks(doc)
    for t in cards:
        if not mine(bc, t, who):
            continue
        col, ll = t.get("column"), last_line(t)
        if col == "todo" and after_done(ll, cards):
            out.append(("todo · 앞 일 끝남", t.get("text", "")[:50]))
        elif col == "doing" and not WAIT.search(ll):
            out.append(("doing", t.get("text", "")[:50]))
        elif col in ("doing", "review") and bc.loop_state(t.get("memo") or ""):   # 셈은 카드 도구 한 곳
            st, n = bc.loop_state(t.get("memo") or "")
            memo = t.get("memo") or ""
            if st != "막힘" and WAIT.search(ll):   # 다른 창 · 재권님을 기다리는 덜 찬 카드는 안 셈 · 막힘 보고는 기다려도 냄
                continue
            if st == "막힘":
                label = "막힘 보고 — 세 번 돌아도 덜 참"
            elif bc.UNTIL.search(memo) and n % bc.LOOP_MAX == 0:
                label = "진행 보고 — 「해결될 때까지」 · %d번째(멈추지 않음)" % n
            else:
                label = "끝의 정의 덜 참 · %d번째" % n
            out.append((label, t.get("text", "")[:50]))
    out += today_subs(bc, cards, who)
    out += asked_of(bc, cards, who)
    seen = {x[1] for x in out}
    out += [("다음 카드 · " + c, n) for c, n in next_cards(bc, doc, who, cards) if n not in seen]
    if not out:
        out += team_takes(bc, cards, who)
    return sorted(out, key=lambda x: x[0] != "doing")


def team_takes(bc, cards, who):
    """쉬는 세션이 가져갈 팀 몫 카드 — 담당 「<내 자리>의 쉬는 세션」 · 서버 일 카드 뺌 · 내게 걸린 물음이 있으면 없음(루트 「쉬는 세션이 자기 팀 예정 일을 가져간다」 4번).
    다른 이어 갈 카드가 하나라도 있으면 부르지 않는다(쉬는 세션만)."""
    if not hasattr(bc, "TEAM_IDLE"):
        return []
    if any(bc.who_of(t) == who and t.get("column") != "done" and bc.open_question(t.get("memo") or "") for t in cards):
        return []
    teams = bc.my_teams(who, bc.seat_rows()) if hasattr(bc, "my_teams") else set()
    if not teams:
        return []
    out = []
    for t in cards:
        m = bc.TEAM_IDLE.match((bc.who_of(t) or "").strip())
        if not m or t.get("column") not in ("todo", "doing") or m.group(1).strip() not in teams:
            continue
        if bc.server_card(t) and m.group(1).strip() != "서버팀":
            continue
        out.append(("가져갈 팀 일 — `--take`", t.get("text", "")[:50]))
    return out


def judge(text, cb):
    """답 끝이 「없습니다」 인가(▶ 없음 · 걸린 물음 끝줄 아님)."""
    tail = (text or "")[-400:]
    return bool(cb.NONE_RE.search(tail)) and not cb.box_lines(text or "") and not cb.HELD_RE.search(tail)


def held_without_ask(text, cb, bc, doc, who):
    """「답 기다림」 끝줄인데 그 세션 카드에 답이 안 붙은 「묻는 중:」 이 하나도 없다 — 재권님께 걸린 물음이 없는데 그 꼴로 끝냄(12-09).
    「답 기다림」 끝줄은 재권님께 이미 여쭌 물음이 걸려 있을 때만 쓴다(「재권님께 여쭙는 글은 읽기 쉽게」 6번 끝줄)."""
    tail = (text or "")[-400:]
    if not cb.HELD_RE.search(tail) or cb.box_lines(text or ""):
        return False
    return not any(mine(bc, t, who) and t.get("column") != "done" and bc.open_question(t.get("memo") or "")
                   for t in bc.tasks(doc))


def promised(text):
    """답 끝 몇 줄에 「그사이 ○○ 준비합니다」 꼴 — 말한 일은 그 턴 안에 손을 댄다(턴이 끝나면 아무도 안 한다)."""
    tail = re.sub(r"「[^」\n]*」", "", (text or "")[-500:])   # 낫표 안은 인용 — 룰을 설명하며 그 꼴을 든 글은 안 셈(12-09 헛걸림)
    for m in PROMISE.finditer(tail):
        if not NEG.search(m.group(0)):
            return m.group(0)
    return None


def ledger_note(me):
    """작업우선순위 답 끝 — 오늘 말씀 장부에 짝 없는 줄이 있으면 알리기만(막지 않음 · qa 재생 뒤 막기)."""
    try:
        bc = load("board_card", "board-card.py")
        doc, _ = bc.read()
        op, _ = bc.ledger_status(bc.tasks(doc))
    except Exception as e:
        log("%s 장부 못 셈 %s" % (me, type(e).__name__))
        return
    if not op:
        return
    log("%s 장부 짝 없음 %d" % (me, len(op)))
    print(json.dumps({"systemMessage": "[말씀 장부 · 알리기만] 짝 없는 말씀 %d — %s · 줄마다 `python3 tools/board-card.py --pair <번호> \"할 일 <카드> / <하위> | 답해 드림 HH:MM | 답 | 홀딩 <카드> | 몫 없음 — <까닭>\"`"
                      % (len(op), " · ".join("말씀 %d" % n for n, _ in op[:5]))}, ensure_ascii=False))


def main():
    try:
        load("hook_main_copy", "hook_main_copy.py").run_main_copy(__file__)   # 세션 폴더 판이 낡아도 개발 폴더 판으로 돈다
    except Exception:
        pass
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off" or data.get("stop_hook_active"):
        return 0
    try:
        lb = load("session_addr", "session-addr.py").labels() or {}
        me = (lb.get(data.get("session_id") or "") or ("", ""))[0]
    except Exception as e:
        log("이름 못 읽음 %s" % type(e).__name__)
        return 0
    if me == seat_names.seat_who("총관리", ("작업우선순위",)):
        ledger_note(me)                              # 말씀 장부 짝 없는 줄 — 알리기만(문안 temp/개념정의-말씀장부.md · 처음 하루 알리기만)
    if not me or me.startswith("?") or me in SKIP:
        return 0
    try:
        cb = load("confirm_box", "hook-confirm-box.py")
        text = data.get("last_assistant_message") or cb.last_text(data.get("transcript_path") or "") or ""
        said = promised(text)
        maybe_held = bool(cb.HELD_RE.search((text or "")[-400:]))
        if not (said or maybe_held or judge(text, cb)):
            return 0                                 # 보드는 걸릴 꼴일 때만 읽는다 — 턴마다 8765 를 부르지 않게(창구 검토 12-09)
        bc = load("board_card", "board-card.py")
        doc, _ = bc.read()
        held = maybe_held and held_without_ask(text, cb, bc, doc, short(me))
        if not (said or held or judge(text, cb)):
            return 0
        left = left_cards(bc, doc, short(me))
    except Exception as e:
        log("%s 못 셈 %s" % (me, type(e).__name__))
        return 0
    if said:
        log("%s 말로 미룸 — %s" % (me, said))
        reason = ("답 끝에 「%s」 처럼 자기 일을 말로 미루고 턴을 끝냈습니다 — 턴이 끝나면 그 일은 아무도 안 합니다. "
                  "그 일에 지금 손을 대고(첫 도구 호출) 그 결과로 끝내십시오. 정말 다른 답을 기다려야 시작할 수 있으면 무엇을 기다리는지만 적고 "
                  "「그사이 …」 는 빼십시오(룰 「다만 답을 기다리며 멈춰 있지는 않는다」 · 「이어 갈 카드가 남았으면」)." % said)
        print(json.dumps({"decision": "block", "reason": reason} if MODE == "block"
                         else {"systemMessage": "[열린 일 이어 가기 · 알리기만] " + reason}, ensure_ascii=False))
        return 0
    if held and not left:
        left = [("걸린 물음 없음", "답 기다림 끝줄인데 카드에 열린 물음이 없음")]
    if not left:
        return 0
    try:
        today = bc.today_of(bc.tasks(doc))
    except Exception:
        today = None
    if today is not None and short(me) != bc.who_of(today) and not any(short(me) in (x.get("text") or "") for x in today.get("subs") or []):
        log("%s 오늘 우선 중 · 하위 없음 — 다른 카드 이어 가기 안 청함" % me)
        return 0                                     # 오늘 우선 하위를 못 받은 세션은 쉬는 것이 정상(룰북 일하는 방식 「오늘 우선」 2번)
    names = " · ".join("%s 「%s」" % x for x in left[:3])
    log("%s 걸림 %d — %s" % (me, len(left), names))
    reason = ("이어 갈 카드가 남았는데 「지금 답하실 것은 없습니다」 · 걸린 물음 없는 「답 기다림」 으로 끝냈습니다 — %s. 그 일을 이어 가십시오. "
              "다른 일 · 답을 기다리는 것이면 카드를 todo 로 내리고 `--after \"<무엇> 뒤\"` 를 적고, 재권님 답을 기다리면 ▶ 나 「걸린 물음」 끝줄로 끝냅니다 — 물음을 이 턴에 처음 냈으면 끝줄 전에 카드에 `--ask` 를 먼저 적습니다"
              "(룰 「다만 답을 기다리며 멈춰 있지는 않는다」)." % names)
    if MODE == "block":
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": "[열린 일 이어 가기 · 알리기만] " + reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "열린 일 이어 가기 훅", main_copy=__file__))
