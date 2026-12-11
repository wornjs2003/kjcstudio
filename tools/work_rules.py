# -*- coding: utf-8 -*-
# 우리말 이름: 업무 룰 셈
"""업무 룰 — 룰은 업무 종류별 파일(.claude/work/<업무>.md)에 두고, 그 업무를 시작할 때 넣는다 (2026-12-08 재권님 「응」 ·
「세션별 라기보다는 업무의 종류별로 여야하고 세션은 업무를 시작할때 해당업무의 룰을 읽고 시작하는 방향은 어때?」).

넣는 길 둘 — ① 늘 하는 업무: 루트 CLAUDE.md 「세션 역할 분담」 표의 「늘 하는 업무」 칸 → 시작 훅(tools/hook-work-rules.py)
             ② 카드 업무: 카드의 work 칸 → 카드 도구(tools/board-card.py)가 그 카드를 담당 세션이 진행으로 둘 때 찍는다
업무 목록은 이 폴더의 파일 이름 한 곳이다 — 목록을 따로 두지 않는다(같은 값은 한 곳에만).
본문은 로컬 main 판을 먼저 읽는다 — 세션 폴더가 뒤처져도 최신(「룰 문서는 폴더가 뒤처져도 최신을 읽는다」).
"""
import json
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK_DIR = ".claude/work"
LIMIT = 9700          # 한 번에 넣는 글자 한도 — 훅 글은 1만 자에서 잘린다(공식 hooks) · 머리 줄 몫을 남긴다
SEEN = os.path.join(ROOT, "logs", "work-rules-seen.json")
LOG = os.path.join(ROOT, "logs", "work-rules.log")


def _git(*a):
    try:
        r = subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True, timeout=3)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def names():
    """업무 이름 목록 — main 판 폴더와 이 폴더를 합쳐 센다. 못 읽으면 빈 목록."""
    out = set()
    ls = _git("ls-tree", "--name-only", "main", WORK_DIR + "/")
    for p in (ls or "").split():
        if p.endswith(".md"):
            out.add(os.path.basename(p)[:-3])
    try:
        for f in os.listdir(os.path.join(ROOT, WORK_DIR)):
            if f.endswith(".md"):
                out.add(f[:-3])
    except OSError:
        pass
    return sorted(out)


def body(name):
    """업무 파일 본문 — main 판 · 없으면 폴더 판 · 없으면 None. 룰 글 속 이름 열쇠(「{세션:<열쇠>}」 · 「{팀:<열쇠>}」)는
    여기 한 곳에서 지금 이름으로 끼운다 — 시작 훅 · 카드 도구 두 길이 다 이 본문을 읽는다(qa 검수 걸림 5bd82a0 — 카드 도구 길이 날글)."""
    rel = "%s/%s.md" % (WORK_DIR, name)
    t = _read(rel)
    if t is None:
        return None
    t = t.rstrip() + path_rules(t)
    try:
        import seat_names
        t = seat_names.fill(t)
    except Exception:          # 안내 글 재료라 막지 않음 — 못 부르면 글 그대로
        pass
    return t


def _read(rel):
    """저장소 파일 글 — main 판 · 없으면 폴더 판 · 없으면 None."""
    t = _git("show", "main:" + rel)
    if t is None:
        try:
            t = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        except OSError:
            return None
    return t


PATH_HEAD = "함께 넣는 경로 룰:"
# 2026-12-11 구멍 3 — 파일을 안 여는 일(그림 · 검수 · 배분)에는 경로 룰(.claude/rules/*.md)이 안 실린다 · 업무 파일 머리(앞 여덟 줄)에
# 「함께 넣는 경로 룰: screen.md 「총칙 — 화면」 · code.md 「총칙 — 코딩 기본」」 꼴로 적으면 그 절만 업무 본문 뒤에 붙인다
# (재권님 「구멍 넷을 먼저 메우고 검증하고 줄이고 검증한다」 15:16 · 안 temp/토론-루트설명서-줄이기안.md 3절)


def section(text, title):
    """룰 글에서 제목에 title 이 든 절 — 머리 줄부터 같은 단 이상의 다음 머리 앞까지 · 없으면 None."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        m = re.match(r"^(#{2,4}) ", ln)
        if m and title in ln:
            lv, out = len(m.group(1)), [ln]
            for l2 in lines[i + 1:]:
                m2 = re.match(r"^(#{1,4}) ", l2)
                if m2 and len(m2.group(1)) <= lv:
                    break
                out.append(l2)
            return "\n".join(out).rstrip()
    return None


def path_rules(text):
    """업무 파일 머리의 「함께 넣는 경로 룰」 줄 → 붙일 글(앞 빈 줄 포함) · 줄이 없으면 빈 글 · 못 찾은 절은 「못 넣음」 한 줄(0 으로 안 냄)."""
    out = []
    for ln in text.split("\n")[:8]:
        if not ln.startswith(PATH_HEAD):
            continue
        for m in re.finditer(r"([\w.-]+\.md)\s*「([^」]+)」", ln[len(PATH_HEAD):]):
            rel = ".claude/rules/%s" % m.group(1)
            src = _read(rel)
            sec = section(src, m.group(2)) if src else None
            if sec is None:
                out.append("[함께 넣는 경로 룰] 못 넣음 — %s 「%s」 절을 못 찾음 · 읽기 도구(Read)로 여십시오" % (rel, m.group(2)))
            else:
                out.append("[함께 넣는 경로 룰 · %s 「%s」] — 이 업무는 그 파일을 안 열어도 이 절을 따른다\n%s" % (rel, m.group(2), sec))
    return ("\n\n" + "\n\n".join(out)) if out else ""


def standing(session):
    """세션 이름 → 늘 하는 업무 목록. 플레이북 4장 자리 표(main 판)의 「늘 하는 업무」 칸에서 읽고, 그 표에 없으면 루트 「세션 역할 분담」 표(옮기는 동안) · 못 읽으면 None."""
    got = None
    for rel in ("docs/플레이북.md", "CLAUDE.md"):
        doc = _git("show", "main:" + rel)
        if doc is None:
            try:
                doc = open(os.path.join(ROOT, rel), encoding="utf-8").read()
            except OSError:
                continue
        got = _standing_in(doc, session)
        if got:
            return got
    return got


def _standing_in(doc, session):
    """표 글 한 벌에서 그 세션 줄의 「늘 하는 업무」 칸 — 줄이 없으면 빈 목록."""
    col = name_col = None
    for ln in doc.split("\n"):
        if not ln.startswith("|"):
            col = None if not ln.strip() else col
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if "늘 하는 업무" in cells:
            col = cells.index("늘 하는 업무")
            name_col = cells.index("세션") if "세션" in cells else 0   # 플레이북 4장은 세션이 셋째 칸 · 루트 표는 첫 칸
            continue
        if col is None or len(cells) <= max(col, name_col):
            continue
        who = re.findall(r"`([^`]+)`", cells[name_col])
        if session and session in who:
            return [w.strip() for w in re.split(r"[·,]", cells[col]) if w.strip() and not w.strip().startswith(("—", "-"))]
    return []


INCLUDE_HEAD = "함께 넣는 업무:"
FULL_HEAD = "함께 넣는 업무(본문까지):"
# 2026-12-08 재권님 「저장해서 거기를 바라보게」 · 「응 이거부터 해줘」 — 「함께 넣는 업무」 는 시작 글에 자리만 싣는다(본문은 그 일을 할 때 Read).
# 본문까지 실어야 하는 업무 파일은 머리를 FULL_HEAD 꼴로 적는다 — 창구 합치기와옮기기(창구 검토 — 늘 하는 업무 본문이 문맥에서 빠지면 안 됨)
_POINTED = []


def expand(items):
    """업무 파일 머리의 「함께 넣는 업무(본문까지): a · b」 는 본문까지 펼치고 · 「함께 넣는 업무: a · b」 는 자리만(_POINTED)에 모은다."""
    out = []
    del _POINTED[:]
    def add(n, full=True):
        if n in out:
            return
        if not full:
            if n not in _POINTED:
                _POINTED.append(n)
            return
        if n in _POINTED:
            _POINTED.remove(n)
        out.append(n)
        for ln in (body(n) or "").split("\n")[:8]:
            for head, f in ((FULL_HEAD, True), (INCLUDE_HEAD, False)):
                if ln.startswith(head):
                    for m in re.split(r"[·,]", ln[len(head):]):
                        if m.strip():
                            add(m.strip(), f)
    for n in items:
        add(n)
    return out


def pointed():
    """바로 앞 expand 가 자리만 남긴 업무들 — 시작 훅이 한 줄로 낸다."""
    return list(_POINTED)


def paged(items, budget=LIMIT, expand_it=True):
    """[(쪽 글, [그 쪽에 든 업무])] — 시작 훅은 쪽마다 따로 등록돼 쪽마다 1만 자 몫을 받는다.
    expand_it=False 면 펼치지 않는다(카드 도구가 이미 받은 것을 빼고 부를 때 — 빠진 것이 되살아나지 않게)."""
    out, cur, names, used = [], [], [], 0
    for n in (expand(items) if expand_it else list(items)):
        b = body(n)
        if b is None:
            cur.append("[업무 룰 · %s] 못 넣음 — 파일 없음(%s/%s.md) · 업무 이름을 확인하십시오" % (n, WORK_DIR, n))
            continue
        piece = "[업무 룰 · %s] %s/%s.md — 이 업무를 하는 동안 따른다\n%s" % (n, WORK_DIR, n, b.strip())
        if len(piece) > budget:
            # 한 파일이 한 쪽을 넘으면 줄 경계에서 나눠 쪽마다 싣는다 — 「넘침 — Read」 한 줄만 넣으면 본문이 문맥에 안 든다
            if cur:
                out.append(("\n\n".join(cur), names))
                cur, names, used = [], [], 0
            parts = split_body(n, b.strip(), budget)
            out.extend((part, []) for part in parts[:-1])
            cur, names, used = [parts[-1]], [n], len(parts[-1])   # 마지막 쪽은 뒤 업무와 한 쪽에 — 쪽(설정 등록 수)을 아낀다
            continue
        if used + len(piece) > budget and cur:
            out.append(("\n\n".join(cur), names))
            cur, names, used = [], [], 0
        cur.append(piece)
        names.append(n)
        used += len(piece)
    if cur:
        out.append(("\n\n".join(cur), names))
    return out


def split_body(name, text, budget=LIMIT):
    """한 쪽을 넘는 업무 본문 → 쪽 글 목록 — 절 머리(「#」) 앞을 먼저, 없으면 빈 줄 · 줄 끝에서 끊는다. 쪽마다 「(N/M)」 머리."""
    room = budget - 120                              # 쪽 머리 줄 몫
    chunks, cur = [], []
    size = 0
    for line in text.split("\n"):
        while len(line) > room:                      # 한 줄이 쪽보다 긴 드문 경우 — 글자로 자른다
            if cur:
                chunks.append("\n".join(cur))
                cur, size = [], 0
            chunks.append(line[:room])
            line = line[room:]
        heading = line.startswith("#") and size > room * 2 // 3   # 절 머리는 쪽 셋에 둘을 넘겼으면 새 쪽에서 시작
        if cur and (size + len(line) + 1 > room or heading):
            chunks.append("\n".join(cur))
            cur, size = [], 0
        cur.append(line)
        size += len(line) + 1
    if cur and "\n".join(cur).strip():
        chunks.append("\n".join(cur))
    m = len(chunks)
    return ["[업무 룰 · %s (%d/%d)] %s/%s.md — 이 업무를 하는 동안 따른다%s\n%s"
            % (name, i + 1, m, WORK_DIR, name, "" if i == 0 else " · 앞 쪽에서 이어짐", c) for i, c in enumerate(chunks)]


def pages(items, budget=LIMIT, expand_it=True):
    return [t for t, _ in paged(items, budget, expand_it)]


def emit(items, budget=LIMIT):
    """업무 본문을 한도 안에서 이어 붙인 글 · 넘치면 「넘침 — Read」 줄(못 넣음을 0 으로 안 냄)."""
    out, used = [], 0
    for n in items:
        b = body(n)
        if b is None:
            out.append("[업무 룰 · %s] 못 넣음 — 파일 없음(%s/%s.md) · 업무 이름을 확인하십시오" % (n, WORK_DIR, n))
            continue
        head = "[업무 룰 · %s] %s/%s.md — 이 업무를 하는 동안 따른다" % (n, WORK_DIR, n)
        if used + len(b) + len(head) > budget:
            out.append("[업무 룰 · %s] 넘침 — 읽기 도구(Read)로 %s/%s.md 를 여십시오" % (n, WORK_DIR, n))
            continue
        out.append(head + "\n" + b.strip())
        used += len(b) + len(head)
    return "\n\n".join(out)


def _locked(fn):
    """기록 파일을 잠그고 읽고-고치고-쓰기 — 재부팅 뒤 여러 창이 한꺼번에 뜰 때 서로 덮지 않게(qa 시뮬 · 20 중 4 만 남음)."""
    import fcntl
    try:
        os.makedirs(os.path.dirname(SEEN), exist_ok=True)
        with open(SEEN + ".lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                d = json.load(open(SEEN, encoding="utf-8"))
            except Exception:
                d = {}
            r = fn(d)
            _save(d)
            return r
    except Exception:
        return None


def seen(session, reset=False):
    """이 세션이 이번 문맥에 받은 업무 목록(set) — 시작 훅이 비우고, 카드 도구가 한 업무를 한 번만 찍게."""
    def f(d):
        if reset:
            d[session] = []
        return set(d.get(session) or [])
    return _locked(f) or set()


def mark(session, items):
    def f(d):
        d[session] = sorted(set(d.get(session) or []) | set(items))
    _locked(f)


def _save(d):
    try:
        os.makedirs(os.path.dirname(SEEN), exist_ok=True)
        json.dump(d, open(SEEN, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass


def log(line):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M"), line))
    except Exception:
        pass
