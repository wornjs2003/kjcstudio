#!/usr/bin/env python3
# 우리말 이름: 재시작 표시 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""서버를 다시 띄우는 동안 세우는 표시 — 그 사이 보드를 못 읽는 훅은 고장으로 치지 않고 「재시작 중 — 기다림」 으로 기다린다.

루트 「총칙 — 일하는 절차」 「막는 훅이 제 고장으로 죽으면 …」 의 재시작 토막 · 세우고 내리는 손은 창구 재시작 차례(crosscheck.md).

    python3 tools/restart-window.py --on [포트 …]    세움(기본 8765 8764) · 끝 시각은 지금 + MAX_MIN
    python3 tools/restart-window.py --off             내림
    python3 tools/restart-window.py --check           서 있나(종료 0 서 있음 · 1 없음 · 오래된 표시는 없음으로)
    python3 tools/restart-window.py --wait            보드가 읽힐 때까지 기다림(최대 WAIT_S 초 · 종료 0 읽힘 · 1 못 읽음) — 답 끝 훅이 돌려보낸 세션 · 창구 재시작 차례가 같은 셈

표시는 개발 폴더 logs/restart-window.json 한 곳 — {"ports": [...], "since": 초, "until": 초} · 끝 시각이 지난 표시는 무시(내리기를 잊어도 영영 기다리지 않게).
"""
import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_MIN = 5                 # 표시가 사는 가장 긴 시간(분) — 재시작 · 첫 응답이 이 안에 끝난다는 짐작 값(창구 기억 1분 남짓 · qa 재생으로 잰다)
DEFAULT_PORTS = (8765, 8764)
WAIT_S = 90                 # --wait 가 기다리는 가장 긴 초 — 짐작 값(창구가 재시작 길이를 잰 뒤 다시)
POLL_S = 3                  # --wait 가 보드를 다시 읽는 사이(초)


def flag_path():
    """표시 파일 — 개발 폴더 logs/ 한 곳(어느 폴더 세션 훅이든 같은 파일을 본다)."""
    try:
        sys.path.insert(0, HERE)
        import hook_main_copy
        root = hook_main_copy.main_root(os.path.dirname(HERE)) or os.path.dirname(HERE)
    except Exception:          # 개발 폴더를 못 찾으면 이 폴더 — 표시를 못 쓰는 것보다 낫다
        root = os.path.dirname(HERE)
    return os.path.join(root, "logs", "restart-window.json")


def active():
    """지금 재시작 표시가 서 있나 — 돌려줌: 표시 dict 또는 None(없음 · 끝 시각 지남 · 못 읽음)."""
    try:
        with open(flag_path(), encoding="utf-8") as f:
            w = json.load(f)
    except (OSError, ValueError):
        return None
    return w if (w.get("until") or 0) > time.time() else None


def wait_board():
    """보드가 읽힐 때까지 POLL_S 마다 다시 읽음 — 읽히면 0 · WAIT_S 가 지나면 1."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("board_card_w", os.path.join(HERE, "board-card.py"))
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    end = time.time() + WAIT_S
    while True:
        try:
            bc.read()
            print("보드 읽힘 — 이어 가십시오")
            return 0
        except Exception as e:      # 못 읽음 — 한도 안이면 다시
            if time.time() >= end:
                print("보드 못 읽음 %d초 — %s · 재시작 표시 %s" % (WAIT_S, type(e).__name__, "서 있음" if active() else "없음"))
                return 1
            time.sleep(POLL_S)


def main(argv):
    if argv and argv[0] == "--wait":
        return wait_board()
    if not argv or argv[0] not in ("--on", "--off", "--check"):
        print(__doc__)
        return 2
    p = flag_path()
    if argv[0] == "--on":
        ports = [int(x) for x in argv[1:] if x.isdigit()] or list(DEFAULT_PORTS)
        now = time.time()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"ports": ports, "since": now, "until": now + MAX_MIN * 60}, f)
        os.replace(tmp, p)
        print("재시작 표시 세움 — %s · %s 까지" % (" · ".join(map(str, ports)), time.strftime("%H:%M", time.localtime(now + MAX_MIN * 60))))
        return 0
    if argv[0] == "--off":
        try:
            os.remove(p)
            print("재시작 표시 내림")
        except OSError:
            print("재시작 표시 없음(이미 내려감)")
        return 0
    w = active()
    if w:
        print("재시작 표시 서 있음 — %s · %s 까지" % (" · ".join(map(str, w.get("ports") or [])), time.strftime("%H:%M", time.localtime(w["until"]))))
        return 0
    print("재시작 표시 없음")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
