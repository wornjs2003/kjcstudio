#!/usr/bin/env python3
# 우리말 이름: 도구를 개발 폴더 판으로 부르기
"""세션이 손으로 부르는 도구 가운데 「# 어디서: 개발 폴더 판」 표시가 있는 것을 개발 폴더 판 경로로 바꿔 부른다 — 도구 전 훅(Bash)이 쓴다.

까닭 — 세션 폴더가 중간서버를 받기 전에는 그 폴더의 낡은 도구가 돌거나, 새 도구는 파일이 아예 없어 못 돈다(구멍 18 · 12-11 개발3 시안 옮기기).
표시는 개발 폴더 판에서 읽으므로 세션 폴더에 파일이 없거나 낡아도 걸린다. 작업 폴더(cwd)는 그대로라 도구 안 git 셈은 그 폴더 것이다.

    plan(cmd, cwd)   → (바꾼 명령, [도구 이름]) · 바꿀 것이 없으면 None
    MODE             KJC_TOOL_MAIN — look 알리기만(기본 · qa 시뮬 전) · on 바꿈 · off
안 바꾸는 것 — 표시 없는 도구(찍기 · 칸 견줌처럼 이 폴더 temp · 화면을 다룸) · 개발 폴더에서 부른 것 · 절대 경로 · 「KJC_TOOL_HERE=1」 을 붙인 명령.
본문 — 문안 temp/개념정의-도구최신판.md.
"""
import os
import re
import time

MODE = os.environ.get("KJC_TOOL_MAIN", "look")
MARK = "# 어디서: 개발 폴더 판"
MARK_LINES = 5                      # 머리 몇 줄 안에서 표시를 찾나
HERE_FLAG = "KJC_TOOL_HERE=1"
# 부르는 자리만 — 파이썬 · run-py.sh 바로 다음 첫 인자(-u 같은 깃발은 건너뜀). sed · cat · git 경로 · 글 안 토막은 안 바꿈(qa 시뮬 12-11 · 9 중 9 헛바꿈)
REL = re.compile(r"((?<![\w-])(?:\S*/)?(?:python3?(?:\.\d+)?|run-py\.sh)['\"]?\s+(?:-[A-Za-z]\S*\s+)*)((?:\./)?tools/([\w가-힣.-]+\.py))(?![\w/])")


def _root():
    import hook_main_copy
    return hook_main_copy.main_root(os.path.dirname(os.path.abspath(__file__)))


def _marked(path):
    try:
        with open(path, encoding="utf-8") as f:
            return any(MARK in next(f, "") for _ in range(MARK_LINES))
    except OSError:
        return False


def plan(cmd, cwd):
    """바꿀 것이 있으면 (바꾼 명령, 도구 이름들) · 없으면 None."""
    if not cmd or HERE_FLAG in cmd or "tools/" not in cmd:
        return None
    root = _root()
    if not root:
        return None
    here = os.path.realpath(cwd or os.getcwd())
    if here == os.path.realpath(root) or here.startswith(os.path.realpath(root) + os.sep):
        return None                 # 개발 폴더에서 부른 것은 이미 같은 판
    names = []

    def sub(m):
        target = os.path.join(root, "tools", m.group(3))
        if os.path.exists(target) and _marked(target):
            names.append(m.group(3))
            return m.group(1) + target
        return m.group(0)
    new = REL.sub(sub, cmd)
    return (new, names) if names else None


def log(names, sid):
    try:
        d = os.path.join(_root(), "logs")
        with open(os.path.join(d, "tool-main.log"), "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), MODE, sid or "", " · ".join(names)))
    except OSError:
        pass                        # 기록을 못 남겨도 부르기는 막지 않는다
