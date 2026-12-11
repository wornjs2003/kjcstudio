# -*- coding: utf-8 -*-
# 우리말 이름: 확인란 훅 — 룰 문서 「총칙」 표 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳 · 2026-12-07)
"""본문에서 묻고 맨 아래 확인란이 없는 답을 턴 끝에서 잡는다 — Stop 훅 (2026-10-06 지시).

재권님 말씀 — 「물어볼 때는 줄(────)로 감싸는 게 아니었나? 개념정의한테 훅으로 만들어 달라고 해」
(16:3x · 주식페이지_개발2 창). 그 세션 답 둘이 본문 「… 은 검수 뒤에 따로 여쭙겠습니다」 로 끝나고 확인란이 없었다.
룰은 룰 「재권님이 확인하실 것은 맨 아래에 둔다」 — 그 절의 「무엇이 검사하나」 가 이것이다.

판정 — 마지막 답 하나만 본다.
  확인란이 있다 — 답 끝쪽에 「────」 / ▶ 줄 / 「────」 (코드블록 밖) → 통과
  걸린 물음 끝줄이 있다 — 「────」 / 「답 기다림(HH:MM …)」 줄 / 「────」 → 본문 「여쭙겠습니다」 는 알림으로 통과(룰 그 절 2번) · 본문 새 물음(ASK)은 막음(끝줄은 옛 물음)
  「지금 답하실 것은 없습니다」 가 있다 → 통과 (물을 것이 없다는 것을 끝줄로 보인다 · 작업우선순위 의견)
  그 밖에 본문에 묻는 말(ASK)이 있다 → 막는다. 확인란이 없는 답에서는 「여쭙겠습니다」 도 묻는 말로 센다
    — 확인란이 있는 답의 「그 다음에 여쭙겠습니다」 는 「하나만 둔다」 를 지키는 알림이라 그대로 둔다(창구 의견)
  세지 않는 자리 — 코드블록 · 백틱 · 「 」 · 표 칸(| 로 시작하는 줄) · ▶ 줄. 남의 물음을 옮겨 적은 경우가 많다

함께 잡는 것 — 확인란 ▶ 줄의 백틱 없는 http · 코드블록 안에 든 ▶ 줄(그 안은 주소가 안 눌린다).

잰 값(16:5x · qa 재생 · 최종 답 8,205) — 걸림 520 · 오탐 ≈140 중 125 가 「여쭙겠습니다」 —
그것은 설계대로다(확인란 없는 답의 「여쭙겠습니다」 는 묻는 것 · 재권님 승인). 놓침 167(「갈까요?」 꼴)은 물음표 꼴로 더했다. 「원하시면 말씀해 주십시오」 처럼 애매한 것도 섞이는데
확인란을 두거나 「지금 답하실 것은 없습니다」 를 적으면 통과한다.

같은 턴에 두 번 막지 않는다(`stop_hook_active`). `KJC_CONFIRM_HOOK=block|look|off` — 기본은 알리기만.

되풀이 갈래(2026-12-03 재권님 「여러번 말하는것도 여기 새 룰에 넣어줄래」 → 「응 해」) — 룰 「재권님이 확인하실 것은 맨 아래에 둔다」(11-09)의 검사.
  2026-12-08 막기로 넓힘(재권님 「똑같은걸 여러번 물어보는거 안되도록 룰에 추가해. 말로만 안한다고 하지말고」 → 문안에 「해」) —
  ① 메시지 턴(다른 세션 메시지 · 작업 알림만으로 시작 · 재권님 말씀이 섞이면 말씀 턴)의 ▶ 가 짧은 꼴이거나 앞 답 ▶ 와 같은 물음 → 막음
  ② 말씀 턴의 ▶ 가 앞 답 ▶ 를 통째로 다시 씀 · 짧은 꼴인데 같은 물음이 앞 ▶ 에 이미 두 번 → 막음
  같은 물음 셈 — 공백 · 기호를 뺀 글이 같음(짧은 꼴은 「—」 뒤 물음 글로) · 스무 글자 넘으면 앞 ▶ 안에 든 것도. 앞 ▶ 는 기록 끝 4MB 의 답들.
  알리기만 — 「걸린 물음」 끝줄인데 이 세션 열린 --ask 0 · ▶ 줄의 「위 … 줄 · 위 명령 · 위 문안」.
  잰 것(12-07 기록 다섯 재생) — 메시지 턴 26 · 말씀 턴 3. `KJC_REPEAT_HOOK=block|look|off` — settings 가 block 으로 부른다.

주소 갈래 — 「답 기다림」 끝줄 물음과 같은 이 세션 열린 물음(카드 「묻는 중:」)이 http 주소를 들었는데 답에 그 주소가 하나도 없으면 막음
  (룰 「재권님이 확인하실 것은 맨 아래에 둔다」 1번 · 스위치는 되풀이 갈래와 같음). 짝(모바일 · 데스크탑)은 주소 꼴 훅 몫이라 하나만 있어도 지나간다.
"""
import json
import os
import re
import sys
from urllib.parse import unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook_guard  # noqa: E402 — 엄격 스위치 · 파일 다시 읽기(훅 고장 감싸개)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
try:
    import hook_retry as _retry          # 막는 글 끝 한 줄(12-01 · 「재권님께 여쭙는 글은 읽기 쉽게」 6번)
except Exception:
    _retry = None

MODE = os.environ.get("KJC_CONFIRM_HOOK", "look")
NONE = "지금 답하실 것은 없습니다"
NONE_RE = re.compile(r"답하실\s*(것|일)\s*[은이]?\s*없")   # 「지금 재권님이 답하실 것은 없습니다」 처럼 낱말이 끼어도(qa 재생 10건)
ASK = re.compile(r"할까요|하시겠습니까|될까요|맞습니까|괜찮을까요|좋을까요|드릴까요|볼까요|넘길까요"
                 r"|말씀해 주십시오|정해 주십시오|골라 주십시오|주시겠습니까"
                 r"|[가-힣]+까요\s*[?？]")    # 「갈까요?」 · 「합칠까요?」 — 동사를 하나씩 적으면 구멍이 난다(qa 재생 놓침 167)
LATER = re.compile(r"여쭙겠습니다|여쭈겠습니다")
RULE = re.compile(r"[─━]{4,}")
FENCE = re.compile(r"```.*?```", re.S)
ARROW = "▶"


def body(t):
    """세지 않는 자리를 뺀 본문."""
    t = FENCE.sub("", t)
    t = re.sub(r"`[^`\n]*`", "", t)
    t = re.sub(r"「[^」]*」", "", t)
    t = re.sub(r"[\"“][^\"”\n]*[\"”]", "", t)     # 큰따옴표 인용도 남의 말(qa 재생 9건)
    return "\n".join(l for l in t.splitlines()
                     if not l.lstrip().startswith("|") and ARROW not in l and not HELD_HEAD.match(l.strip()))


def box_lines(t):
    """코드블록 밖의 확인란 ▶ 줄들 — 위 줄이 「────」 이고 아래 몇 줄 안에 「────」 가 있는 것."""
    L = [l.strip() for l in FENCE.sub("", t).splitlines() if l.strip()]
    out = []
    for i, l in enumerate(L):
        if ARROW in l and i and RULE.fullmatch(L[i - 1]) and any(RULE.fullmatch(x) for x in L[i + 1:i + 4]):
            out.append(l)
    return out


def check_run():
    """이 세션의 열린 손일 물음을 「재는 명령」 으로 재서 닫는다 — tools/board-card.py --check-run 한 곳(2026-12-08 재권님 「응」).
    닫은 카드 이름 목록 · 못 돌면 빈 목록(막지 않는다)."""
    import subprocess
    try:
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "board-card.py"), "--check-run"],
                           capture_output=True, text=True, timeout=8)
        return [l.split("—", 1)[1].strip()[:30] for l in r.stdout.splitlines() if l.strip().startswith("닫음")]
    except Exception:
        if hook_guard.STRICT:
            raise
        return []


def held_lines(t, boxed=True):
    """「답 기다림(HH:MM …)」 줄들 — boxed 면 위 줄이 「────」 이고 아래 몇 줄 안에 「────」 가 있는 것만."""
    L = [l.strip() for l in FENCE.sub("", t).splitlines() if l.strip()]
    return [l for i, l in enumerate(L) if HELD_HEAD.match(l) and (not boxed or (
        i and RULE.fullmatch(L[i - 1]) and any(RULE.fullmatch(x) for x in L[i + 1:i + 4])))]


def judge(t):
    """걸리면 이유 목록."""
    why = []
    boxes = box_lines(t)
    for f in FENCE.findall(t):
        if ARROW in f:
            why.append("확인란이 코드블록 안에 있습니다 — 그 안은 주소가 안 눌립니다. 「────」 를 글자로 직접 적습니다")
            break
    for l in boxes:
        if re.search(r"https?://", re.sub(r"`[^`\n]*`", "", l)):
            why.append("확인란의 주소가 백틱으로 안 감싸였습니다 — `http://…` 꼴로")
            break
    if held_lines(t, boxed=False) and not held_lines(t):
        why.append("「답 기다림(…)」 줄은 위아래를 「────」 줄로 감쌉니다 — 재권님께 묻는 말이라 줄이 있어야 합니다")
    if not boxes and not NONE_RE.search(t):
        b = body(t)
        # 감싼 「답 기다림」 끝줄도 끝 자리 — 그 답의 「여쭙겠습니다」 는 알림(룰 2번) · 본문 새 물음은 끝줄이 옛 물음이라 그대로 셈
        m = ASK.search(b) or (None if held_lines(t) else LATER.search(b))
        if m:
            why.append("본문에서 묻는데(「%s」) 맨 아래 확인란이 없습니다" % m.group(0))
    return why


def last_text(path):
    hook_guard.need_file(path)
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (1 << 20)))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") != "assistant" or r.get("isSidechain") or r.get("isApiErrorMessage"):
            continue
        m = r.get("message") or {}
        if m.get("model") == "<synthetic>":
            continue
        t = [b.get("text", "") for b in m.get("content") or [] if isinstance(b, dict) and b.get("type") == "text"]
        if any(x.strip() for x in t):
            return "\n".join(t)
    return ""


REPEAT_MODE = os.environ.get("KJC_REPEAT_HOOK", "look")
SHORT = re.compile(r"앞서.{0,40}그대로입니다")
PEER = re.compile(r"<cross-session-message|<task-notification|Another Claude session sent a message")
PEER_BLOCK = re.compile(r"<(cross-session-message|task-notification|system-reminder)\b.*?</\1>", re.S)
# 걸린 물음 끝 — 줄(────) 둘로 감싸고 ▶ 대신 「답 기다림(HH:MM · 카드 …) — <물음 한 줄>」 (2026-12-08 14:3x 재권님 「응」 — 묻는 말이면 줄이 있어야 ·
# 그 전 꼴 「걸린 물음(…) — … · 새로 답하실 것은 없습니다」 는 묻는지 알리는지 안 갈렸다). ▶ 가 없어 확인란 · 되풀이 셈에는 안 든다
HELD_HEAD = re.compile(r"^답\s*기다림\s*\(\s*\d{1,2}:\d{2}")
HELD_RE = re.compile(r"(?m)^\s*답\s*기다림\s*\(\s*\d{1,2}:\d{2}")       # 현황판 · 빈 창 알림 · 이어 가기 훅이 함께 쓴다
# 옛 꼴 둘 — 「걸린 물음 하나(…) — 새로 답하실 …」 · 「걸린 물음(…) — <물음> · 새로 답하실 …」 → 새 꼴로 고치게 막는다
HELD_OLD_RE = re.compile(r"걸린\s*물음.{0,400}새로\s*답하실")
POINT = re.compile(r"(?<!맨)(?<!맨\s)위\s*(?:[가-힣0-9]+\s*)?(?:줄|명령|문안)")


def _text_of(r):
    c = (r.get("message") or {}).get("content")
    if isinstance(c, str):
        return c
    return "\n".join(b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") == "text")


def _rows(path):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (4 << 20)))
            rows = []
            for line in f.read().decode("utf-8", "ignore").splitlines():
                hook_guard.need_file(path)
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
        return rows
    except OSError:
        return None


def _wake_mark():
    """세션 밖 주기 작업(tools/wake-sessions.py)이 넣는 줄의 머리 — 그 줄로 시작한 턴은 재권님 말씀이 아니라 메시지 턴이다. 못 읽으면 걸리지 않는 글."""
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("wake_sessions", os.path.join(os.path.dirname(os.path.abspath(__file__)), "wake-sessions.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.WAKE_MARK
    except Exception:
        return "\0"


def turn_info(path):
    """(턴 갈래, 앞 답들의 ▶ 줄 목록) — 갈래는 「말씀」 · 「메시지」 · None(못 읽음).
    재권님 말씀으로 시작한 턴만 말씀 턴 · 다른 세션 메시지 · 작업 알림만으로 시작한 턴은 메시지 턴 · 섞이면 말씀 턴(룰 2번)."""
    rows = _rows(path)
    if not rows:
        return None, []
    # 턴 시작 — 뒤에서부터 사람 · 메시지 줄을 모으다가 앞 턴의 끝 답(stop_reason end_turn)에서 멈춘다.
    # 마지막 user 줄 하나만 보면 말씀 턴 한가운데 끼어든 세션 메시지를 턴 시작으로 읽는다(qa 시뮬 12-08 ③ — 지난 기록 518번).
    # 그림을 읽으면 들어오는 「[Image: …」 줄 · 훅이 돌려보낸 글은 턴 시작이 아니다(④). 훅에 막힌 답도 end_turn 이라 그 뒤 되돌림 글이 있으면 넘어간다
    texts, start, skip_end = [], None, False
    for i in range(len(rows) - 1, -1, -1):
        r = rows[i]
        if r.get("isSidechain"):
            continue
        if r.get("type") == "assistant":
            m = r.get("message") or {}
            sr = m.get("stop_reason")
            ended = sr == "end_turn" or (sr is None and _text_of(r).strip()
                                          and not any(isinstance(b, dict) and b.get("type") == "tool_use" for b in m.get("content") or []))
            if ended and m.get("model") != "<synthetic>":
                if skip_end:
                    skip_end = False
                    continue
                if texts:
                    break
            continue
        if r.get("type") != "user":
            continue
        t = _text_of(r)
        if not t.strip():
            continue
        lt = t.lstrip()
        if lt.startswith("Stop hook feedback"):
            skip_end = True
            continue
        if lt.startswith("[Image"):
            continue
        texts.append(t)
        start = i
    if start is None:
        return None, []
    kind = "메시지"
    for t in texts:
        rest = PEER_BLOCK.sub("", t).strip() if PEER.search(t) else t.strip()
        if rest and not rest.startswith("Another Claude session sent a message") and not rest.startswith(_wake_mark()):
            kind = "말씀"                                  # 재권님 말씀이 하나라도 섞이면 말씀 턴(룰 2번)
            break
    prev = []
    for r in rows[:start]:
        if r.get("type") == "assistant" and not r.get("isSidechain") and (r.get("message") or {}).get("model") != "<synthetic>":
            x = _text_of(r)
            if ARROW in x:
                prev.extend(box_lines(x))
    return kind, prev


def norm(l):
    """같은 물음 셈 — 공백 · 기호를 뺀 글."""
    return re.sub(r"[^0-9A-Za-z가-힣]", "", l)


def question_of(l):
    """짧은 꼴이면 「—」 뒤 물음 글 · 아니면 줄 그대로."""
    if SHORT.search(l) and "—" in l:
        return l.split("—", 1)[1]
    return l


SPEECH_SAME = []      # (12-08 「나」 뒤 말씀 턴 통째는 막음 · 이 목록은 쓰지 않으나 main 이 읽어 둠)


def repeated(text, path):
    """룰 「재권님이 확인하실 것은 맨 아래에 둔다」(12-08) — 막을 까닭 | None.
    ① 메시지 턴 — ▶ 가 짧은 꼴이거나 앞 답 ▶ 와 같은 물음
    ② 말씀 턴 — 앞 답 ▶ 를 통째로 다시 씀 · 같은 물음이 앞 ▶ 에 이미 두 번(짧은 꼴 포함)"""
    if not path:
        return None
    boxes = box_lines(text)
    if not boxes:
        return None
    kind, prev = turn_info(path)
    if kind is None:
        return None
    pn = [norm(question_of(p)) for p in prev]
    SPEECH_SAME.clear()
    notes_out = SPEECH_SAME
    for l in boxes:
        q = norm(question_of(l))
        if not q:
            continue
        seen = sum(1 for p in pn if p and p == q)       # 막는 셈은 문안대로 「공백 · 기호를 뺀 글이 같음」 만(작업우선순위 대조 12-08 — 「안에 듦」 은 문안 밖이었다)
        inside = sum(1 for p in pn if p and p != q and len(q) >= 20 and q in p)
        if kind == "메시지":
            if SHORT.search(l):
                return "다른 세션 메시지 · 작업 알림 턴에 짧은 꼴을 냈습니다", l
            if seen:
                return "다른 세션 메시지 · 작업 알림 턴에 앞서 여쭌 물음을 다시 냈습니다", l
            if inside:
                notes_out.append(l)                         # 앞 ▶ 안에 든 글 — 알리기만
        else:
            if not SHORT.search(l) and seen:
                # 말씀 턴 통째도 막는다(재권님 「나」 12-08 12:4x) — 「고쳐」 뒤 새 그림은 물음 글에 무엇을 고쳤는지 적어 글이 달라진다
                return ("말씀 턴에 앞서 여쭌 물음을 통째로 다시 냈습니다 — 걸린 물음이면 끝줄을 줄로 감싼 「답 기다림(HH:MM · 카드 <제목 일부>) — <물음 한 줄>」(HH:MM 은 처음 여쭌 시각을 date 로 잰 숫자) 로, "
                        "「고쳐」 뒤 새 그림이면 물음 글에 「<앞 그림>에서 <무엇>을 고침 · 그림 <새 주소>」 를 적어 주십시오"), l
            if SHORT.search(l) and seen >= 2:
                return "같은 물음이 앞 확인란에 이미 두 번 있습니다(짧은 꼴은 다른 이야기 뒤 첫 턴 한 번만)", l
    return None


def held_without_ask():
    """「걸린 물음」 끝줄인데 이 세션 열린 --ask 가 0 이면 True · 못 읽으면 None."""
    try:
        import importlib.util
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(here, "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        doc, _ = bc.read()
        me = bc.label_of(bc.session_name() or "")
        if not me:
            return None
        n = sum(1 for t in bc.tasks(doc) if bc.who_of(t) == me and t.get("column") != "done"
                and bc.open_question(t.get("memo") or ""))
        return n == 0
    except Exception as e:     # 알림 재료라 막지 않고 그 알림만 빠짐 — 빠진 것은 기록 한 줄(작업우선순위 검토)
        hook_guard.note_skip("확인란 훅", "열린 물음 셈 못 함 · %s %s" % (type(e).__name__, why_unseen(e)))
        return None


def why_unseen(e):
    """보드를 못 읽은 까닭 글 — 보드 도구가 지은 글(Unseen)만 붙인다 · 다른 예외 글은 비밀이 섞일 수 있어 안 적음(룰 「예외·오류 문구가 밖으로 나가면 가림을 거친다」)."""
    return str(e)[:80] if type(e).__name__ == "Unseen" else ""


def held_question(l):
    """「답 기다림(…) — <물음>」 줄의 물음 글 · 「—」 가 없으면 빈 글."""
    tail = l.split(")", 1)[-1]
    return tail.split("—", 1)[1].strip() if "—" in tail else ""


SAME_MIN = 12   # 줄여 쓴 끝줄을 같은 물음으로 셀 가장 짧은 글자 수(공백 · 기호 뺌)


def same_q(a, b):
    """같은 물음 — 공백 · 기호를 뺀 글이 같거나, 짧은 쪽이 열두 글자 넘고 긴 쪽 안에 듦(끝줄은 물음을 줄여 쓴다 · 견주는 쪽이 이 세션 물음뿐이라 되풀이 셈의 스무 자보다 낮춤)."""
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    s, g = sorted((a, b), key=len)
    return s == g or (len(s) >= SAME_MIN and s in g)


def my_questions():
    """(닫힌 물음 [(물음, 답)], 열린 물음 [물음], 다른 창 답이 짝지은 물음 [(물음, 답)]) — 이 세션 카드 · 넣기 기록에서. 못 읽으면 None."""
    try:
        import importlib.util
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(here, "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        doc, _ = bc.read()
        me = bc.label_of(bc.session_name() or "")
        if not me:
            return None
        closed, opened = [], []
        for t in bc.tasks(doc):
            if bc.who_of(t) != me:
                continue
            q = None
            for ln in (t.get("memo") or "").split("\n"):
                m = bc.ASK_HEAD.match(ln)
                if not m:
                    continue
                if m.group(1) == "묻는 중":
                    q = m.group(2).strip()
                elif q:
                    closed.append((q, m.group(2).strip()))
                    q = None
            o = bc.open_question(t.get("memo") or "") if t.get("column") != "done" else None
            if o:
                opened.append(o)
        return closed, opened, relayed_answers(bc, me, here)
    except Exception as e:     # 막는 재료라도 못 읽으면 막지 않고 기록만(열린 물음 셈과 같은 꼴)
        hook_guard.note_skip("확인란 훅", "닫힌 물음 셈 못 함 · %s %s" % (type(e).__name__, why_unseen(e)))
        return None


def relayed_answers(bc, me, here):
    """다른 창 답 넣기 기록에서 이 세션 물음에 짝지은 답 [(물음, 답)] — 짐작 표시 줄은 뺌 · 못 읽으면 빈 목록."""
    logs = os.environ.get("KJC_IDLE_LOGDIR") or os.path.join(os.path.dirname(here), "logs")
    out = []
    try:
        with open(os.path.join(logs, bc.RELAY_LOG), encoding="utf-8") as f:
            lines = f.readlines()[-400:]
    except OSError:
        return out
    for line in lines:
        try:
            rec = json.loads(line.split("\t", 1)[1])
        except (IndexError, ValueError):
            continue
        if rec.get("kind") == "답" and not rec.get("guess"):
            out += [(p.get("q") or "", rec.get("text") or "") for p in rec.get("pairs") or [] if p.get("who") == me]
    return out


def held_answered(text):
    """룰 「재권님이 확인하실 것은 맨 아래에 둔다」 의 닫힌 물음 갈래 — (막을 (까닭, 물음) | None, 알릴 글 | None).
    막음 — 끝줄 물음이 이 세션 카드의 닫힌 물음(답 줄이 붙음)과 같고 열린 물음과는 다름.
    알리기만 — 다른 창 답이 짝지은 물음과 같음(짝은 그 창 열린 물음 전부라 짐작이 섞임)."""
    qs = [q for q in (held_question(l) for l in held_lines(text)) if q]
    if not qs:
        return None, None
    got = my_questions()
    if not got:
        return None, None
    closed, opened, relayed = got
    for q in qs:
        if any(same_q(q, o) for o in opened):
            continue
        hit = next(((c, a) for c, a in reversed(closed) if same_q(q, c)), None)
        if hit:
            return ("이미 답하신 물음을 「답 기다림」 으로 다시 냈습니다 — 카드에 붙은 답: 「%s」. 그 끝줄을 빼고, 남은 물음이 없으면 「%s」 로 끝냅니다 · 같은 물음을 다시 여쭐 일이면 먼저 카드에 `--ask` 로 다시 엽니다"
                    % (hit[1][:40], NONE), q), None
        hit = next(((c, a) for c, a in reversed(relayed) if same_q(q, c)), None)
        if hit:
            return None, ("이 「답 기다림」 물음은 재권님이 다른 창에서 답하셨을 수 있습니다(답 「%s」) — 넣어 드린 다른 창 답을 보고, 답이면 카드에 "
                          "`python3 tools/board-card.py \"<카드>\" --answer \"<답>\"` 로 닫고 끝줄에서 뺍니다\n  · %s" % (hit[1][:40], q[:80]))
    return None, None


URL_RE = re.compile(r"https?://[^\s`'\"」)>\]]+")


PIC_RE = re.compile(r"https?://[^\s`'\"」)>\]]+?(?:보기\.html|\.png)")   # 그림 주소 — 보기 페이지 · 찍은 그림


def _all_text(r):
    """한 줄의 글 — 글 칸과 도구 결과 칸 둘 다(일하는 중 온 세션 메시지는 도구 결과 안에 실려 온다)."""
    c = (r.get("message") or {}).get("content")
    if isinstance(c, str):
        return c
    out = []
    for b in c or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text":
            out.append(b.get("text", ""))
        elif b.get("type") == "tool_result":
            cc = b.get("content")
            out.append(cc if isinstance(cc, str) else " ".join(x.get("text", "") for x in cc or [] if isinstance(x, dict)))
    return "\n".join(out)


def relayed_pics(path):
    """이 턴(앞 턴 끝 답 뒤)에 다른 세션 메시지로 받은 그림 주소 목록 — 못 읽으면 빈 목록.
    뒤에서 읽다가 사람 쪽 줄을 하나라도 지난 뒤 만나는 끝 답이 앞 턴의 끝(그 전 끝 답은 지금 끝내는 이 답)."""
    got, seen_user = [], False
    for r in reversed(_rows(path) or []):
        if r.get("isSidechain"):
            continue
        m = r.get("message") or {}
        if r.get("type") == "assistant":
            if seen_user and m.get("stop_reason") == "end_turn" and m.get("model") != "<synthetic>":
                break
            continue
        if r.get("type") == "user":
            seen_user = True
            for blk in re.findall(r"<cross-session-message\b.*?</cross-session-message>", _all_text(r), re.S):
                got += PIC_RE.findall(blk)
    return list(dict.fromkeys(got))


def _board_card():
    import importlib.util
    spec = importlib.util.spec_from_file_location("board_card_r", os.path.join(os.path.dirname(os.path.abspath(__file__)), "board-card.py"))
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    return bc


def is_relay_seat():
    """이 세션이 총관리 자리(그림을 재권님께 나르는 자리)인가 — 담당 파일에서 · 못 읽으면 False."""
    try:
        import seat_names
        return (_board_card().session_name() or "") in seat_names.seat_all("총관리", ("작업우선순위",))
    except Exception as e:      # 알림 재료라 막지 않고 그 알림만 빠짐
        hook_guard.note_skip("확인란 훅", "자리 못 읽음 · %s" % type(e).__name__)
        return False


def pics_not_passed(text, path):
    """디자인 일 흐름 ③ — 총관리 자리가 이 턴에 받은 그림 주소를 답에 하나도 안 드렸으면 그 주소 목록 · 아니면 빈 목록(알리기만)."""
    pics = relayed_pics(path) if path else []
    if not pics:
        return []
    plain = unquote(text)
    if any(unquote(u) in plain for u in pics):
        return []
    return pics if is_relay_seat() else []


def held_missing_link(text):
    """걸린 물음을 다시 낼 때 보실 주소 — 끝줄 물음과 같은 이 세션 열린 물음(카드 「묻는 중:」)이 http 주소를 들고 있는데
    이 답 어디에도 그 주소가 하나도 없으면 (물음, 주소 목록) · 아니면 None.
    하나만 있어도 지나간다 — 모바일 · 데스크탑 짝은 주소 꼴 훅이 본다(둘이 서로 다른 주소를 요구해 부딪히지 않게)."""
    qs = [q for q in (held_question(l) for l in held_lines(text)) if q]
    if not qs:
        return None
    got = my_questions()
    if not got:
        return None
    for q in qs:
        o = next((o for o in got[1] if same_q(q, o)), None)
        urls = [u.rstrip(".,·") for u in URL_RE.findall(o or "")]
        plain = unquote(text)                    # 한글 파일 이름이 퍼센트로 풀린 꼴도 같은 주소로(qa 시뮬 덧)
        if urls and not any(unquote(u) in plain for u in urls):
            return q, urls
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off" or data.get("stop_hook_active"):
        return 0
    text = data.get("last_assistant_message") or last_text(data.get("transcript_path") or "")
    why = judge(text or "")
    notes = []
    closed = check_run()
    if closed:
        notes.append("재권님 손일 물음이 재는 명령으로 닫혔습니다(" + " · ".join(closed) + ") — 다음 답부터 그 물음은 「답 기다림」 에서 뺍니다"
                     "(「재권님이 확인하실 것은 맨 아래에 둔다」 8번 손일 줄)")
    if REPEAT_MODE != "off":
        try:
            rep = repeated(text or "", data.get("transcript_path") or "")
        except Exception:
            rep = None
        if rep:
            msg = ("룰 「재권님이 확인하실 것은 맨 아래에 둔다」 — %s.\n"
                   "  걸린 물음은 ▶ 로 다시 내지 않습니다. 확인란 대신 끝줄을 줄로 감싼 「답 기다림(HH:MM · 카드 <제목 일부>) — <물음 한 줄>」(HH:MM 은 처음 여쭌 시각을 date 로 잰 숫자) 로 바꿉니다"
                   "(그 줄 하나만 고칩니다).\n  · %s" % (rep[0], rep[1][:80]))
            if REPEAT_MODE == "block" and not why:
                print(json.dumps({"decision": "block", "reason": _retry.add(msg) if _retry else msg}, ensure_ascii=False))
                return 0
            if not why:
                notes.append(msg)
            else:
                why.append("같은 물음 되풀이 — " + rep[1][:60])
    if SPEECH_SAME and not why:
        notes.append("앞서 여쭌 물음과 같은 ▶ 를 다시 냈습니다 — 재권님이 고치라 하신 뒤 다시 보여 드리는 물음이면 그대로 둡니다 · 그저 걸린 물음이면 "
                     "▶ 대신 끝줄 줄로 감싼 「답 기다림(HH:MM · 카드 <제목 일부>) — <물음 한 줄>」(HH:MM 은 처음 여쭌 시각을 date 로 잰 숫자)(룰 「재권님이 확인하실 것은 맨 아래에 둔다」)\n  · " + SPEECH_SAME[0][:80])
    tail_line = next((l.strip() for l in reversed((text or "").splitlines()) if l.strip()), "")   # 끝줄만 — 본문에서 옛 꼴을 「 」 로 든 것은 안 센다
    if not why and HELD_OLD_RE.search(tail_line) and not tail_line.startswith("「"):
        msg = ("룰 「재권님이 확인하실 것은 맨 아래에 둔다」 — 걸린 물음 끝줄이 옛 꼴입니다. 「새로 답하실 것은 없습니다」 를 빼고 "
               "위아래를 「────」 줄로 감싼 「답 기다림(HH:MM · 카드 <제목 일부>) — <물음 한 줄>」(HH:MM 은 처음 여쭌 시각을 date 로 잰 숫자) 로 고칩니다(그 줄만)")
        if REPEAT_MODE == "block":
            print(json.dumps({"decision": "block", "reason": _retry.add(msg) if _retry else msg}, ensure_ascii=False))
            return 0
        notes.append(msg)
    if not why and REPEAT_MODE != "off" and HELD_RE.search((text or "")[-1500:]):
        stop, note = held_answered(text or "")
        if stop:
            msg = "룰 「재권님이 확인하실 것은 맨 아래에 둔다」 — %s(그 줄만 고칩니다).\n  · %s" % (stop[0], stop[1][:80])
            if REPEAT_MODE == "block":
                print(json.dumps({"decision": "block", "reason": _retry.add(msg) if _retry else msg}, ensure_ascii=False))
                return 0
            notes.append(msg)
        elif note:
            notes.append(note)
        miss = held_missing_link(text or "")
        if miss:
            msg = ("룰 「재권님이 확인하실 것은 맨 아래에 둔다」 1번 — 걸린 물음을 다시 낼 때 보실 주소가 빠졌습니다. 카드 물음에 든 주소를 "
                   "끝줄 바로 위에 한 줄로 함께 냅니다(백틱 · 그 줄만 더함):\n  · %s\n  · 물음: %s"
                   % (" · ".join("`%s`" % u for u in miss[1][:3]), miss[0][:60]))
            if REPEAT_MODE == "block":
                print(json.dumps({"decision": "block", "reason": _retry.add(msg) if _retry else msg}, ensure_ascii=False))
                return 0
            notes.append(msg)
    if not why and HELD_RE.search((text or "")[-1500:]) and held_without_ask():
        notes.append("「답 기다림」 줄인데 보드에 이 세션의 열린 물음(--ask)이 없습니다 — 처음 여쭐 때 "
                     "`python3 tools/board-card.py \"<카드>\" --ask \"<물음>\"` 로 적어야 현황판이 「답 기다림」 으로 그립니다")
    if not why:
        for l in box_lines(text or ""):
            m = POINT.search(re.sub(r"`[^`\n]*`", "", l))
            if m:
                notes.append("확인란이 화면 밖을 가리킵니다(「%s」) — 그 줄이 이 답에 없으면 재권님이 못 찾으십니다. 무엇인지 한 마디로 쓰거나 ▶ 바로 위에 함께 냅니다" % m.group(0))
                break
    if not why:
        try:
            pics = pics_not_passed(text or "", data.get("transcript_path") or "")
        except Exception as e:  # 알림 재료라 막지 않음 — 빠짐 기록만
            hook_guard.note_skip("확인란 훅", "그림 나르기 셈 못 함 · %s" % type(e).__name__)
            pics = []
        if pics:
            notes.append("받은 그림 주소를 재권님께 드리지 않았습니다 — 업무 디자인 「디자인 일 흐름」(그림이 오면 링크를 드림) · 그림을 보셔야 할 일이면 그 주소를 답에 함께 냅니다:\n  · "
                         + " · ".join("`%s`" % u for u in pics[:3]))
    if notes and not why:
        print(json.dumps({"systemMessage": "\n".join(notes)}, ensure_ascii=False))
        return 0
    if not why:
        return 0
    reason = ("룰 「재권님이 확인하실 것은 맨 아래에 둔다」. 재권님이 답하실 것은 답 맨 아래 한 자리에\n"
              "────────────────────────────\n▶ 묻는 말 한 줄\n────────────────────────────\n"
              "으로 둡니다. 물을 것이 없으면 끝에 「%s」 한 줄을 적습니다.\n" % NONE
              + "\n".join("  · " + w for w in why))
    if MODE == "block":
        print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "확인란 훅"))
