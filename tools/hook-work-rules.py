# -*- coding: utf-8 -*-
# 우리말 이름: 업무 룰 넣기 훅
"""SessionStart 훅(처음 · 이어서 · /clear · 압축) — 그 세션이 늘 하는 업무와, 진행 중인 카드의 업무 룰 본문을 넣는다
(2026-12-08 재권님 「응」 · 룰 「업무 룰 — 업무 종류별 파일」).
셈은 tools/work_rules.py 한 곳 · 이 훅은 따로 등록돼 1만 자 몫을 다른 시작 글과 나누지 않는다(창구 짚음 — 압축 뒤 넘침).
못 읽으면 막지 않고 한 줄(「못 넣음」)과 logs/work-rules.log."""
import importlib.util
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:                                                # 세션 폴더 판이 낡아도 개발 폴더 판으로 돈다 — 자리 표(플레이북 4장)를 읽는 업무 룰 도구가 개발 폴더 것이다
    _spec = importlib.util.spec_from_file_location("hook_main_copy", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook_main_copy.py"))
    _hm = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_hm)
    _hm.run_main_copy(__file__)
except Exception:
    pass
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import work_rules as wr  # noqa: E402


PAGE = int(sys.argv[1]) - 1 if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0   # 몇째 쪽(1부터) — 설정에 쪽마다 한 줄
PAGES = 4                                            # 설정에 등록한 쪽 수 — .claude/settings.json 과 맞춘다


def _fill(t):
    """룰 글 속 「{세션:<열쇠>}」 「{팀:<열쇠>}」 를 지금 이름으로(담당 이름 읽기 fill) — 못 부르면 글 그대로."""
    try:
        import seat_names
        return seat_names.fill(t)
    except Exception:          # 안내 글 재료라 막지 않음
        return t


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
    cards = []                                      # 진행 카드의 업무 — 시작 때는 이름과 자리만(본문은 그 일을 할 때 읽기 도구로)
    label = bc.label_of(session)
    try:
        doc, _ = bc.read()
        for t in bc.tasks(doc):
            if bc.who_of(t) == label and (t.get("column") or "todo") == "doing" and t.get("work"):
                if t["work"] not in items and t["work"] not in cards:
                    cards.append(t["work"])
    except Exception:
        if PAGE == 0:
            print("[업무 룰] 보드를 못 봐 진행 카드의 업무는 못 넣었다 — 카드를 진행으로 다시 둘 때 카드 도구가 찍는다")
    if PAGE == 0:
        wr.seen(session, reset=True)
        if cards:
            # 2026-12-08 재권님 「니가 들고있는게 아니고 저장해서 거기를 바라보게」 · 「응 이거부터 해줘」 — 늘 하는 업무 본문은 그대로 넣고
            # 카드 길 업무는 자리만(창구 검토 — 늘 하는 업무까지 빼면 그 세션 문맥에서 본문이 영영 빠진다)
            print("[업무 룰 · 진행 카드] %s — 본문은 그 일을 할 때 읽기 도구(Read)로 연다(시작 글에는 안 싣는다)"
                  % " · ".join("%s(`.claude/work/%s.md`)" % (w, w) for w in cards))
            wr.log("자리만 %s — %s" % (session, " · ".join(cards)))
    if not items:
        if cards:
            return 0
        if PAGE:
            return 0
        print("[업무 룰 · %s] 늘 하는 업무 · 업무 칸 있는 진행 카드 없음 — 카드에 `--work <업무>` 를 적으면 그때 넣는다(업무 목록: %s)"
              % (session, " · ".join(wr.names())))
        return 0
    ps = wr.paged(items)
    pts = [w for w in wr.pointed() if w not in items]
    if PAGE == 0 and pts:
        print("[업무 룰 · 함께] %s — 본문은 그 일을 할 때 읽기 도구(Read)로 연다(시작 글에는 안 싣는다)"
              % " · ".join("%s(`.claude/work/%s.md`)" % (w, w) for w in pts))
    if PAGE >= len(ps):
        return 0                                    # 이 쪽에 넣을 것이 없다
    print(_fill(ps[PAGE][0]))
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
