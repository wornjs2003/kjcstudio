#!/usr/bin/env python3
# 우리말 이름: 훅을 개발 폴더 판으로 돌리기
"""세션 폴더(작업 가지)에서 도는 훅을 개발 폴더(main 체크아웃) 판으로 돌린다 · 개발 폴더 자리를 셈한다.

까닭 — 훅은 그 세션 폴더의 파일로 돈다. 세션 폴더가 중간서버를 받기 전에는 옛 훅이 돌아, 고친 셈이 안 걸린다.
또 훅이 남기는 기록(logs/)이 폴더마다 갈려, 개발 폴더에서 도는 깨우기 주기 작업이 다른 폴더 세션을 못 본다.

    main_root(path)        개발 폴더 자리 — 모든 작업 폴더가 함께 쓰는 .git 의 부모 · 못 읽으면 None
    run_main_copy(file)    이 훅 파일이 세션 폴더 판이면 개발 폴더 판으로 바꿔 돈다(표준 입력은 그대로 넘어간다)

폴더 자리에 기대는 훅(룰 동기화 · 시작 훅의 열린 일 셈)은 이것을 쓰지 않는다 — 그 훅은 「이 폴더」 를 봐야 한다.
"""
import os
import subprocess
import sys


def main_root(path):
    """path 가 든 저장소의 개발 폴더 자리. 못 읽으면 None."""
    try:
        d = path if os.path.isdir(path) else os.path.dirname(path)
        common = subprocess.run(["git", "-C", d, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:
        return None
    return os.path.dirname(common) if common else None


def run_main_copy(file):
    """file(훅 자신의 __file__)이 개발 폴더 판이 아니면 개발 폴더 판으로 바꿔 돈다 — 그 판이 없거나 못 읽으면 그대로 둔다."""
    if os.environ.get("KJC_HOOK_MAIN"):
        return
    here = os.path.abspath(file)
    root = main_root(here)
    if not root:
        return
    target = os.path.join(root, "tools", os.path.basename(here))
    if target == here or not os.path.exists(target):
        return
    os.environ["KJC_HOOK_MAIN"] = "1"
    os.execv(sys.executable, [sys.executable, target] + sys.argv[1:])
