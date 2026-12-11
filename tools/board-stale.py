# -*- coding: utf-8 -*-
"""멈춘 카드 셈 — 「받은 지시는 끝나거나 재권님이 거두실 때까지 보드에 살아 있다」(2026-11-11 지시 — 「응 만들어」).

    python3 tools/board-stale.py                     담당별로 멈춘 카드를 낸다 (0 없음 · 1 있음 · 2 못 봄)
    python3 tools/board-stale.py --who <담당>         그 담당만
    python3 tools/board-stale.py --standing "<카드 제목 일부>" [-]
                                                     영구 카드(절차서 · 상시 업무) 표시 — (ㄷ) 에서 뺀다 · - 면 표시를 지운다

**무엇을 세나 — 셋**
    (ㄱ) 답 없는 「묻는 중:」 이 STALE_DAYS 일 넘게 남은 카드
    (ㄴ) doing 인데 메모 줄 수가 STALE_DAYS 일 넘게 안 늘어난 카드
    (ㄹ) 담당 하나에 doing 둘 이상인데 그중 하루 넘게 메모가 안 늘어난 카드 · (ㅁ) [미배분] · 담당 없음인데 doing (12-08)
    (ㄷ) doing · review 카드인데 그 카드의 커밋(「커밋 <해시>」 줄 — post-commit 이 적는 꼴)이 이미 origin/main 에 든 카드 — 끝났는데 안 닫힘. 마지막 커밋 줄 뒤에 검수 줄 말고 다른 메모가 붙었으면 뺀다(일이 이어짐)
         창구가 옮겨 심은 것은 `cherry picked from commit <해시>` 줄로 거슬러 찾는다(세션 해시만 보면 영영 안 걸린다 · 창구 11-11 잼)
    (ㅈ) 마지막 줄이 「뒤에 진행:」 인데 뒤가 사슬 차례 낱말(AFTER_STEPS — 끝 보고 · 검수 · 대조)이면 미룸이 아니라 차례 — 하루 넘게 메모가 안 늘면 셈
    (ㅇ) 막음 걸림 줄(「검수 걸림 … <해시>」)에 같은 해시의 재현 줄(「재현(<세션>) <해시> 됨 | 안 됨」)이 없음 — 첫 셈에 이미 있던 걸림 줄은 바탕으로 담고 안 냄
    (ㅋ) 열린 카드 제목이 끝난 카드 · 끝난 하위 제목에 통째로 들거나 SAME_RATIO 넘게 닮음(「—」 뒤 토막이 다르면 다른 몫) — 한 일이 두 집(구멍 1) · 닫거나 남은 몫 한 줄
    (ㅊ) 커밋 줄도 검수 줄도 없는데 검수 칸 — 커밋 없는 결과는 진행 칸 + 「검수 대기(qa)」 로 둔다(업무 검수 「업무 흐름 — 3-2번」)
    마지막 메모 줄에 「홀딩」 이나 「뒤에 진행:」 이 있으면 뺀다 — 재권님이 미루신 것이다 · 다만 (ㅈ) 의 차례 낱말이면 안 뺌

**며칠인가는 이 도구가 쌓은 기록으로 센다.** 메모 줄에는 시각만 있고 날짜가 없다. updatedAt 은 열 옮김 · 훅 해시 적기로도
바뀌어 쓰지 않는다(작업우선순위 검토). 그래서 돌 때마다 카드별 메모 줄 수 · 열린 물음을 `logs/board-stale.json` 에 남기고,
값이 바뀐 날을 센다. **기록이 아직 없는 카드는 「첫 셈 · 어림」 이다** — 그때만 updatedAt 을 어림으로 쓰고 그렇게 적는다.

**「지시하신 일」 가름** — 메모에 재권님 말씀 인용(「재권님 … 「…」」 꼴)이 있으면 지시로 센다. 없는 doing · review 는 「지시인지 못 가름」
으로 따로 낸다 — 0 으로 내지 않는다. [미배분] todo 는 세션이 스스로 찾은 것이라 (ㄷ) 만 본다.

**돌리는 쪽** — 작업우선순위가 아침 한 번 돌려 담당 세션에 돌린다. 닫을지 · 이어 갈지는 그 세션 · 재권님이 정한다.
이 도구는 카드를 고치지 않는다(--standing 표시만 예외).
"""
import difflib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STALE_DAYS = 2                      # 이 날 수를 넘게 안 움직이면 멈춘 것으로 센다 — 한 곳
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "logs", "board-stale.json")
HASH = re.compile(r"커밋\s+([0-9a-f]{7,12})\b")   # 커밋 뒤 훅이 적는 「커밋 <해시>」 줄만 — 덧말 · 검수 통과 줄에 인용한 남의 해시는 안 센다(개발2 11-11 · 손 안 댄 todo 가 걸렸다)
ORDER = re.compile(r"재권님[^「\n]{0,40}「")          # 재권님 말씀 인용 — 「재권님 「…」」 · 「재권님(창) 「…」」
JAM = re.compile(r"검수 걸림(?:\(막음\))?\s*(?:\([^)]*\)\s*)?([0-9a-f]{7,12})\b")   # 막음 걸림 줄 — 덧 · 알림은 「걸림」 낱말을 안 씀
REPRO = re.compile(r"재현\([^)]+\)\s*([0-9a-f]{7,12})\s*(됨|안 됨)")   # 재현 줄 꼴 — 「재현(<낸 쪽이 아닌 세션>) <해시> 됨 | 안 됨」 (「검수해」 정의 표 더하는 셋 1번)
JAM_BASE = "_jam_base"              # 장치 들기 전에 이미 있던 걸림 줄 — 첫 셈에 담아 두고 안 낸다(옛 줄은 위반이 아니라 목록)


def _board():
    spec = importlib.util.spec_from_file_location("board_card", os.path.join(ROOT, "tools", "board-card.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _lines(memo):
    return [x for x in (memo or "").split("\n") if x.strip()]


AFTER_STEPS = ("끝 보고", "검수", "대조")   # 「뒤에 진행:」 뒤 이 낱말은 재권님 미룸이 아니라 사슬 차례 — 빼지 않고 셈(구멍 2 · 토론 문서 2절)


def _after_step(memo):
    """마지막 줄이 「뒤에 진행:」 이고 그 뒤에 사슬 차례 낱말이 있으면 그 낱말 · 아니면 None."""
    ls = _lines(memo)
    if not ls or "뒤에 진행:" not in ls[-1]:
        return None
    rest = ls[-1].split("뒤에 진행:", 1)[1]
    # 토막마다 — 「재권님」 이 든 토막의 낱말은 재권님 말씀 기다림이라 차례가 아니다(「재권님 검수 답 뒤」 헛걸림 · 구멍 16)
    for part in re.split(r"[·,—]|\s/\s", rest):
        if "재권님" in part:
            continue
        hit = next((w for w in AFTER_STEPS if w in part), None)
        if hit:
            return hit
    return None


SAME_KEY = 16                       # 이보다 짧은 제목(띄어쓰기 · 꾸밈표 뺀 글자 수)은 안 셈 — 짧으면 헛걸림이 늚
SAME_RATIO = 0.8                    # 같은 일로 볼 제목 닮음(0~1)
TAIL_DIFF = 0.6                     # 두 제목 다 「—」 뒤 토막이 있고 그 닮음이 이보다 낮으면 다른 몫(「— 서버 몫 / 기록 몫」) — 닮음 하나로는 못 가름(qa 재생 12-11)


def _title_key(text):
    """카드 · 하위 제목의 견줄 꼴 — 앞 대괄호 꼬리표 · 띄어쓰기 · 꾸밈표를 뺌."""
    return re.sub(r"[\s·「」()\[\]]+", "", re.sub(r"^(\[[^\]]+\]\s*)+", "", text or ""))


AREA = re.compile(r"(\S+)\s*구역")   # 몫 카드 제목의 구역 이름 — 「—」 뒤 토막에서만 셈


def _tail_key(text):
    """제목 「—」 뒤 토막의 견줄 꼴 — 없으면 빈 글."""
    t = re.sub(r"^(\[[^\]]+\]\s*)+", "", re.sub(r"^하위: ", "", text or ""))
    return _title_key(t.partition("—")[2])


def _same_work(text, k, other, d):
    """열린 카드 제목(text · 견줄 꼴 k)과 끝난 쪽(other · d)이 같은 일인가 — 통째로 듦 · 뒤 토막이 다르면 다른 몫 · 그 밖은 닮음."""
    if k in d:
        return True
    a1, a2 = AREA.findall((text or "").partition("—")[2]), AREA.findall((other or "").partition("—")[2])
    if a1 and a2 and set(a1) != set(a2):
        return False                     # 뒤 토막이 구역 이름만 다른 몫 카드(「홀딩스 구역」 ↔ 「보드 구역」)는 다른 일 — qa 덧 d98202e
    t1, t2 = _tail_key(text), _tail_key(other)
    if t1 and t2 and difflib.SequenceMatcher(None, t1, t2).ratio() < TAIL_DIFF:
        return False
    return difflib.SequenceMatcher(None, k, d).ratio() >= SAME_RATIO


def _done_keys(bc, tasks):
    """끝난 카드와 끝난 하위 항목의 (견줄 꼴, 보일 이름) — 장부 카드는 뺌."""
    out = [(_title_key(t.get("text")), t.get("text") or "") for t in tasks if t.get("column") == "done" and not bc.is_ledger(t)]
    for t in tasks:
        for sb in t.get("subs") or []:
            if sb.get("done"):
                out.append((_title_key(sb.get("text")), "하위: " + (sb.get("text") or "")))
    return out


def _paused(memo):
    ls = _lines(memo)
    if not ls or _after_step(memo):
        return False
    return "홀딩" in ls[-1] or "뒤에 진행:" in ls[-1]


def _main_sets():
    """origin/main 의 커밋 해시(전부) · 옮겨 심은 원본 해시. 못 읽으면 None."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "origin/main", "--format=%H%x00%b%x01"],
                             capture_output=True, text=True, timeout=30)
        if out.returncode:
            return None
    except Exception:
        return None
    full, picked = [], set()
    for rec in out.stdout.split("\x01"):
        if "\x00" not in rec:
            continue
        h, body = rec.strip().split("\x00", 1)
        full.append(h)
        for src in re.findall(r"cherry picked from commit ([0-9a-f]{7,40})", body):
            picked.add(src)
    return full, picked


def _in_main(h, sets):
    full, picked = sets
    return any(x.startswith(h) for x in full) or any(x.startswith(h) for x in picked)


def _is_commit(h):
    r = subprocess.run(["git", "-C", ROOT, "cat-file", "-t", h], capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "commit"


def cmd_standing(key, off):
    bc = _board()

    def change(doc):
        hits = [t for t in bc.tasks(doc) if key in t.get("text", "")]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), key))
        if off:
            hits[0].pop("standing", None)
        else:
            hits[0]["standing"] = True
        bc.touch(hits[0])
    try:
        bc.apply(change)
    except bc.Unseen as e:
        print("보드를 못 봤다(%s)" % e)
        return 2
    print("영구 카드 표시 %s: %s" % ("지움" if off else "함", key))
    return 0


DESIGN_OK = re.compile(r"(?m)^\s*(?:\d\d:\d\d\s+)*답:\s*(?:응|가|좋아|맞아)")   # 그림 물음에 받은 「응」 — 디자인 카드의 (ㅅ) 셈
PLAN = re.compile(r"계획:? ?`?(docs/일/[^\s·`]+?\.md)")   # 「계획 docs/…」 · 「계획: docs/…」 · 백틱 꼴(qa 시뮬 12-09)


def _plan_state(rel):
    """계획 문서 머리 「상태」 칸 글 — 못 읽으면 빈 글. 옛 자리에 없으면 끝 폴더 같은 이름을 한 번 더 본다(옮긴 뒤 카드 메모가 옛 경로 — qa 시뮬 12-09)."""
    for r in (rel, "docs/일/끝/" + os.path.basename(rel)):
        try:
            t = open(os.path.join(ROOT, r), encoding="utf-8").read(3000)
        except Exception:
            continue
        m = re.search(r"- \*\*상태\*\* — (.+)", t)
        return m.group(1) if m else ""
    return ""


def main(argv):
    if "--standing" in argv:
        i = argv.index("--standing")
        key = argv[i + 1] if i + 1 < len(argv) else ""
        if not key:
            sys.exit("--standing 에 카드 제목 일부를 주십시오")
        return cmd_standing(key, "-" in argv[i + 2:])
    only = None
    if "--who" in argv:
        i = argv.index("--who")
        only = argv[i + 1] if i + 1 < len(argv) else ""
    bc = _board()
    try:
        doc, _ = bc.read()
    except bc.Unseen as e:
        print("보드를 못 봤다(%s) — 멈춘 카드를 못 셌다. 0 이 아니다" % e)
        return 2
    sets = _main_sets()
    today = time.strftime("%Y-%m-%d")
    try:
        state = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        state = {}
    new_state, found = {}, {}
    commit_ok = {}
    first_jam = JAM_BASE not in state                # 첫 셈 — 지금 있는 걸림 줄은 다 바탕으로 담고 안 낸다
    jam_base, jam_seen = set(state.get(JAM_BASE) or []), set()

    done_keys = _done_keys(bc, bc.tasks(doc))
    doing_n = {}
    for t in bc.tasks(doc):
        if t.get("column") == "doing":
            w = bc.who_of(t) or "(담당 없음)"
            doing_n[w] = doing_n.get(w, 0) + 1
    for t in bc.tasks(doc):
        col = t.get("column") or "todo"
        if col == "done":
            continue
        cid = t.get("id") or t.get("text", "")
        memo = t.get("memo") or ""
        n = len(_lines(memo))
        ask = bc.open_question(memo)
        old = state.get(cid)
        rough = old is None
        if rough:                                     # 첫 셈 — updatedAt 로 어림
            u = t.get("updatedAt") or t.get("createdAt") or 0
            since = time.strftime("%Y-%m-%d", time.localtime(u / 1000)) if u else today
            ent = {"n": n, "since": since, "ask": ask, "ask_since": since if ask else None}
        else:
            ent = dict(old)
            if n != old.get("n"):
                ent["n"], ent["since"] = n, today
            if ask != old.get("ask"):
                ent["ask"], ent["ask_since"] = ask, (today if ask else None)
        new_state[cid] = ent
        jam_seen.update(x.strip() for x in _lines(memo) if JAM.search(x))   # 거르기 전에 — 첫 셈 바탕이 담당 거르기에 안 빠지게
        who = bc.who_of(t) or "(담당 없음)"
        if only is not None and who != only:
            continue
        if _paused(memo):
            continue
        days = lambda d: (time.mktime(time.strptime(today, "%Y-%m-%d")) - time.mktime(time.strptime(d, "%Y-%m-%d"))) / 86400
        why = []
        if ask and ent.get("ask_since") and days(ent["ask_since"]) > STALE_DAYS:
            why.append("(ㄱ) 답 없는 물음 %d일 — %s" % (days(ent["ask_since"]), ask[:60]))
        if col == "doing" and days(ent["since"]) > STALE_DAYS:
            why.append("(ㄴ) 메모 %d일 안 늘어남" % days(ent["since"]))
        step = _after_step(memo)
        if step and col != "done" and days(ent["since"]) >= 1:
            why.append("(ㅈ) 「뒤에 진행: … %s」 에서 %d일 멈춤 — 그 차례를 맡은 쪽이 줍거나 카드에 까닭" % (step, days(ent["since"])))
        # (ㄹ) 담당 하나에 doing 둘 이상인데 그중 하루 넘게 안 움직인 것 · (ㅁ) [미배분] 인데 doing — 알리기만
        # (12-08 작업우선순위 제안 · 재권님 「담당은 정해졌는데 진행이 안 되는 것 확인 · 재발 방지까지」 — 그날 미배분 doing 넷 27일 · qa 둘 5일 · 개념정의 셋)
        if col == "doing" and doing_n.get(who, 0) >= 2 and days(ent["since"]) >= 1 and not (ask and STALE_DAYS < days(ent.get("ask_since") or today)):
            why.append("(ㄹ) 진행 중 %d장 중 하나 · %d일 안 움직임 — 지금 하는 것 하나만 두고 todo + --after" % (doing_n[who], days(ent["since"])))
        if col == "doing" and who in ("미배분", "(담당 없음)"):
            why.append("(ㅁ) 담당 없이 진행 중 — 배분하거나 todo 로")
        # (ㅂ) 계획 문서는 끝났는데 카드가 안 닫힘 — 묶음 ⑧ 셋째 장치(재권님 「응」 12-09 15:05) · 「큰 일은 계획 문서 하나 + 카드 하위 항목으로」 · 알리기만
        for pl in PLAN.findall(memo):
            if _plan_state(pl).startswith("끝남"):   # 「살아 있음 — 아직 안 끝남」 헛걸림 막음(qa 시뮬 12-09)
                why.append("(ㅂ) 계획 문서 %s 는 「끝남」 인데 카드가 %s — 닫거나 계획 머리를 고친다" % (pl, col))
        # (ㅅ) 디자인 카드가 그림 「응」 을 받았는데 그 카드를 가리키는 만드는 카드가 없음 — 「디자인 일 흐름」 7번 · 알리기만
        if t.get("work") == "디자인" and DESIGN_OK.search(memo):
            key = re.sub(r"^(\[[^\]]+\]\s*)+", "", t.get("text") or "")[:20]
            if key and not any(key in (o.get("memo") or "") for o in bc.tasks(doc) if o is not t):
                why.append("(ㅅ) 그림 「응」 을 받았는데 이 카드를 가리키는 만드는 카드가 없음 — 작업우선순위가 만드는 카드(첫 줄에 이 카드 · 「응」 시각 · 보기 주소)")
        # (ㄷ) 은 doing · review 만 · 마지막 「커밋 …」 줄 뒤에 「검수 통과」 가 아닌 메모가 붙었으면 뺀다 — 「남은 것: …」 처럼 일이 이어지는 카드 ·
        # 본 일은 main 에 가고 남은 하위로 todo 에 내린 카드가 날마다 다시 떴다(qa 11-11 시뮬 · 33 중 약 10)
        ls = _lines(memo)
        last = max((i for i, x in enumerate(ls) if HASH.search(x)), default=None)
        tail_ok = last is not None and all("검수 통과" in x or "검수 걸림" in x or re.search(r"열 \w+ → \w+", x) for x in ls[last + 1:])
        if sets and not t.get("standing") and col in ("doing", "review") and tail_ok:
            hs = []
            for h in dict.fromkeys(HASH.findall(memo)):
                if h not in commit_ok:
                    commit_ok[h] = _is_commit(h)
                if commit_ok[h]:
                    hs.append(h)
            if hs and all(_in_main(h, sets) for h in hs):
                why.append("(ㄷ) 적힌 커밋 %d개가 다 main 에 듦 — 끝났는데 열이 %s" % (len(hs), col))
        # (ㅇ) 막음 걸림 줄에 같은 해시의 재현 줄이 없음 — 「검수해」 정의 표 더하는 셋 1번(2026-12-10 · 재권님 「이거대로 해. 다만 더하는셋 도 만들어야해」) · 알리기만
        repro = {h for h, _ in REPRO.findall(memo)}
        for x in _lines(memo):
            m = JAM.search(x)
            if not m or re.search(r"검수 통과|확인\(", x[:m.start()]):   # 통과 · 대조 줄 안에 인용된 걸림은 안 셈(qa 시뮬 12-10)
                continue
            if first_jam or x.strip() in jam_base or m.group(1) in repro:
                continue
            why.append("(ㅇ) 막음 걸림 %s 에 재현 줄 없음 — 검수 둘 중 다른 쪽이 「재현(<세션>) %s 됨 | 안 됨」" % (m.group(1), m.group(1)))
        # (ㅋ) 같은 일이 끝난 카드 · 끝난 하위에 있음 — 한 일이 두 집(구멍 1) · 통째로 듦 또는 닮음 SAME_RATIO 이상 · 알리기만
        if col in ("todo", "doing") and not bc.is_ledger(t):
            k = _title_key(t.get("text"))
            twin = next((w for d, w in done_keys if len(k) >= SAME_KEY and w != t.get("text") and _same_work(t.get("text"), k, w, d)), None)
            if twin:
                why.append("(ㅋ) 같은 일이 끝난 쪽에 있음 「%s」 — 이 카드를 닫거나 남은 몫 한 줄" % twin[:50])
        # (ㅊ) 커밋 줄도 검수 줄도 없는데 검수 칸 — 커밋 없는 결과는 검수 칸에 두지 않는다(업무 검수 「업무 흐름 — 3-2번」 · 구멍 8) · 알리기만
        if col == "review" and not HASH.search(memo) and not re.search(r"검수 (통과|걸림)", memo):
            why.append("(ㅊ) 커밋 줄 · 검수 줄 없이 검수 칸 — 끝 보고를 내고 닫거나, qa 를 기다리면 진행 칸 + 마지막 줄 「검수 대기(qa)」 로")
        if not why:
            continue
        kind = "지시" if ORDER.search(memo) else ("스스로 찾음" if col == "todo" else "지시인지 못 가름")
        found.setdefault(who, []).append((kind, col, t.get("text", "")[:70], why, rough))

    for t in bc.tasks(doc):                       # (ㅂ) 둘째 — 카드는 done 인데 계획 문서가 끝 폴더(docs/일/끝/) 밖 · 머리가 「살아 있음」
        if t.get("column") != "done":
            continue
        for pl in PLAN.findall(t.get("memo") or ""):
            if not pl.startswith("docs/일/끝/") and os.path.exists(os.path.join(ROOT, pl)):
                who = bc.who_of(t) or "(담당 없음)"
                if only is None or who == only:
                    found.setdefault(who, []).append(("지시인지 못 가름", "done", t.get("text", "")[:70],
                                                      ["(ㅂ) 카드는 done 인데 계획 문서 %s 가 끝 폴더 밖 — docs/일/끝/ 로 옮기고 머리 「끝남」" % pl], False))

    new_state[JAM_BASE] = sorted(jam_base | jam_seen) if first_jam else sorted(jam_base)
    try:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(new_state, f, ensure_ascii=False)
        os.replace(tmp, STATE)
    except Exception as e:
        print("기록을 못 남겼다(%s) — 다음 셈도 어림이 된다" % type(e).__name__)

    print("멈춘 카드 — %s · 기준 %d일 넘게 · 보드 8765%s" % (time.strftime("%m-%d %H:%M"), STALE_DAYS,
          "" if sets else " · ⚠ origin/main 을 못 읽어 (ㄷ) 은 못 셌다"))
    if not found:
        print("  없음")
        return 0
    for who in sorted(found, key=lambda w: -len(found[w])):
        rows = found[who]
        print("\n[%s] %d장" % (who, len(rows)))
        for kind, col, title, why, rough in sorted(rows, key=lambda r: r[0] != "지시"):
            print("  · %s · %s · %s%s" % (kind, col, title, " · 첫 셈(어림)" if rough else ""))
            for w in why:
                print("      %s" % w)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
