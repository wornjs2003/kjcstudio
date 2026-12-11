# -*- coding: utf-8 -*-
# 우리말 이름: 절 가리킴 검사 — 룰 문서 「총칙」 표 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳 · 2026-12-07)
"""문서가 「…」 로 가리키는 절이 **실재하는지** 센다.

    python tools/check-refs.py     맞으면 0, 깨진 것이 있으면 1 + 어디인지 · 못 잼 2

갈래 — 막음(종료 1)과 알림(종료에 안 넣음)을 가른다
    깨짐(룰 문서)    md 글의 「…」 + 절 · 참조 같은 말이 절 제목에 없음 — 막음
    이름표           「룰 「<이름표>」」 가 색인 `.claude/룰색인.json` 에 없고 절 제목에도 없음 — 룰 문서는 막음 · 파이썬 글은 알림 · 색인을 못 읽으면 못 잼(종료 2)
    깨짐(파이썬)     훅 · 도구 파이썬 글(`tools/*.py`)의 「CLAUDE.md 「절」」 · 「룰북 X 「절」」 · 「<파일>.md 「절」」 꼴이 절 제목에 없음 — 알림(인용 · 화면 글 헛걸림을 재 본 뒤 막을지 정함)
    깨짐(룰 책 원천)  `.claude/rulebook` 의 「- <자리> 「절 제목」」 · 「- 룰 「이름표」」 줄이 절 제목(이름표면 색인도)에 없음 — 알림(헛걸림을 재 본 뒤 막을지 정함)
    옮겨짐           가리킨 절이 껍데기(「본문은 … 다」 · 「상세 … 는 룰북 … 다」 한두 줄)뿐이거나 파일 말(CLAUDE.md · 룰북 X)의 파일에 없고 다른 파일에 있음 — 「옮겨짐 — 본문 자리 <파일>」 · 알림

**왜 있나** — 2026-09-22 에 하루 동안 참조가 **다섯 번** 깨졌다. 넷은 절 제목을
바꾸면서, 하나는 **없는 절을 가리키는 문장을 새로 쓰면서** 났다. 가리키는 곳이
사라지면 읽는 쪽은 **그 룰이 없는 줄 안다.**

**두 문서를 함께 본다.** `holdings/CLAUDE.md` 가 루트 절을 가리키는 일이 흔하다 —
한 파일 안만 보면 그것이 전부 위반으로 잡힌다 (만들자마자 그렇게 걸렸다).
"""
import glob
import io
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# **이름을 박지 않는다 — 훑는다** (2026-09-30).
# 전에는 `["CLAUDE.md", "holdings/CLAUDE.md"]` 로 두 이름이 박혀 있었고,
# `holdings/engine/CLAUDE.md` 가 **범위 밖이었다.** 룰이 스킬로 옮겨가면서
# `.claude/skills/*/SKILL.md` 도 룰 문서가 되어 같은 일이 또 날 자리였다.
# 「검사 도구에 대상 값을 박지 않는다」 를 이 도구가 어기고 있었다.
import importlib.util as _ilu
_rm_spec = _ilu.spec_from_file_location("rule_map", os.path.join(os.path.dirname(os.path.abspath(__file__)), "rule_map.py"))
rule_map = _ilu.module_from_spec(_rm_spec); _rm_spec.loader.exec_module(rule_map)   # 지도 덩어리는 본문이 아니다 — strip_map 으로 건너뜀(12-08 작업우선순위 의견 2)

PATTERNS = ["CLAUDE.md", "*/CLAUDE.md", "*/*/CLAUDE.md",
            ".claude/skills/*/SKILL.md",
            # 2026-11-24 루트에서 옮긴 절 — 경로 조건 룰 파일 · 기록 문서(그쪽 절을 가리켜도 실재로 센다)
            ".claude/rules/*.md", ".claude/rule-history.md", ".claude/work/*.md", ".claude/playbook/*.md",
            # 2026-12-08 창구 절차서 — 루트 절을 「…」 로 많이 가리킨다 · 절을 옮기면 그 가리킴이 낡는다(창구 검토 · 하네스 ②)
            ".claude/commands/*.md"]
# 훅 · 도구 글도 절을 가리킨다 — 절을 옮기면 훅이 낡은 자리를 띄운다(계획 docs/일/룰한벌-이름표색인-계획.md ②)
PY_PATTERNS = ["tools/*.py"]
# 룰 책 원천 — 「- <자리> 「절 제목」」 · 「- 룰 「이름표」」 줄로 절을 가리킨다(본문이 아니라 절 자리로 안 셈)
BOOK_PATTERNS = [".claude/rulebook/*.md", ".claude/rulebook/*/*.md", ".claude/rulebook/*/*/*.md"]
SELF = "tools/check-refs.py"   # 이 파일 머리의 꼴 보기는 가리킴이 아니다
# 워크트리는 같은 파일의 사본이라 두 번 세어진다.
SKIP = (".claude/worktrees", "node_modules", "kjcEngine/vendor")
INDEX = ".claude/룰색인.json"
HISTORY = ".claude/rule-history.md"   # 기록은 경위 자리 — 본문 자리로 안 셈


def _glob(patterns):
    out = []
    for pat in patterns:
        for p in sorted(glob.glob(pat)):
            q = p.replace(os.sep, "/")
            if any(s in q for s in SKIP) or q == SELF:
                continue
            if q not in out:
                out.append(q)
    return out


def targets():
    return _glob(PATTERNS)


# 「…」 뒤에 이런 말이 오면 **절을 가리키는 것**으로 본다. 그냥 인용한 것과 가른다.
POINTS = r"(?:절|참조|에 있다|에 적|를 따른다|와 같|그대로다)"
MD_REF = r"「([^」]{6,40})」\s*" + POINTS   # 룰 문서 쪽은 전 꼴 그대로 — 결과를 바꾸지 않는다
# 「…」 안에 「…」 가 한 겹 든 것까지 한 덩어리로 — 「이어 갈 카드가 남았으면 「없습니다」 로 끝내지 않는다」
Q = r"「((?:[^「」\n]|「[^「」\n]*」){4,80})」"
# 파이썬 글 — 파일 이름 바로 뒤 「…」 · 「룰북 X 「…」」 · 「업무 X 「…」」 · 「화면 룰 「…」」 꼴
PY_REF = re.compile(r"([\w./-]*CLAUDE\.md|[\w./가-힣-]+\.md|룰북\s+[가-힣]+(?: 방식)?|업무\s+[가-힣]+|(?:화면|서버|코딩) 룰)\s*" + Q)
# 이름표 — 앞에 낱말이 붙지 않은 「룰 「…」」 (「화면 룰 「…」」 은 파일 가리킴 · 「분리의 룰 「…」」 · 「같은 룰 「…」」 은 인용이라 뺀다)
TAG_REF = re.compile(r"(?<![가-힣A-Za-z0-9] )(?<![가-힣A-Za-z0-9])룰\s?" + Q)
# 껍데기 — 본문이 다른 파일에 있다고만 적은 줄
BOOK_REF = re.compile(r"^- ([가-힣 ]{1,12}?)\s*" + Q, re.M)
SHELL_RE = re.compile(r"(?:상세[^\n]{0,20}는 룰북|본문은)[^\n`]{0,30}`([^`]+\.md)`")
SHELL_MAX = 3   # 껍데기로 보는 본문 줄 수 — 이보다 길면 본문이 있는 절
SHELL_SKIP = re.compile(r"^\s*(?:-\s*\*\*(?:바라보는 기둥|이름표)\*\*|출처 —|경위\()")


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", s)).strip()


def _key(r):
    return _norm(r).split(" (")[0]


def _hint_file(hint, docs):
    """가리킴 앞 파일 말(CLAUDE.md · 룰북 X · 업무 X) → 문서 경로 | None(못 가림 — 전체에서 찾음)."""
    h = hint.replace(" ", "")
    if h.startswith("룰북"):
        cand = ".claude/playbook/%s.md" % h[2:]
    elif h.startswith("업무"):
        cand = ".claude/work/%s.md" % h[2:]
    else:
        cand = {"화면룰": ".claude/rules/screen.md", "서버룰": ".claude/rules/server.md",
                "코딩룰": ".claude/rules/code.md"}.get(h, h)
    return cand if cand in docs else None


def load_sections(docs):
    """문서마다 절 — ([(파일, 제목(정리), 본문 줄)], {파일: 글})."""
    secs, texts = [], {}
    for p in docs:
        try:
            lines = rule_map.strip_map(io.open(p, encoding="utf-8").read().split("\n"))[0]
        except OSError:
            continue
        texts[p] = "\n".join(lines)
        idx = [i for i, l in enumerate(lines) if re.match(r"^#{2,4} ", l)]
        for n, i in enumerate(idx):
            end = idx[n + 1] if n + 1 < len(idx) else len(lines)
            # 굵게·백틱을 뺀 제목. 「**맨 아래**」 처럼 강조가 섞이면 못 찾는다
            secs.append((p, _norm(lines[i].split(" ", 1)[1]), lines[i + 1:end]))
    return secs, texts


def shell_target(body):
    """본문이 껍데기면 본문 자리 파일 | None."""
    real = [l for l in body if l.strip() and not SHELL_SKIP.match(l)]
    if not real or len(real) > SHELL_MAX:
        return None
    for l in real:
        m = SHELL_RE.search(l)
        if m:
            return m.group(1)
    return None


def _read(p):
    try:
        return io.open(p, encoding="utf-8").read()
    except OSError:
        return None


DUP_MIN = 30    # 겹침으로 셀 가장 짧은 줄(공백 접음) — 짧은 줄은 「무엇이 검사하나」 같은 머리 글이 흔히 같다


def unknown_seat_keys(texts):
    """룰 문서 글 속 이름 열쇠 가운데 담당 파일에 없는 것 [(파일, 「{갈래:열쇠}」)] — 담당 이름 읽기를 못 부르면 None(못 잼)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import seat_names
    except ImportError:
        return None
    out = []
    for p, t in texts.items():
        got = seat_names.unknown_keys(t or "")
        if got is None:
            return None
        out += [(p, "{%s:%s}" % kv) for kv in got]
    return out


def root_dup_lines():
    """루트 설명서와 룰북(.claude/playbook)에 글 그대로 같은 줄 [(룰북 파일, 줄)] — 표 · 제목 · 이름표 줄은 뺌 · 루트를 못 읽으면 None."""
    norm = lambda s: re.sub(r"\s+", " ", s.strip())
    skip = lambda s: s.startswith(("|", "#", "```")) or "**이름표**" in s
    root, core = set(), False
    try:
        for l in open("CLAUDE.md", encoding="utf-8"):
            if l.startswith(("<!-- 핵심 줄:", "<!-- /핵심 줄")):
                core = l.startswith("<!-- 핵심 줄:")
                continue
            if not core and len(norm(l)) >= DUP_MIN and not skip(norm(l)):
                root.add(norm(l))                 # 핵심 줄 덩어리는 일부러 둔 복제라 뺌(12-11 루트에서 다 닫힘 · 그 대조 검사는 걷음 — 다시 생기면 이 거름이 받음)
    except OSError:
        return None
    out = []
    for f in sorted(glob.glob(".claude/playbook/*.md")):
        for l in open(f, encoding="utf-8"):
            n = norm(l)
            if len(n) >= DUP_MIN and not skip(n) and n in root:
                out.append((f, n))
    return out


def main():
    docs = targets()
    secs, texts = load_sections(docs)
    heads = [h for _, h, _ in secs]
    moved = set()

    def check_moved(p, shown, key, only):
        """가리킨 절이 모두 껍데기면 옮겨짐(알림) — 파일 말이 있으면 그 파일 절부터 본다.
        파일 말의 파일에 그 절이 없고 다른 파일에 있으면 그 파일이 본문 자리다."""
        hit = [s for s in secs if key in s[1] and s[0] == only] if only else []
        if only and not hit:
            elsewhere = sorted({f for f, h, b in secs if key in h and not shell_target(b) and f != HISTORY})
            if elsewhere:
                moved.add("  %s — %s 옮겨짐 — 본문 자리 %s" % (p, shown, " · ".join(elsewhere)))
                return
        hit = hit or [s for s in secs if key in s[1]]
        tg = [shell_target(b) for _, _, b in hit]
        if hit and all(tg):
            moved.add("  %s — %s 옮겨짐 — 본문 자리 %s" % (p, shown, " · ".join(sorted(set(tg)))))

    bad = refs = 0
    for p, t in texts.items():
        for r in sorted(set(re.findall(MD_REF, t))):
            # **양쪽에서 똑같이 뺀다.** 제목에서만 백틱을 빼고 참조에서 안 빼면
            # 「`0` 이 나오면…」 이 영영 안 맞는다 — 2026-09-22 에 만들자마자 그랬다.
            # 날짜 꼬리(「… (2026-09-18 지시)」)도 떼고 견준다.
            # **줄바꿈을 공백 하나로 편다.** 참조가 두 줄에 걸치는 일이 흔한데
            # 제목은 한 줄이라 그대로 견주면 영영 안 맞는다 — 2026-09-22 에
            # 이 도구가 **자기 버그로 세 번째** 걸렸다.
            refs += 1
            key = _key(r)
            if not any(key in h for h in heads):
                print("  %s — 「%s」 가 절 제목에 없습니다" % (p, r))
                bad += 1
            else:
                check_moved(p, "「%s」" % r, key, None)

    # 파이썬 글 — 처음엔 알리기만(헛걸림을 재 본 뒤 막을지 정함)
    py = _glob(PY_PATTERNS)
    py_texts = {p: t for p, t in ((p, _read(p)) for p in py) if t is not None}
    py_bad, py_refs = [], 0
    for p, t in py_texts.items():
        for hint, r in sorted(set(PY_REF.findall(t))):
            if re.search(r"[\"']\s*\+|\+\s*[\"']", r):
                continue                    # 코드가 글을 이어 붙여 짓는 자리(「경위 — " + 제목 + "」) — 가리킴이 아니다
            py_refs += 1
            key = _key(r)
            if not any(key in h for h in heads):
                py_bad.append("  %s — %s 「%s」 가 절 제목에 없습니다 (알림 · 파이썬)" % (p, hint, r))
            else:
                check_moved(p, "%s 「%s」" % (hint, r), key, _hint_file(hint, docs))

    # 이름표 — 색인에 없고 절 제목으로도 안 맞으면 깨짐(막음). 색인을 못 읽으면 못 잼 — 0 으로 안 냄
    try:
        index = json.load(io.open(INDEX, encoding="utf-8"))
        if not isinstance(index, dict) or not index:
            raise ValueError("빈 색인")
    except (OSError, ValueError) as e:
        index = None
        print("  ⚠️ 이름표 — 색인 %s 를 못 읽었습니다(%s) — 못 잼" % (INDEX, type(e).__name__))
    # 「룰 「제목」」 으로 부르던 옛 꼴이 있어 절 제목으로 맞으면 통과 · 파이썬 쪽은 파이썬 깨짐처럼 알리기만
    tag_bad, tag_note, tag_refs, tag_hit = [], [], 0, 0
    if index is not None:
        for p, t in list(texts.items()) + list(py_texts.items()):
            for r in sorted(set(TAG_REF.findall(t))):
                tag_refs += 1
                if _norm(r) in index:
                    tag_hit += 1
                elif not any(_key(r) in h for h in heads):
                    line = "  %s — 룰 「%s」 가 색인에도 절 제목에도 없습니다" % (p, r)
                    if p in py_texts:
                        tag_note.append(line + " (알림 · 파이썬)")
                    else:
                        tag_bad.append(line)

    # 룰 책 원천 — 처음엔 알리기만(헛걸림을 재 본 뒤 막을지 정함)
    book_bad, book_refs = [], 0
    for p in _glob(BOOK_PATTERNS):
        t = _read(p)
        if t is None:
            continue
        for hint, r in sorted(set(BOOK_REF.findall(t))):
            book_refs += 1
            tag = hint.strip() == "룰"
            ok = any(_key(r) in h for h in heads) or (tag and index is not None and _norm(r) in index)
            if not ok:
                book_bad.append("  %s — %s 「%s」 가 %s에 없습니다 (알림 · 룰 책 원천)"
                                % (p, hint.strip(), r, "색인에도 절 제목" if tag else "절 제목"))

    for line in py_bad + tag_note + book_bad + [m + " (알림)" for m in sorted(moved)] + tag_bad:
        print(line)

    na = "못 잼"
    print()
    print("  룰 문서 깨짐 %d · 가리킴 %d" % (bad, refs))
    print("  파이썬 깨짐 %d(알림) · 가리킴 %d · 파일 %d" % (len(py_bad), py_refs, len(py_texts)))
    print("  룰 책 원천 깨짐 %d(알림) · 가리킴 %d" % (len(book_bad), book_refs))
    print("  옮겨짐 %d(알림)" % len(moved))
    dup = root_dup_lines()
    print("  루트와 룰북에 같은 줄 %s(알림 · 30자 넘는 줄 · 룰 한 벌 — 룰북 쪽을 「루트 「<이름표>」 그대로」 로)" % ("못 잼" if dup is None else len(dup)))
    for f, ln in (dup or [])[:5]:
        print("    %s — %s" % (f, ln[:60]))
    print("  이름표 깨짐 %s · 파이썬 쪽 %s(알림) · 「룰 「…」」 %s · 색인 맞음 %s"
          % ((len(tag_bad), len(tag_note), tag_refs, tag_hit) if index is not None else (na, na, na, na)))
    key_bad = unknown_seat_keys(texts)
    print("  이름 열쇠 깨짐 %s(룰 문서의 「{세션:<열쇠>}」 · 「{팀:<열쇠>}」 가운데 담당 파일에 없는 것)" % ("못 잼" if key_bad is None else len(key_bad)))
    for f, k in (key_bad or [])[:5]:
        print("    %s — %s" % (f, k))
    if bad or tag_bad or key_bad:
        print()
        print("  제목을 바꿨으면 가리키는 곳도 함께 고친다.")
        print("  가리키는 곳이 **본문 굵은 글씨**면 절로 올린다 — 그래야 찾을 수 있다.")
        return 1
    # **「대상 0개」 를 `0` 으로 내지 않는다.** 셀 것이 없어서 나온 `0` 은
    # 「안 봤다」 다. 본 문서와 센 참조 개수를 함께 낸다.
    print("  가리키는 곳이 전부 실재합니다 — 문서 %d개 · 절 %d개 · 가리킴 %d개."
          % (len(texts), len(heads), refs))
    if not texts or not refs or not py_refs or index is None:
        print("  ⚠️ 센 것이 없거나 못 잰 갈래가 있습니다. 범위를 의심하십시오.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
