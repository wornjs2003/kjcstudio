#!/usr/bin/env python3
# 우리말 이름: 훅 고장 감싸개 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""막는 훅의 main 을 감싸, 훅이 제 고장(잡히지 않은 오류)으로 죽으면 그 세션을 멈추고 알린다.

루트 「총칙 — 일하는 절차」 「막는 훅이 제 고장으로 죽으면 그 세션은 멈추고 재권님께 알린다」 의 손발.

    쓰는 법(훅 파일 끝)   import hook_guard; sys.exit(hook_guard.run(main, "<우리말 이름>"))

    고장이면   표준 출력에 {"continue": false, "stopReason": "훅 고장 — <이름> · <오류 이름>"} — 하네스가 그 세션을 그 자리에서 멈춘다
              logs/hook-dead.log 에 한 줄(작업우선순위 읽기 훅 · 현황판이 읽는다)
    오류 글은 밖에 안 낸다 — 이름만(키 · 경로가 섞일 수 있어서 · 서버 룰 「scrub」 과 같은 뜻)
"""
import io
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEAD_LOG = "hook-dead.log"
DEAD_MARK = "훅 고장"       # 알림 줄 · 멈춤 글 머리 — 읽는 쪽이 같은 표시로 가른다
# 엄격 — 켜면 훅 안에서 셈이 죽거나 읽을 파일을 못 읽을 때 지나가지 않고 던져 run 이 멈춤으로 받는다(못 읽어 지나가던 자리 18 · 문안 넷째 표)
# 새 스위치는 기본 꺼짐 — qa 재생 뒤 켠다 · 시험은 KJC_HOOK_STRICT=on
STRICT = os.environ.get("KJC_HOOK_STRICT", "on") == "on"   # 켬(qa 재생 ffc1ab9 맞음) · 끄려면 KJC_HOOK_STRICT=off
RETRY_S = 0.3              # 못 읽은 파일을 한 번 다시 읽기 전 쉬는 초 — 가장 짧은 훅 시간 한도(5초)보다 훨씬 짧게


class HookReadError(Exception):
    """훅이 읽어야 할 파일을 한 번 다시 읽어도 못 읽음 — OSError 를 잡는 자리에 안 걸리게 따로 둔다."""


WAIT_MAX = 3               # 재시작 중 보드를 못 읽어 답 끝을 돌려보내는 횟수 한도(세션마다) — 넘으면 고장 · 짐작 값(qa 재생 · 창구가 재시작 길이를 잰 뒤 다시)
BOARD_PORT = 8765          # 보드가 있는 자리 — 재시작 표시 ports 에 이것이 들 때만 기다림(메인만 다시 띄우면 보드는 멀쩡)


class BoardWait(Exception):
    """재시작 표시가 서 있는 동안 보드를 못 읽음 — 고장이 아니라 기다림(답 끝을 막아 --wait 뒤 다시 내게 함)."""


def _wait_table():
    return os.path.join(log_root(), "logs", "restart-wait.json")


def _wait_load():
    try:
        with open(_wait_table(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _wait_save(d):
    try:
        p = _wait_table()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(p + ".tmp", p)
    except OSError:
        pass


def waiting(sid):
    """이 세션이 재시작 기다림으로 돌려보내진 중인가 — 그렇다면 같은 턴 두 번째 끝내기도 검사한다."""
    return bool(sid) and _wait_load().get(sid, 0) > 0


def board_read(bc, sid):
    """보드 읽기 — 한 번 쉬고 다시 읽고, 그래도 못 읽으면: 재시작 표시(보드 자리)가 서 있으면 BoardWait(세션마다 WAIT_MAX 번까지) ·
    아니면 엄격일 때 HookReadError. 읽히면 그 세션 기다림 셈을 지운다. 돌려줌: bc.read() 그대로."""
    for i in range(2):
        try:
            got = bc.read()
            if sid and waiting(sid):
                d = _wait_load()
                d.pop(sid, None)
                _wait_save(d)
            return got
        except Exception:      # 보드를 못 읽음 — 아래에서 기다림 · 고장 · 지나감을 가른다
            if i == 0:
                time.sleep(RETRY_S)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import importlib.util
        spec = importlib.util.spec_from_file_location("restart_window", os.path.join(os.path.dirname(os.path.abspath(__file__)), "restart-window.py"))
        rw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rw)
        w = rw.active()
    except Exception:          # 표시를 못 읽으면 표시 없음으로 본다
        w = None
    if w and BOARD_PORT in (w.get("ports") or []):
        d = _wait_load()
        n = d.get(sid or "?", 0) + 1
        d[sid or "?"] = n
        _wait_save(d)
        if n <= WAIT_MAX:
            raise BoardWait("재시작 중")
    if STRICT:
        raise HookReadError("보드 못 읽음")
    raise OSError("보드 못 읽음")


def wait_block(n_left=None):
    """답 끝 훅이 재시작 기다림으로 돌려보낼 때 낼 글."""
    return {"decision": "block", "reason": "재시작 중 — 보드를 잠시 못 읽습니다(고장 아님). `python3 tools/restart-window.py --wait` 를 한 번 돌린 뒤 같은 끝줄만 다시 내십시오"
            " — 루트 「총칙 — 일하는 절차」 막는 훅 고장 줄의 재시작 토막"}


def note_skip(name, why):
    """막지 않는 알림 재료를 못 읽어 그 알림만 빠짐 — logs/hook-skip.log 한 줄(빠진 줄 모르게 안 지나가게)."""
    try:
        with open(os.path.join(log_dir(), "hook-skip.log"), "a", encoding="utf-8") as f:
            f.write("%s %s %s · %s\n" % (time.strftime("%Y-%m-%d %H:%M"), session_label(), name, why))
    except OSError:
        pass


def need_file(path):
    """엄격일 때 — 경로가 있는데 못 읽으면 한 번 쉬고 다시 보고, 그래도 못 읽으면 HookReadError. 경로가 비면 할 일이 없어 그냥 돌아간다."""
    if not STRICT or not path:
        return
    for _ in range(2):
        if os.access(path, os.R_OK):
            return
        time.sleep(RETRY_S)
    raise HookReadError("기록 못 읽음")


def log_dir():
    """고장 · 빠짐 기록 폴더 — 시험이 KJC_IDLE_LOGDIR 를 주면 그 폴더(다른 훅과 같은 손잡이 · 진짜 기록에 시험 줄이 안 들게) · 아니면 개발 폴더 logs/."""
    return os.environ.get("KJC_IDLE_LOGDIR") or os.path.join(log_root(), "logs")


def log_root():
    """기록은 개발 폴더 logs/ 한 곳 — 세션 폴더 훅도 그곳에 쓴다 · 못 찾으면 이 폴더."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import hook_main_copy
        return hook_main_copy.main_root(ROOT) or ROOT
    except Exception:          # 기록 자리 찾기가 실패해도 멈춤 글은 내야 한다
        return ROOT


def session_label():
    """멈춘 세션 이름 — 못 얻으면 폴더 이름."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_card_g", os.path.join(ROOT, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        return bc.session_name() or os.path.basename(os.getcwd())
    except Exception:          # 이름은 알림 꾸밈 — 못 얻어도 멈춤은 낸다
        return os.path.basename(os.getcwd())


def dead(name, err, event):
    """고장 한 번 — 기록 한 줄 · 멈춤 글. 돌려줌: 종료코드 0(멈춤은 글의 continue 가 한다)."""
    why = "%s — %s · %s" % (DEAD_MARK, name, type(err).__name__)
    try:
        with open(os.path.join(log_dir(), DEAD_LOG), "a", encoding="utf-8") as f:
            f.write("%s %s %s · 이벤트 %s\n" % (time.strftime("%Y-%m-%d %H:%M"), session_label(), why, event or "?"))
    except OSError:
        pass
    print(json.dumps({"continue": False, "stopReason": why + " — 이 세션은 멈춥니다 · 룰팀이 고친 뒤 깨웁니다",
                      "systemMessage": why}, ensure_ascii=False))
    return 0


STAY_HERE = ("hook-link-path.py",)   # 이 폴더의 temp 파일을 보는 훅 — 세션 폴더 판 그대로 돈다


def _default_copy():
    """부른 훅 파일(hook-*.py)이면 그 자리 — 개발 폴더 판으로 바꿔 돌 대상 · 아니면 None."""
    f = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0] else ""
    b = os.path.basename(f)
    return f if b.startswith("hook-") and b.endswith(".py") and b not in STAY_HERE else None


def run(main, name, main_copy=None):
    """훅 main 을 부른다 — 표준 입력을 한 번 읽어 main 에 그대로 넘기고, 잡히지 않은 오류면 dead.
    입력을 읽기 전에 개발 폴더 판으로 바꿔 돈다(세션 폴더가 뒤처져도 고친 훅이 걸리게) — 읽은 뒤에 바꾸면 새 판이 빈 입력을 받는다.
    main_copy 를 안 주면 부른 훅 파일로 정함 · False 면 안 바꿈 · STAY_HERE 훅은 안 바꿈."""
    if main_copy is None:
        main_copy = _default_copy()
    if main_copy:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import hook_main_copy
            hook_main_copy.run_main_copy(main_copy)
        except Exception:      # 바꿔 돌기를 못 하면 이 판으로 돈다(훅 자신이 하던 대로)
            pass
    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    try:
        event = (json.loads(raw) if raw.strip() else {}).get("hook_event_name") or ""
    except ValueError:
        event = ""
    sys.stdin = io.StringIO(raw)
    if os.environ.get("KJC_HOOK_FAIL") == name:     # 시험 손잡이 — 그 훅을 일부러 죽여 멈춤 · 알림을 잰다(qa · 매일 점검)
        return dead(name, RuntimeError("시험 고장"), event)
    try:
        return main()
    except SystemExit:
        raise
    except Exception as e:      # 여기가 바로 「고장」 을 받는 자리 — 넓게 받는 것이 이 함수의 일
        return dead(name, e, event)
