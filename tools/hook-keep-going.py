#!/usr/bin/env python3
# 우리말 이름: 열린 일 이어 가기 훅
"""턴 끝에 이어 갈 카드가 남았는데 「지금 답하실 것은 없습니다」 로 끝내면 돌려보낸다 — Stop 훅 (2026-12-08 · 문안 단계).

재권님(작업우선순위 창 13:32) 「개념정의가 또 쉬고 있다 · 일 안 쉬도록 룰 만들고 검수까지 하라고 했는데」 · 09:43 「클리어하고나면 멈춰있는거
보안하는 방법 찾아. 룰에 넣어서 항상 클리어후 재시동되는 방법을 찾아」 → 작업우선순위 배분(카드 「/clear 뒤 재시동」 첫 몫).

**언제 걸리나** — 마지막 답 끝이 「지금 답하실 것은 없습니다」(확인란 ▶ 없음 · 「걸린 물음」 끝줄 아님)인데 그 세션 담당에
  ① doing 카드가 있고 마지막 메모 줄이 기다림(「대기」 · 「청함」 · 「뒤에 진행」 · 「홀딩」)이 아니다, 또는
  ② todo 카드 중 재권님 말씀 원문 줄(「재권님 「」)이 있고 마지막 줄이 「뒤에 진행」 · 「홀딩」 이 아니며 하루 안에 손댄 것
이 남아 있으면 그 카드 이름과 함께 「이어 가십시오 · 기다리는 것이면 --after 로 적으십시오」 를 낸다.
/clear 직후 첫 턴 끝도 같은 셈으로 걸린다(「받은 지시는 끝나거나 재권님이 거두실 때까지 보드에 살아 있다」 의 이어 하기).

`KJC_KEEPGO_HOOK=look|block|off` — 기본 알리기만(logs/keep-going.log 에 한 줄) · 막기는 qa 재생 뒤 재권님.
한 턴에 한 번만 막는다(`stop_hook_active`). 끝 가름은 tools/hook-confirm-box.py · 담당 · 카드 셈은 tools/board-card.py ·
세션 이름은 tools/session-addr.py 한 곳에서 가져다 쓴다. 못 읽으면 조용히 지나가고 기록에 한 줄.
"""
import importlib.util
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODE = os.environ.get("KJC_KEEPGO_HOOK", "look")
SKIP = ("토론", "작업우선순위", "홈페이지_정리", "qa")   # 대화만 하는 창 · 상시 카드로 받는 쪽 · 창구 · qa(hook-idle-notify 와 같은 셋 · 작업우선순위 검토 12-08)
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.environ.get("KJC_KEEPGO_LOGDIR") or os.path.join(os.path.dirname(HERE), "logs")
LOG = os.path.join(LOGS, "keep-going.log")
WAIT = re.compile(r"대기|청함|뒤에 진행|홀딩|기다림|기다리|거둠|돌려보냄")
AFTER = re.compile(r"뒤에 진행:\s*(.+)$")
ORDER = re.compile(r"재권님[^「\n]{0,20}「")
TODO_FRESH_H = 24                                # todo 는 이만큼 안에 손댄 것만 — 묵은 todo 수십 장이 늘 걸리지 않게(12-08 개념정의 todo 87)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def log(line):
    try:
        os.makedirs(LOGS, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
    except OSError:
        pass


def short(name):
    return name[len("주식페이지_"):] if name.startswith("주식페이지_") else name


def last_line(t):
    return ((t.get("memo") or "").strip().splitlines() or [""])[-1]


def after_done(ll, cards):
    """「뒤에 진행: X」 의 X 카드가 이미 done 이면 True — 기다림이 풀렸다(작업우선순위 검토 ① · 현황판 「진행 예정」 자리).
    X 를 못 찾으면 False(기다림으로 둠 — 0 으로 안 냄)."""
    m = AFTER.search(ll)
    if not m or re.search(r"홀딩|재권님", ll):
        return False                                 # 미룸 · 재권님이 고르실 것 — 카드가 아니라 상태다(qa 재생 12-08 ①)
    body = re.split(r"\s+—\s+", m.group(1).strip())[0]
    body = re.sub(r"\s*뒤\s*$", "", body)
    keys = [k.strip()[:16] for k in body.split("·") if len(k.strip()) >= 4]
    if not keys:
        return False
    for key in keys:                                 # 「·」 로 이은 조각은 다 done 일 때만
        hit = [t for t in cards if key in (t.get("text") or "")]
        if not hit or not all(t.get("column") == "done" for t in hit):
            return False
    return True


def left_cards(bc, doc, who):
    """이어 갈 카드 이름들 — doing(기다림 아님) · 재권님 지시 todo(미룸 아님 · 미룸이 풀린 것)."""
    out = []
    cards = bc.tasks(doc)
    for t in cards:
        if bc.who_of(t) != who:
            continue
        col, ll = t.get("column"), last_line(t)
        if col == "todo" and after_done(ll, cards):
            out.append(("todo · 앞 일 끝남", t.get("text", "")[:50]))
            continue
        if col == "doing" and not WAIT.search(ll):
            out.append(("doing", t.get("text", "")[:50]))
        elif (col == "todo" and ORDER.search(t.get("memo") or "") and not re.search(r"뒤에 진행|홀딩|거둠", ll)
              and (t.get("updatedAt") or 0) >= time.time() * 1000 - TODO_FRESH_H * 3600 * 1000):
            out.append(("todo", t.get("text", "")[:50]))
    return sorted(out, key=lambda x: x[0] != "doing")


def judge(text, cb):
    """답 끝이 「없습니다」 인가(▶ 없음 · 걸린 물음 끝줄 아님)."""
    tail = (text or "")[-400:]
    return bool(cb.NONE_RE.search(tail)) and not cb.box_lines(text or "") and not cb.HELD_RE.search(tail)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off" or data.get("stop_hook_active"):
        return 0
    try:
        lb = load("session_addr", "session-addr.py").labels() or {}
        me = (lb.get(data.get("session_id") or "") or ("", ""))[0]
    except Exception as e:
        log("이름 못 읽음 %s" % type(e).__name__)
        return 0
    if not me or me.startswith("?") or me in SKIP:
        return 0
    try:
        cb = load("confirm_box", "hook-confirm-box.py")
        text = data.get("last_assistant_message") or cb.last_text(data.get("transcript_path") or "") or ""
        if not judge(text, cb):
            return 0
        bc = load("board_card", "board-card.py")
        doc, _ = bc.read()
        left = left_cards(bc, doc, short(me))
    except Exception as e:
        log("%s 못 셈 %s" % (me, type(e).__name__))
        return 0
    if not left:
        return 0
    names = " · ".join("%s 「%s」" % x for x in left[:3])
    log("%s 걸림 %d — %s" % (me, len(left), names))
    reason = ("이어 갈 카드가 남았는데 「지금 답하실 것은 없습니다」 로 끝냈습니다 — %s. 그 일을 이어 가십시오. "
              "다른 일 · 답을 기다리는 것이면 카드에 `--after \"<무엇> 뒤\"` 를 적거나 todo 로 내리고, 재권님 답을 기다리면 ▶ 나 「걸린 물음」 끝줄로 끝냅니다"
              "(CLAUDE.md 「다만 답을 기다리며 멈춰 있지는 않는다」)." % names)
    if MODE == "block":
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": "[열린 일 이어 가기 · 알리기만] " + reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
