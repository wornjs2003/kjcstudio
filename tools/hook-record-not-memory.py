#!/usr/bin/env python3
# 우리말 이름: 기록 기댐 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""룰북 일하는 방식 「기록에 기댄다 — 룰은 룰 문서 · 오늘 할 일은 카드에서 읽는다」 의 훅 두 갈래 — 둘 다 알리기만.

재권님 「업무 총칙에 룰과 오늘 할일은 기억에 기대지 않고 룰문서와 카드를 참조하는 방향으로 정해줘. 훅도 만들어주고」(2026-12-10 12:01 · 작업우선순위 창).

    PreToolUse(Write · Edit · Bash)   기억 폴더에 밀린 목록 꼴(이름 pending 으로 시작 · 또는 본문에 「밀린 목록」)을 쓰면 「카드에 적으십시오」
                                      명령줄 이어 붙이기(>> · tee)로 쓰는 길도 본다(창구 검토 — 창구는 Bash 로 이어 붙여 씀) · 기억 폴더 경로를 담은 변수로 쓰는 길도
    Stop                              답에 표가 있고 「남은 · 할 일 · 현황」 낱말이 있는데 그 턴에 카드 도구를 안 불렀으면 「카드에서 읽은 값으로」

막지 않는다 · `KJC_RECORD_HOOK=off` 로 끈다 · 걸린 것은 logs/record-hook.log(qa 재생으로 헛걸림을 잰 뒤 막을지 정한다).
"""
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(os.path.dirname(HERE), "logs", "record-hook.log")
MEM_DIR = re.compile(r"/\.claude[^/\s]*/projects/[^/\s]+/memory/")
PENDING = re.compile(r"/memory/pending[^/\s]*\.md|밀린 목록")
TABLE = re.compile(r"^\s*\|[-\s|:]+\|\s*$", re.M)
TODO_WORDS = re.compile(r"남은|할 일|현황")
CARD_TOOL = "board-card.py"


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def memory_write(d):
    """기억 폴더에 밀린 목록 꼴을 쓰나 — 쓰는 길(파일 경로 · 명령 글)."""
    ti = d.get("tool_input") or {}
    name = d.get("tool_name")
    if name in ("Write", "Edit", "MultiEdit"):
        path = ti.get("file_path") or ""
        body = (ti.get("content") or "") + (ti.get("new_string") or "")
        if MEM_DIR.search(path) and (PENDING.search(path) or "밀린 목록" in body):
            return path
    elif name == "Bash":
        return bash_memory_target(ti.get("command") or "")
    return None


MEM_VAR = re.compile(r"\b(\w+)=[\"']?[^\s;\"']*/\.claude[^/\s]*/projects/[^/\s]+/memory/?[\"']?(?=[\s;&|]|$)")
WRITE_TARGET = re.compile(r"(?:>>?|\btee\b(?:\s+-a)?)\s*[\"']?([^\s\"';|&]+)")


def bash_memory_target(cmd):
    """명령이 기억 폴더의 밀린 목록 꼴 파일에 쓰나 — 쓰는 대상(이어 붙임 · tee)을 뽑아 본다 · 기억 폴더 경로를 담은 변수도 따라간다. 돌려줌: 대상 글 또는 None"""
    mem_vars = MEM_VAR.findall(cmd)
    if not (MEM_DIR.search(cmd) or mem_vars):
        return None
    for target in WRITE_TARGET.findall(cmd):
        in_mem = MEM_DIR.search(target) or any(re.match(r"\$\{?%s\}?/" % v, target) for v in mem_vars)
        if in_mem and (re.search(r"/pending[^/\s]*\.md", target) or "밀린 목록" in cmd):
            return target[:80]
    return None


def turn_tools(path):
    """그 턴(마지막 사람 말 뒤)에 부른 명령 글 목록."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (1 << 20)))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except (OSError, TypeError):
        return None
    cmds = []
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        m = r.get("message") or {}
        c = m.get("content")
        if r.get("type") == "user" and isinstance(c, str):
            break                                 # 사람 말 — 턴 머리
        if r.get("type") == "user" and isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in c):
            break
        if r.get("type") == "assistant":
            for b in c or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    cmds.append(json.dumps(b.get("input") or {}, ensure_ascii=False))
    return cmds


def main():
    if os.environ.get("KJC_RECORD_HOOK") == "off":
        return 0
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return 0
    if d.get("hook_event_name") == "Stop" or "stop_hook_active" in d:
        if d.get("stop_hook_active"):
            return 0
        text = d.get("last_assistant_message") or ""
        if not text:
            try:
                sys.path.insert(0, HERE)
                import importlib.util
                spec = importlib.util.spec_from_file_location("confirm_box", os.path.join(HERE, "hook-confirm-box.py"))
                cb = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(cb)
                text = cb.last_text(d.get("transcript_path") or "")
            except Exception:
                return 0
        if not (TABLE.search(text) and TODO_WORDS.search(text)):
            return 0
        cmds = turn_tools(d.get("transcript_path"))
        if cmds is None or any(CARD_TOOL in c for c in cmds):
            return 0
        log("표 답 · 카드 도구 안 부름")
        print(json.dumps({"systemMessage": "[기록 기댐 · 알리기만] 남은 일 · 할 일 · 현황 표를 냈는데 이 턴에 카드 도구를 안 불렀습니다 — 표는 카드에서 읽은 값으로(`python3 tools/board-card.py --today-table` · `--mine` · `--ledger`) · 룰북 일하는 방식 「기록에 기댄다」 3번"}, ensure_ascii=False))
        return 0
    hit = memory_write(d)
    if hit:
        log("기억 밀린 목록 쓰기 — %s" % hit[:60])
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext":
                          "[기록 기댐 · 알리기만] 기억 폴더에 밀린 목록을 쓰려 합니다 — 12-10 부터 밀린 목록은 카드(뒤에 진행 · 하위 항목)에만 적습니다(룰북 일하는 방식 「기록에 기댄다」 4번)"}},
                         ensure_ascii=False))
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
