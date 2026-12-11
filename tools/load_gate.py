#!/usr/bin/env python3
# 우리말 이름: 부하 문턱 셈
# 어디서: 개발 폴더 판 — 세션이 tools/ 로 불러도 도구 전 훅이 개발 폴더 판으로 부름(tools/tool_main.py)
"""맥미니 부하가 보통 · 주의 · 넘음 가운데 어디인가 — 기록기(logs/load/<날짜>.log · 깨우기가 1분마다 한 줄)의 5분 평균 부하로 센다.

    python3 tools/load_gate.py            지금 단 한 줄 · 종료 0 보통 · 1 주의 · 2 넘음 · 3 못 잼
    state()                              → (단, 5분 부하, 까닭 한 줄) · 단은 "보통" | "주의" | "넘음" | "못 잼"
문턱 숫자는 이 파일 상수 한 곳 · 본문은 문안 temp/개념정의-부하기준.md(재권님 「응」 전 — 아직 아무 데도 안 걺).
기록기가 멈췄으면(끝 줄이 STALE_MIN 분보다 오래) 「못 잼」 — 세우지 않는다.
"""
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WARN_LOAD = 10.0        # 주의 — 5분 부하 이 값 이상
WARN_MIN = 5            # 이 분 수만큼 이어져야
OVER_LOAD = 14.0        # 넘음 — 5분 부하 이 값 이상
OVER_MIN = 3
STALE_MIN = 5           # 기록기 끝 줄이 이보다 오래면 못 잼
LINE = re.compile(r"^(\d{2}):(\d{2})\t부하 [\d.]+ ([\d.]+) ")


def _log_dir():
    import hook_main_copy
    root = hook_main_copy.main_root(os.path.dirname(os.path.abspath(__file__))) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "logs", "load")


def recent(n):
    """오늘 기록 끝 n 줄의 (분 시각, 5분 부하) · 못 읽으면 빈 목록."""
    path = os.path.join(_log_dir(), time.strftime("%Y-%m-%d") + ".log")
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()[-n:]
    except OSError:
        return []
    out = []
    for line in lines:
        m = LINE.match(line)
        if m:
            out.append((int(m.group(1)) * 60 + int(m.group(2)), float(m.group(3))))
    return out


def state():
    rows = recent(max(WARN_MIN, OVER_MIN))
    if not rows:
        return "못 잼", None, "기록기 오늘 줄 없음"
    now = time.localtime()
    age = now.tm_hour * 60 + now.tm_min - rows[-1][0]
    if age > STALE_MIN or age < 0:
        return "못 잼", rows[-1][1], "기록기 끝 줄이 %d분 전" % age
    last = rows[-1][1]
    if len(rows) >= OVER_MIN and all(v >= OVER_LOAD for _, v in rows[-OVER_MIN:]):
        return "넘음", last, "5분 부하 %.1f — %d분째 %.0f 이상" % (last, OVER_MIN, OVER_LOAD)
    if len(rows) >= WARN_MIN and all(v >= WARN_LOAD for _, v in rows[-WARN_MIN:]):
        return "주의", last, "5분 부하 %.1f — %d분째 %.0f 이상" % (last, WARN_MIN, WARN_LOAD)
    return "보통", last, "5분 부하 %.1f" % last


def main():
    kind, _, why = state()
    print("부하 %s — %s" % (kind, why))
    return {"보통": 0, "주의": 1, "넘음": 2}.get(kind, 3)


if __name__ == "__main__":
    sys.exit(main())
