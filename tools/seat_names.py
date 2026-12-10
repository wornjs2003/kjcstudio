#!/usr/bin/env python3
# 우리말 이름: 담당 이름 읽기 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""자리 이름 → 그 자리 세션 이름 — 담당 파일(docs/자리.json) 한 곳에서 읽는다 · 도구 · 훅이 세션 이름을 박지 않게.

    쓰는 법   sys.path.insert(0, <tools 폴더>); import seat_names
              seat_names.seat_who("총관리", ("작업우선순위",))      → 첫 세션 이름(글)
              seat_names.seat_all("참모", ("토론",))               → 세션 이름 전부(튜플)

    담당 파일을 못 읽거나 · 자리가 없거나 · 그 자리 세션이 비면 옛 값(부르는 쪽이 넘긴 것)을 돌려준다.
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
