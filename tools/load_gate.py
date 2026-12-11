#!/usr/bin/env python3
# 우리말 이름: 부하 문턱 셈
# 어디서: 개발 폴더 판 — 세션이 tools/ 로 불러도 도구 전 훅이 개발 폴더 판으로 부름(tools/tool_main.py)
"""맥미니 부하가 보통 · 주의 · 넘음 가운데 어디인가 — 기록기(logs/load/<날짜>.log · 깨우기가 1분마다 한 줄)의 5분 평균 부하로 센다.

    python3 tools/load_gate.py            지금 단 한 줄 · 종료 0 보통 · 1 주의 · 2 넘음 · 3 못 잼
    state()                              → (단, 5분 부하, 까닭 한 줄) · 단은 "보통" | "주의" | "넘음" | "못 잼"
문턱은 그 기계 코어 수 × 곱수 — 곱수 둘이 이 파일 상수 한 곳(기기를 바꾸면 코어 수를 읽어 저절로 바뀜) · 본문은 룰북 자리와서버 「맥미니 부하 기준」.
코어 수는 KJC_CORES(시험용)가 있으면 그것 · 없으면 os.cpu_count().
기록기가 멈췄으면(끝 줄이 STALE_MIN 분보다 오래) 「못 잼」 — 세우지 않는다.
"""
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WARN_PER_CORE = 1.0     # 주의 — 5분 부하가 코어 수 × 이 값 이상
WARN_MIN = 5            # 이 분 수만큼 이어져야
OVER_PER_CORE = 1.4     # 넘음 — 5분 부하가 코어 수 × 이 값 이상
OVER_MIN = 3
HOG_PCT = 90.0          # 한 프로세스가 처리기를 쥔 것으로 보는 % — 룰북 그 절 1번
HOG_MIN = 10            # 그 % 가 이 분 수 내내 이어져야
STALE_MIN = 5           # 기록기 끝 줄이 이보다 오래면 못 잼
LINE = re.compile(r"^(\d{2}):(\d{2})\t부하 [\d.]+ ([\d.]+) ")
SWAP = re.compile(r"스왑 ([\d.]+M)")


def cores():
    """이 기계 코어 수 · 못 읽으면 None."""
    env = os.environ.get("KJC_CORES", "")
    if env.isdigit() and int(env) > 0:
        return int(env)
    return os.cpu_count()


def limits():
    """(코어 수, 주의 문턱, 넘음 문턱) · 코어 수를 못 읽으면 None."""
    n = cores()
    if not n:
        return None
    return n, n * WARN_PER_CORE, n * OVER_PER_CORE


def _log_dir():
    import hook_main_copy
    root = hook_main_copy.main_root(os.path.dirname(os.path.abspath(__file__))) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "logs", "load")


def _rows(day, n, shift):
    try:
        with open(os.path.join(_log_dir(), day + ".log"), encoding="utf-8") as f:
            lines = f.read().splitlines()[-n:]
    except OSError:
        return []
    out = []
    for line in lines:
        m = LINE.match(line)
        if m:
            sw = SWAP.search(line)
            out.append((int(m.group(1)) * 60 + int(m.group(2)) - shift, float(m.group(3)), sw.group(1) if sw else "모름", line))
    return out


def recent(n):
    """기록 끝 n 줄의 (분 시각, 5분 부하, 스왑, 줄) · 오늘 줄이 모자라면 앞날 끝 줄로 채움(앞날 분은 음수) · 못 읽으면 빈 목록."""
    rows = _rows(time.strftime("%Y-%m-%d"), n, 0)
    if len(rows) < n:
        rows = _rows(time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400)), n - len(rows), 1440) + rows
    return rows


def state():
    lim = limits()
    if not lim:
        return "못 잼", None, "코어 수 못 읽음"
    n, warn, over = lim
    head = "이 기계 코어 %d · 주의 %.1f · 넘음 %.1f" % (n, warn, over)
    rows = recent(max(WARN_MIN, OVER_MIN))
    if not rows:
        return "못 잼", None, "기록기 오늘 줄 없음 · " + head
    now = time.localtime()
    age = now.tm_hour * 60 + now.tm_min - rows[-1][0]
    if age > STALE_MIN or age < 0:
        return "못 잼", rows[-1][1], "기록기 끝 줄이 %d분 전 · %s" % (age, head)
    last, swap = rows[-1][1], rows[-1][2]
    tail = " · 스왑 %s · %s" % (swap, head)
    rows = [r for r in rows if rows[-1][0] - r[0] < max(WARN_MIN, OVER_MIN) + STALE_MIN]   # 이어진 줄만 — 기록이 끊긴 앞 줄로 넘음을 세지 않음
    if len(rows) >= OVER_MIN and all(r[1] >= over for r in rows[-OVER_MIN:]):
        return "넘음", last, "5분 부하 %.1f — %d분째 %.1f 이상%s" % (last, OVER_MIN, over, tail)
    if len(rows) >= WARN_MIN and all(r[1] >= warn for r in rows[-WARN_MIN:]):
        return "주의", last, "5분 부하 %.1f — %d분째 %.1f 이상%s" % (last, WARN_MIN, warn, tail)
    held = hog()
    if held:
        return "주의", last, "한 프로세스가 %d분 내내 처리기 %.0f%% 넘음 — %s · 5분 부하 %.1f%s" % (HOG_MIN, HOG_PCT, ", ".join(held), last, tail)
    return "보통", last, "5분 부하 %.1f%s" % (last, tail)


def heavy():
    """기록 끝 줄의 처리기를 많이 쓰는 셋(기록기가 적은 글 그대로) · 못 읽으면 「모름」."""
    rows = recent(1)
    return rows[-1][3].split("\t")[-1] if rows else "모름"


HOG = re.compile(r"(.+?) ([\d.]+)% \d+MB")


def hog():
    """기록 끝 HOG_MIN 줄 내내 처리기 HOG_PCT% 넘은 프로세스 이름 목록 · 줄이 모자라면 빈 목록(못 셈은 부르는 쪽이 줄 수로)."""
    rows = recent(HOG_MIN)
    if len(rows) < HOG_MIN or rows[-1][0] - rows[0][0] > HOG_MIN + STALE_MIN:
        return []
    seen = None
    for r in rows:
        names = {m.group(1).strip() for part in r[3].split("\t")[-1].split(" · ")
                 for m in [HOG.match(part.strip())] if m and float(m.group(2)) >= HOG_PCT}
        seen = names if seen is None else seen & names
    return sorted(seen or [])


# 무거운 일 — 한 번에 1분 넘게 돌거나 화면 여러 장 · 기록 여러 날을 통째로 도는 일(목록은 작업우선순위 12-11 13:5x · 룰북 그 절 6번)
HEAVY = ("단타 판 검증 재생", "qa 기록 재생", "하루 되짚기 뽑기", "check-all", "지난 판 다시 짓기")


def heavy_head(name):
    """무거운 일 머리 줄 — 넘음이면 「부하 넘음 — 기다림」 을 내고 2 · 주의면 알리고 0 · 보통 · 못 잼 · 끔(KJC_LOAD_GATE=off)이면 0."""
    if os.environ.get("KJC_LOAD_GATE", "block") == "off":
        return 0
    try:
        kind, _, why = state()
    except Exception as e:
        print("부하 못 읽음 %s — 그대로 돎" % type(e).__name__, file=sys.stderr)
        return 0
    if kind == "넘음" and os.environ.get("KJC_LOAD_GATE", "block") == "block":
        print("부하 넘음 — 기다림 · %s 안 돌림 · %s(룰북 자리와서버 「맥미니 부하 기준」 6번)" % (name, why))
        return 2
    if kind in ("넘음", "주의"):
        print("부하 %s — 알림 · %s 돎 · %s" % (kind, name, why), file=sys.stderr)
    return 0


def main():
    kind, _, why = state()
    print("부하 %s — %s" % (kind, why))
    return {"보통": 0, "주의": 1, "넘음": 2}.get(kind, 3)


if __name__ == "__main__":
    sys.exit(main())
