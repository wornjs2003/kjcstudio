# -*- coding: utf-8 -*-
# 우리말 이름: 그림 물음 칸 넣기 훅
"""그림을 찍거나 띄우는 도구를 부르면 업무 보여드리기의 「그림으로 답할 때는 띄운 세션이 물음 칸을 대 본다」 절 본문을 그 세션 문맥에 넣는다(막지 않음).

왜 — 그 절이 그 일을 하는 순간 「이 일에 걸리는 룰」 로 따로 실리면 세 줄을 지켰고(qa 재생 3/4), 루트 한 줄 · 넘침 한 줄로는 안 지켰다(0/4).
글은 업무 파일 그 절 한 곳에서 읽는다(여기 베끼지 않음) · 한 세션에 30분에 한 번만 넣는다.
"""
import json
import os
import re
import sys
import tempfile
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, ".claude", "work", "보여드리기.md")
HEAD = "## 그림으로 답할 때는 띄운 세션이 물음 칸을 대 본다"
TOOLS = re.compile(r"(?:^|[;&|]\s*|\s)(?:python3?|\S*run-py\.sh)\s+(?:\S*/)?(?:shot|show-window)\.py\b(?![^;&|\n]*--help)")   # 부르는 꼴만 · 도움말 · grep · heredoc 글은 뺌(qa 시뮬 12-09 헛걸림 셋 · 헛통과 cd tools && python3 shot.py)
EVERY_SEC = 30 * 60
STATE = os.path.join(tempfile.gettempdir(), "claude-picture-rule")


def section():
    """업무 파일에서 그 절 본문 — 못 읽으면 None."""
    try:
        t = open(WORK, encoding="utf-8").read()
    except OSError:
        return None
    i = t.find(HEAD)
    if i < 0:
        return None
    j = t.find("\n## ", i + len(HEAD))
    return t[i:j if j > 0 else len(t)].strip()


def due(sid):
    """이 세션에 넣을 때인가 — 30분에 한 번."""
    os.makedirs(STATE, exist_ok=True)
    p = os.path.join(STATE, re.sub(r"[^A-Za-z0-9_-]", "_", sid or "x"))
    try:
        if time.time() - os.path.getmtime(p) < EVERY_SEC:
            return False
    except OSError:
        pass
    open(p, "w").close()
    return True


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if not TOOLS.search(cmd) or not due(data.get("session_id")):
        return 0
    body = section()
    if body is None:
        msg = "[그림 물음 칸] 업무 보여드리기에서 그 절을 못 읽었습니다 — 읽기 도구로 .claude/work/보여드리기.md 를 여십시오"
    else:
        msg = "[그림 물음 칸 · 지금 이 일에 걸리는 룰] 물음에 그림으로 답하는 것이면 띄우기 전에 아래를 지킵니다(화면을 고친 그림이면 지나갑니다).\n\n" + body
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:                                    # 세션 폴더 판이 낡아도 개발 폴더 판으로 돈다(구멍 13 — 감싸개 밖 훅) · 못 하면 이 판 그대로
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("hook_main_copy", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook_main_copy.py"))
        _hm = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_hm)
        _hm.run_main_copy(__file__)
    except Exception:
        pass
    sys.exit(main())
