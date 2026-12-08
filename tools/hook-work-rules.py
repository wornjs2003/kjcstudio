# -*- coding: utf-8 -*-
# 우리말 이름: 업무 룰 넣기 훅
"""SessionStart 훅(처음 · 이어서 · /clear · 압축) — 그 세션이 늘 하는 업무와, 진행 중인 카드의 업무 룰 본문을 넣는다
(2026-12-08 재권님 「응」 · CLAUDE.md 「업무 룰 — 룰은 업무 종류별 파일에 두고, 그 업무를 시작할 때 넣는다」).
셈은 tools/work_rules.py 한 곳 · 이 훅은 따로 등록돼 1만 자 몫을 다른 시작 글과 나누지 않는다(창구 짚음 — 압축 뒤 넘침).
못 읽으면 막지 않고 한 줄(「못 넣음」)과 logs/work-rules.log."""
import importlib.util
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import work_rules as wr  # noqa: E402


PAGE = int(sys.argv[1]) - 1 if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0   # 몇째 쪽(1부터) — 설정에 쪽마다 한 줄
PAGES = 3                                            # 설정에 등록한 쪽 수 — .claude/settings.json 과 맞춘다


def main():
    try:
        json.load(sys.stdin)
    except Exception:
        pass
    if not wr.names():
        return 0                                    # 업무 폴더가 없는 옛 가지 — 조용히
    try:
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(ROOT, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        session = bc.session_name()
    except Exception as e:
        print("[업무 룰] 못 넣음 — 세션 이름을 못 얻었다(%s)" % type(e).__name__)
        wr.log("못 넣음 세션 이름 %s" % type(e).__name__)
        return 0
    if not session:
        print("[업무 룰] 못 넣음 — 세션 이름 모름 · 할 업무의 파일(.claude/work/<업무>.md)을 읽기 도구로 여십시오")
        wr.log("못 넣음 세션 이름 모름")
        return 0
    items = list(wr.standing(session) or [])
    label = bc.label_of(session)
    try:
        doc, _ = bc.read()
        for t in bc.tasks(doc):
            if bc.who_of(t) == label and (t.get("column") or "todo") == "doing" and t.get("work"):
                if t["work"] not in items:
                    items.append(t["work"])
    except Exception:
        if PAGE == 0:
            print("[업무 룰] 보드를 못 봐 진행 카드의 업무는 못 넣었다 — 카드를 진행으로 다시 둘 때 카드 도구가 찍는다")
    if PAGE == 0:
        wr.seen(session, reset=True)
    if not items:
        if PAGE:
            return 0
        print("[업무 룰 · %s] 늘 하는 업무 · 업무 칸 있는 진행 카드 없음 — 카드에 `--work <업무>` 를 적으면 그때 넣는다(업무 목록: %s)"
              % (session, " · ".join(wr.names())))
        return 0
    ps = wr.paged(items)
    if PAGE >= len(ps):
        return 0                                    # 이 쪽에 넣을 것이 없다
    print(ps[PAGE][0])
    if PAGE == 0:
        got = [n for t, ns in ps[:PAGES] for n in ns]          # 넣는 쪽에 실제로 든 업무만 「받음」 — 넘친 업무는 카드 도구가 뒤에 찍게(qa 시뮬)
        wr.mark(session, got)
        wr.log("넣음 %s — %s · %d쪽" % (session, " · ".join(got), len(ps)))
    if PAGE == PAGES - 1 and len(ps) > PAGES:
        left = [n for t, ns in ps[PAGES:] for n in ns]
        print("[업무 룰] 쪽이 모자란다 — 못 넣은 업무: %s · 읽기 도구(Read)로 .claude/work/<업무>.md 를 여십시오" % " · ".join(left))
    return 0


if __name__ == "__main__":
    sys.exit(main())
