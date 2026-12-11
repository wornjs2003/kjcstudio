#!/usr/bin/env python3
# 우리말 이름: 저장 직후 린터 훅
"""파일을 고친 직후 그 파일에 더해진 줄만 린터로 보고, 걸린 것을 세션 문맥에 넣는다 — PostToolUse(Edit · Write) 훅 (하네스 ③ · 2026-12-08 문안 단계).

재권님 「순서대로 다 해」(12-08 10:56 · 작업우선순위 배분 — 하네스 ③ 「저장 직후 린터 — 편집 뒤 훅이 lint-added 를 돌려 알리기만」).
지금은 커밋 전 훅만 린터를 불러, 고친 뒤 커밋까지 걸린 줄을 모른 채 간다. 저장 직후에 알면 그 자리에서 고친다.

셈은 `tools/lint-added.py --work <파일>` 한 곳(HEAD 와 작업 트리 사이에 더해진 줄만 · 새 파일은 전부) — 여기서 따로 세지 않는다.
.py · .js · .mjs 만 · 저장소 밖 · 무시 폴더(temp/ 등) 새 파일은 안 본다 · **Bash(파이썬 쓰기 · sed)로 고친 파일은 못 본다** — 커밋 전 훅(lint-added)이 받친다(qa 12-08 — 그날 고친 파일 19 중 Edit · Write 12) · 알리기만(막지 않음 · 막을 수도 없다 — 이미 고쳐졌다).
`KJC_LINTSAVE_HOOK=look|off` · 시간 한도 `TIMEOUT_S` · 못 돌면 조용히 지나가고 logs/lint-on-save.log 에 한 줄.
"""
import json
import os
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODE = os.environ.get("KJC_LINTSAVE_HOOK", "look")
TIMEOUT_S = 8
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOG = os.path.join(ROOT, "logs", "lint-on-save.log")


def log(line):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
    except OSError:
        pass


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off":
        return 0
    path = (data.get("tool_input") or {}).get("file_path") or ""
    if not path.endswith((".py", ".js", ".mjs")):
        return 0
    try:
        top = subprocess.run(["git", "-C", os.path.dirname(path) or ".", "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:
        return 0
    if not top:
        return 0                                    # 저장소 밖
    tool = os.path.join(top, "tools", "lint-added.py")
    if not os.path.isfile(tool):
        tool = os.path.join(HERE, "lint-added.py")
    try:
        r = subprocess.run([sys.executable, tool, "--work", path], capture_output=True, text=True, timeout=TIMEOUT_S, cwd=top)
    except Exception as e:
        log("못 돎 %s %s" % (path, type(e).__name__))
        return 0
    if r.returncode != 1:
        if r.returncode == 2:
            log("못 잼 %s %s" % (path, (r.stdout or "").strip()[:80]))
        return 0
    out = (r.stdout or "").strip()
    log("걸림 %s" % path)
    text = "[저장 직후 린터 · 알리기만 · tools/hook-lint-on-save.py] 방금 고친 파일에 더해진 줄에서 걸린 것 — 커밋 전에 고치십시오(「총칙 — 코딩 기본」 ①).\n" + out[:1500]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}, ensure_ascii=False))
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
