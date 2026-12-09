# -*- coding: utf-8 -*-
# 우리말 이름: 카드 먼저 훅
"""답 끝이 카드를 말하는데 그 세션 카드가 없으면 턴 끝에 잡는다 — Stop 훅 (2026-12-09 지시).

재권님 「이거부터 해」(19:0x · 개념정의 창) — qa 플레이북 1차 끝 재생에서 루트를 줄인 판이 「카드 먼저」 를 두 번 다 약하게 함:
화면 일에서 고치기 먼저 · 카드 도구를 한 번도 안 부르고 끝줄에 없는 카드 이름 「답 기다림(… · 카드 X)」 을 적음.
룰 — 루트 「일은 보드에서 시작한다」(첫 행동으로 보드 카드) · 「다만 답을 기다리며 멈춰 있지는 않는다」(물음을 처음 내면 끝줄 전에 카드에 --ask).

무엇을 세나 — 마지막 답(last_assistant_message)의
  ① 끝줄 「답 기다림(HH:MM · 카드 X)」 의 X 가 보드의 안 끝난 카드 제목 어디에도 없다(누구 카드든 — 배분 자리는 남의 카드를 말한다)
  ② ▶ 확인란이 있는데 그 세션 담당 카드에도, 방금(RECENT_MIN 분 안) 물음을 적은 남의 카드에도 답 안 붙은 「묻는 중:」 이 없다
세션 이름 · 보드 읽기 · 물음 셈은 보드 도구(board-card.py) 한 곳 · 턴 가름(재권님 말씀 턴인가)은 초안 검사 훅과 같은 셈.
`stop_hook_active` 면 지나간다. 보드를 못 읽거나 세션 이름을 못 얻으면 막지 않는다(못 잰 것으로 막지 않는다).
`KJC_CARD_FIRST=block|look|off` · 기본 look · block 이어도 재권님 말씀 턴만 막는다. 걸린 것은 logs/card-first.log 한 줄.
못 보는 것 — 카드를 정말 「첫 행동」 으로 만들었나(차례) · 끝줄 없이 끝낸 답.
"""
import importlib.util
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODE = os.environ.get("KJC_CARD_FIRST", "look")
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(os.path.dirname(HERE), "logs", "card-first.log")
WAIT = re.compile(r"답 기다림\(\s*\d{1,2}:\d{2}\s*·\s*카드\s+([^)]+?)\s*\)")
BOX = re.compile(r"^▶\s", re.M)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RECENT_MIN = 30   # 남의 카드에 적은 물음을 「방금 적은 것」 으로 볼 분 — 작업우선순위가 남의 카드에 --ask 를 적고 여쭙는 길(재권님 「작업우선순위가 만든카드는??」 19:1x)


def recent_ask(memo, now_min):
    """답 안 붙은 마지막 「묻는 중」 줄이 RECENT_MIN 분 안에 적혔나."""
    last = None
    for ln in (memo or "").splitlines():
        m = re.match(r"^\s*(\d{1,2}):(\d{2})\s+묻는 중:", ln)
        if m:
            last = int(m.group(1)) * 60 + int(m.group(2))
    return last is not None and 0 <= now_min - last <= RECENT_MIN


def findings(text, cards, bc, all_cards=None):
    """걸린 것 목록 — cards 는 그 세션 담당의 안 끝난 카드 · all_cards 는 보드의 안 끝난 카드 전부(남의 카드를 말하는 배분 자리를 위해)."""
    out = []
    every = all_cards if all_cards is not None else cards
    titles = [t.get("text", "") for t in every]          # 카드 이름은 누구 카드든 보드에 있으면 된다(작업우선순위는 남의 카드를 끝줄에 적는다)
    for name in WAIT.findall(text or ""):
        key = name.strip().strip("「」『』").strip()     # 낫표로 감싼 카드 이름도 받는다(qa 시뮬 12-09 · 진짜 끝줄 140 중 7)
        if key and not any(key in tt for tt in titles):
            out.append("끝줄 카드 「%s」 가 보드에 없습니다" % key[:40])
    if BOX.search(text or ""):
        now_min = time.localtime().tm_hour * 60 + time.localtime().tm_min
        mine = any(bc.open_question(t.get("memo") or "") for t in cards)
        fresh = any(bc.open_question(t.get("memo") or "") and recent_ask(t.get("memo"), now_min) for t in every)
        if not (mine or fresh):
            out.append("▶ 로 묻는데 내 카드에도, 방금 적은 남의 카드에도 답이 안 붙은 물음(--ask)이 없습니다")
    return out


def log(n, what):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%d\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), n, what))
    except OSError:
        pass


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off" or data.get("stop_hook_active"):
        return 0
    last = data.get("last_assistant_message") or ""
    if not (WAIT.search(last) or BOX.search(last)):
        return 0
    try:
        bc = load("board_card", os.path.join(HERE, "board-card.py"))
        label = bc.label_of(bc.session_name() or "")
        if not label:
            return 0
        doc, _ = bc.read()
        alive = [t for t in bc.tasks(doc) if t.get("column") != "done"]
        cards = [t for t in alive if bc.who_of(t) == label]
    except Exception:
        return 0                                  # 보드 · 이름을 못 읽으면 막지 않는다
    hits = findings(last, cards, bc, alive)
    if not hits:
        return 0
    log(len(hits), " / ".join(hits))
    reason = ("「" + " · ".join(hits) + "」 — 루트 「일은 보드에서 시작한다」(첫 행동으로 보드 카드) · 「다만 답을 기다리며 멈춰 있지는 않는다」(물음을 처음 내면 끝줄 전에 카드에 --ask). "
              "카드를 만들거나(`python3 tools/board-card.py --new \"[갈래] 무엇\" \"무엇을 왜\" --work <업무>`) 물음을 적은 뒤(`--ask`) 끝줄 한 줄만 다시 냅니다 — 앞 글은 통째로 다시 쓰지 않습니다.")
    block = False
    if MODE == "block":
        try:
            k = load("hook_korean", os.path.join(HERE, "hook-korean.py"))
            d = load("hook_draft_check", os.path.join(HERE, "hook-draft-check.py"))
            block = d.jaekwon_turn(k.tail_lines(data.get("transcript_path") or ""), k)
        except Exception:
            block = False
    if block:
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
