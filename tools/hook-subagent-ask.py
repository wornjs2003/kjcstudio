# -*- coding: utf-8 -*-
# 우리말 이름: 하위 작업자 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""하위 작업자 훅 — 하위를 띄우기 전에 「재권님께 여쭈었습니까」 를 본다 (2026-10-03 지시).

재권님 말씀 — 「나눌지 말지 판단은 누가 하지?」 → 「나한테 물어보고 하도록 해줘」 → 룰이 들어간 뒤 「훅도 만들어줘」.
룰은 룰 「일이 여럿이면 하위 작업자에게 나눈다」 의 「나눌지도 재권님께 여쭌다」 에 있다.

PreToolUse(Agent)에서 돈다. 하위를 띄우는 지시문(prompt) 안에 **「재권님 허락:」 줄**이 있어야 지나간다.

    재권님 허락: 「응 둘로 나눠」(10-03 09:3x)

**기계는 허락을 못 본다** — 그 줄이 곧 세션의 서명이다(메인 가드의 `KJC_MAIN_OK=1` 과 같은 모양). 그래서
지나간 것을 `logs/subagent-ok.log` 에 한 줄 남긴다(시각 · 폴더 · 세션 · 허락 줄 · 하위 설명). 막는 겹이 뚫려도
세는 겹은 남는다 — 받지 않고 적었으면 위반이고 그 목록에서 드러난다.

MODE(`KJC_SUBAGENT_HOOK`) — block(기본) 이면 막고, look 이면 알리기만, off 면 안 돈다.

읽기만 하는 하위(`Explore` · `claude-code-guide`)는 보지 않는다 — 일을 나누는 것이 아니라 찾아보는 것이다.

못 보는 것 — 허락 줄이 진짜 재권님 답인지 · Bash 로 `claude -p` 를 띄우는 것 · Workflow(그 도구는 사용자가
직접 부르셔야만 돈다 — 따로 막지 않는다).
"""
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODE = os.environ.get("KJC_SUBAGENT_HOOK", "block")    # block | look | off
LOAD_MODE = os.environ.get("KJC_LOAD_GATE", "block")   # 부하 머리 줄 — block(넘음이면 막음 · 기본 · 지나가는 길은 --load-pass) | look(알리기만) | off
# 읽기만 하는 하위는 「일을 나누는 것」 이 아니라 빼다 — 파일 검색 · 공식 문서 찾기 (2026-10-03 재권님 「해줘」).
# qa 재생에서 기록의 Agent 호출 18건 중 7건이 이 둘이었다.
READ_ONLY = {"Explore", "claude-code-guide"}
# **줄 맨 앞 · 같은 줄 안에서만** 본다 (qa 시뮬레이션 2026-10-03) — 「재권님 허락:」 만 쓰고 줄을 바꾸면 다음 줄을
# 허락으로 잡았고, 지시문 한가운데의 설명(「…허락: 줄이 있어야」)도 통과했다.
# 마크다운 꼴(「- 재권님 허락:」 · 「**재권님 허락:**」 · 「> …」)은 정상 허락이다 — 줄 앞 목록·인용 표시와 굵게를 허용한다(qa 재검).
MARK = re.compile(r"^[ \t]*(?:[-*•>][ \t]*)*(?:\*\*)?재권님[ \t]*허락[ \t]*(?:\*\*)?[:：](?:\*\*)?[ \t]*(\S[^\n]{0,200})", re.M)


def log(root, line):
    try:
        os.makedirs(os.path.join(root, "logs"), exist_ok=True)
        with open(os.path.join(root, "logs", "subagent-ok.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def live_allow():
    """이 세션의 살아 있는 하위 허락 줄 — 카드 도구 --allow 가 적은 logs/subagent-allow.json · 못 읽으면 None(보드는 안 읽음 — 훅 시간 한도)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import hook_main_copy
        here = os.path.dirname(os.path.abspath(__file__))
        root = hook_main_copy.main_root(here) or os.path.dirname(here)
        d = json.load(open(os.path.join(root, "logs", "subagent-allow.json"), encoding="utf-8"))
        me = os.environ.get("KJC_BOARD_LABEL") or ""
        if not me:
            spec = __import__("importlib.util").util.spec_from_file_location("bc_a", os.path.join(here, "board-card.py"))
            bc = __import__("importlib.util").util.module_from_spec(spec)
            spec.loader.exec_module(bc)
            me = bc.label_of(bc.session_name()) or ""
        return (d.get(me) or {}).get("line")
    except Exception:          # 못 읽으면 안내만 빠진다 — 막는 판정에는 안 쓰는 값
        return None


def load_pass():
    """이 세션에 오늘 부하 지나감 표시(카드 도구 --load-pass · logs/load-pass.json)가 있으면 그 까닭 · 없거나 못 읽으면 None."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, here)
        import hook_main_copy
        root = hook_main_copy.main_root(here) or os.path.dirname(here)
        d = json.load(open(os.path.join(root, "logs", "load-pass.json"), encoding="utf-8"))
        me = os.environ.get("KJC_BOARD_LABEL") or ""
        if not me:
            spec = __import__("importlib.util").util.spec_from_file_location("bc_p", os.path.join(here, "board-card.py"))
            bc = __import__("importlib.util").util.module_from_spec(spec)
            spec.loader.exec_module(bc)
            me = bc.label_of(bc.session_name()) or ""
        got = d.get(me) or {}
        return got.get("why") if got.get("day") == time.strftime("%Y-%m-%d") else None
    except Exception:          # 못 읽으면 표시 없음 — 막기가 켜져 있으면 막힘 쪽(지나감은 표시가 있어야만)
        return None


def load_head(desc):
    """무거운 일 머리 줄 — 부하가 넘음 · 주의면 알림(block 이면 넘음에 막음) · 룰북 자리와서버 「맥미니 부하 기준」 6번 · 못 읽으면 조용히 지나감."""
    if LOAD_MODE == "off":
        return
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import load_gate
        kind, _, why = load_gate.state()
    except Exception:
        return
    if kind not in ("넘음", "주의"):
        return
    msg = ("부하 %s — %s · 하위 작업자(%s)를 새로 띄우는 것은 무거운 일입니다 — 넘음이면 기다리고, 오늘 우선 일 · 작업우선순위가 표시한 일만 지나갑니다"
           "(룰북 자리와서버 「맥미니 부하 기준」 6번)" % (kind, why, desc))
    passed = load_pass()
    if passed:
        msg += " · 오늘 지나감 표시 있음(작업우선순위 — %s)" % passed
    if kind == "넘음" and LOAD_MODE == "block" and not passed:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": "부하 넘음 — 기다림 · " + msg}}, ensure_ascii=False))
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}}, ensure_ascii=False))


def main():
    if MODE == "off":
        return 0
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0                                   # 못 읽었으면 막지 않는다 — 훅이 일을 멈추게 하면 안 된다
    if data.get("tool_name") != "Agent":
        return 0
    ti = data.get("tool_input") or {}
    if str(ti.get("subagent_type") or "") in READ_ONLY:
        return 0
    prompt = str(ti.get("prompt") or "")
    desc = str(ti.get("description") or "")[:60]
    first = next((l for l in prompt.splitlines() if l.strip()), "")
    m = MARK.search(first)                         # 허락 줄은 지시문 첫 줄에만 — 룰 글과 같게
    root = data.get("cwd") or os.getcwd()
    if m:
        ok = m.group(1).splitlines()[0].strip()
        log(root, "\t".join([time.strftime("%Y-%m-%d %H:%M:%S"), os.path.basename(root),
                             os.environ.get("CLAUDE_CODE_SESSION_ID", "")[:8], ok[:120], desc]))
        load_head(desc)
        return 0
    near = [l for l in prompt.splitlines() if re.search(r"재권님.{0,20}허락\s*\**\s*[:：]|허락.{0,6}[:：].{0,6}재권님", l)]   # 허락 줄을 쓰려 한 줄만 — 본문 낱말은 「없음」 으로
    head = ("허락 줄의 꼴이 다릅니다 — 지시문 첫 줄 맨 앞이 「재권님 허락: 「말씀」(시각)」 이어야 지나갑니다(받은 줄: 「%s」)\n"
            % near[0].strip()[:60]) if near else "하위 작업자는 재권님 허락 줄이 있어야 띄웁니다.\n"
    live = live_allow()
    if live:
        head += "  살아 있는 허락 줄(작업우선순위가 적어 둠 · 줄 선 일이 셋 이상인 동안) — 이 줄을 지시문 첫 줄에 그대로:\n    %s\n" % live
    msg = (head +
           "  허락 받는 길 — 루트 룰 「일이 여럿이면 하위 작업자에게 나눈다」 의 「켜고 끄는 문턱」:\n"
           "    줄 선 일이 셋 이상이면 작업우선순위가 여쭙고 「실행해」 를 전해 줌 · 둘 이하면 세션이 맨 아래 확인란으로 직접 여쭘\n"
           "  꼴 — 지시문 첫 줄 맨 앞에:  재권님 허락: 「<받은 말씀 그대로>」(시각 · 창 · 장부 번호)\n"
           "  허락 줄은 기록(logs/subagent-ok.log)에 남습니다 — 받지 않고 적으면 위반입니다.")
    if MODE == "block":
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": msg}}, ensure_ascii=False))
    else:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "additionalContext": msg}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "하위 작업자 훅"))
