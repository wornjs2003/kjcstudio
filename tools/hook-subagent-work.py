# -*- coding: utf-8 -*-
# 우리말 이름: 하위 작업자 업무 요지 훅
"""SubagentStart 훅 — 하위 작업자가 뜰 때 그 하위 문맥에 상위 세션의 업무 요지를 넣는다 (2026-12-11 · 구멍 4).

재권님 「구멍 넷을 먼저 메우고  검증하고  줄이고 검증한다. 새는곳은 없게 근본적인 방향으로 한다.」(12-11 15:16 · 작업우선순위 창) ·
안 temp/토론-루트설명서-줄이기안.md 3절 구멍 4 「하위 작업자는 루트만 받음 — 업무 몫은 하위 작업자 훅이 지시문에 그 업무 요지를 붙임」.

    길    지시문(PreToolUse updatedInput)을 바꾸지 않고 SubagentStart 의 additionalContext 로 넣는다 — 하위 문맥에 첫 프롬프트 전에 들어간다
          (공식 hooks · sub-agents 문서 · 12-11 개념정의 확인). 지시문을 바꾸면 자동 모드가 그 부름을 다시 심사해 하위 띄우기가 멈출 수 있다
    무엇  상위 세션의 늘 하는 업무 + 진행 카드 업무마다 업무 파일 「머리」 덩어리(한 줄 · 하지 않는 것 · 끝 · 막는 장치) + 본문 자리
          — 본문 통째는 넣지 않는다(요지 · 하위는 그 파일을 읽기 도구로 열 수 있다)
    빼는 것  읽기만 하는 하위(Explore · claude-code-guide · web-fetch · Plan) — 일을 나누는 것이 아니라 찾아보는 것이다(하위 작업자 훅과 같은 결)
    못 읽으면  막지 않는다(이 훅은 막는 자리가 없다) · 「업무 요지 못 넣음」 한 줄과 logs/work-rules.log
"""
import importlib.util
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
READ_ONLY = {"Explore", "claude-code-guide", "web-fetch", "Plan"}
LIMIT = 9000                                         # 훅 글 1만 자에서 잘린다(공식 hooks) — 머리 몫을 남긴다


def head_block(text):
    """업무 파일의 「**머리**」 덩어리 — 머리 줄부터 다음 빈 줄 뒤 첫 머리 아닌 줄 앞까지 · 없으면 첫 열 줄."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.strip() == "**머리**":
            out = []
            for l2 in lines[i + 1:]:
                if out and not l2.strip():
                    break
                if l2.strip():
                    out.append(l2)
            return "\n".join(out)
    return "\n".join(lines[:10])


def emit(ctx):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": ctx}}, ensure_ascii=False))


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    if (data.get("agent_type") or "") in READ_ONLY:
        return 0
    try:
        import work_rules as wr
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(ROOT, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        session = bc.session_name()
        items = list(wr.standing(session) or []) if session else []
        label = bc.label_of(session) if session else None
        doc, _ = bc.read()
        for t in bc.tasks(doc):
            if label and bc.who_of(t) == label and (t.get("column") or "todo") == "doing" and t.get("work") and t["work"] not in items:
                items.append(t["work"])
    except Exception as e:
        emit("[업무 요지] 못 넣음 — %s · 상위가 맡긴 일의 업무 파일(.claude/work/<업무>.md)을 읽기 도구로 여십시오" % type(e).__name__)
        try:
            wr.log("하위 요지 못 넣음 %s" % type(e).__name__)
        except Exception:
            pass
        return 0
    if not items:
        return 0
    parts = ["[업무 요지 · 상위 세션 %s] 하위 작업자도 이 업무 룰을 따른다 — 본문은 자리의 파일을 읽기 도구(Read)로 연다 · 화면 확인 · 커밋 · 합치기 · 개발 서버와 메인 자리는 상위 몫(루트 「일이 여럿이면 하위 작업자에게 나눈다」 5번)" % session]
    used = len(parts[0])
    for n in items:
        b = wr.body(n)
        if b is None:
            continue
        piece = "· %s(`.claude/work/%s.md`)\n%s" % (n, n, head_block(b))
        if used + len(piece) > LIMIT:
            parts.append("· %s — 넘침 · `.claude/work/%s.md` 를 여십시오" % (n, n))
            continue
        parts.append(piece)
        used += len(piece)
    emit("\n\n".join(parts))
    wr.log("하위 요지 %s — %s" % (session, " · ".join(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
