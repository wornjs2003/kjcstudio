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
RETRY_S = 0.3              # 못 읽은 파일을 한 번 다시 읽기 전 쉬는 초 — 훅 시간 한도(5초)보다 훨씬 짧게


class HookReadError(Exception):
    """훅이 읽어야 할 파일을 한 번 다시 읽어도 못 읽음 — OSError 를 잡는 자리에 안 걸리게 따로 둔다."""


def need_file(path):
    """엄격일 때 — 경로가 있는데 못 읽으면 한 번 쉬고 다시 보고, 그래도 못 읽으면 HookReadError. 경로가 비면 할 일이 없어 그냥 돌아간다."""
    if not STRICT or not path:
        return
    for _ in range(2):
        if os.access(path, os.R_OK):
            return
        time.sleep(RETRY_S)
    raise HookReadError("기록 못 읽음")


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
        with open(os.path.join(log_root(), "logs", DEAD_LOG), "a", encoding="utf-8") as f:
            f.write("%s %s %s · 이벤트 %s\n" % (time.strftime("%Y-%m-%d %H:%M"), session_label(), why, event or "?"))
    except OSError:
        pass
    print(json.dumps({"continue": False, "stopReason": why + " — 이 세션은 멈춥니다 · 룰팀이 고친 뒤 깨웁니다",
                      "systemMessage": why}, ensure_ascii=False))
    return 0


def run(main, name, main_copy=None):
    """훅 main 을 부른다 — 표준 입력을 한 번 읽어 main 에 그대로 넘기고, 잡히지 않은 오류면 dead.
    main_copy(훅의 __file__)를 주면 입력을 읽기 전에 개발 폴더 판으로 바꿔 돈다 — 읽은 뒤에 바꾸면 새 판이 빈 입력을 받는다."""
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
