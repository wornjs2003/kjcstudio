#!/usr/bin/env python3
# 우리말 이름: 담당 이름 읽기 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""자리 이름 → 그 자리 세션 이름 — 담당 파일(docs/자리.json) 한 곳에서 읽는다 · 도구 · 훅이 세션 이름을 박지 않게.

    쓰는 법   sys.path.insert(0, <tools 폴더>); import seat_names
              seat_names.seat_who("총관리", ("작업우선순위",))      → 첫 세션 이름(글)
              seat_names.seat_all("참모", ("토론",))               → 세션 이름 전부(튜플)

    담당 파일을 못 읽거나 · 자리가 없거나 · 그 자리 세션이 비면 옛 값(부르는 쪽이 넘긴 것)을 돌려준다.
    seat_names.fill(글)                                   → 「{세션:<열쇠>}」 · 「{팀:<열쇠>}」 를 지금 이름으로 끼운 글(모르는 열쇠는 그대로)
    seat_names.unknown_keys(글)                           → 담당 파일에 없는 열쇠 목록(가리킴 검사가 막는 재료)

    바꾸는 손은 tools/seat.py(원천) — 이 파일은 읽기만 한다.
"""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

KEY = "열쇠"                       # 자리마다 바뀌지 않는 열쇠 — 도구 · 훅은 이 값으로 부름 · 보이는 이름(「자리」)은 바뀔 수 있음
SEAT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "자리.json")   # 담당 파일 — 자리 → 세션


def seat_all(part, old):
    """자리 열쇠(없으면 보이는 이름) → 그 자리 세션 이름 튜플 — 못 읽음 · 자리 없음 · 세션 빔이면 tuple(old)."""
    try:
        with open(SEAT_FILE, encoding="utf-8") as f:
            rows = json.load(f).get("자리") or []
    except (OSError, ValueError, AttributeError):
        return tuple(old)
    hit = [r for r in rows if isinstance(r, dict) and r.get(KEY) == part] or \
          [r for r in rows if isinstance(r, dict) and not r.get(KEY) and r.get("자리") == part]   # 열쇠 먼저 — 보이는 이름이 바뀌어도 부르는 쪽은 그대로
    for r in hit:
        if r.get("세션"):
            if not isinstance(r["세션"], list) or not all(isinstance(x, str) for x in r["세션"]):
                return tuple(old)          # 세션 칸이 목록이 아니면 옛 이름 — 글자로 쪼개지 않음(qa 시뮬 89164e8)
            return tuple(r["세션"])
    return tuple(old)


def seat_who(part, old):
    """자리 이름 → 그 자리 첫 세션 이름 — 못 읽음 · 자리 없음 · 세션 빔이면 old 의 첫 값."""
    return seat_all(part, old)[0]


SKEY = "세션 열쇠"                 # tools/seat.py 와 같은 칸 — 세션 열쇠 → 지금 세션 이름
KEY_RE = None


def _doc():
    try:
        with open(SEAT_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _name(doc, kind, key):
    """열쇠 → 지금 이름 · 모르면 None. 세션 열쇠 표가 아직 없으면 세션 열쇠는 그 이름 그대로(처음 이름 = 열쇠)."""
    if kind == "세션":
        m = doc.get(SKEY)
        if m is None:
            return key if any(key in (r.get("세션") or []) for r in doc.get("자리") or [] if isinstance(r, dict)) else None
        return m.get(key)
    for r in doc.get("자리") or []:
        if isinstance(r, dict) and (r.get(KEY) == key or (not r.get(KEY) and r.get("자리") == key)):
            return r.get("자리")
    return None


def fill(text):
    """글 속 「{세션:<열쇠>}」 · 「{팀:<열쇠>}」 를 지금 이름으로 — 담당 파일을 못 읽거나 모르는 열쇠는 그대로 둔다(안내 글 재료라 막지 않음)."""
    import re
    doc = _doc()
    if doc is None or "{" not in text:
        return text
    return re.sub(r"\{(세션|팀):([^{}]+)\}", lambda m: _name(doc, m.group(1), m.group(2).strip()) or m.group(0), text)


def unknown_keys(text):
    """글 속 열쇠 가운데 담당 파일에 없는 것 [(갈래, 열쇠)] — 담당 파일을 못 읽으면 None."""
    import re
    doc = _doc()
    if doc is None:
        return None
    return [(k, v.strip()) for k, v in re.findall(r"\{(세션|팀):([^{}]+)\}", text) if _name(doc, k, v.strip()) is None]
