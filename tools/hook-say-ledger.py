#!/usr/bin/env python3
# 우리말 이름: 말씀 넣기 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""재권님 말씀을 그날 보드 말씀 장부 카드에 글 그대로 쌓는다 — 말씀 받는 자리(UserPromptSubmit) · 모든 창.

재권님 「기억에 기대지 말고 기록에 기대는 방향으로 해」 → 「이대로 해」 · 저장 자리 「가 로 해」(2026-12-10 11:5x · 작업우선순위 창).
문안 temp/개념정의-말씀장부.md 2번 — 세션이 고르지 않는다 · 열린 ▶ 에 답하신 짧은 말은 「답」 줄로(짝을 안 묻는다).

장부 쓰기 셈은 카드 도구(tools/board-card.py 의 cmd_say) 한 곳 · 이 훅은 거르기만 한다.
막지 않는다 — 보드를 못 읽으면 logs/say-ledger.log 에 한 줄 남기고 지나간다(말씀은 막히지 않는다).
`KJC_SAY_HOOK=off` 로 끈다.
"""
import importlib.util
import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SHORT_ANSWER = 30          # ▶ 가 열린 뒤 이 글자 수 아래 말은 「답」 줄로 — 짐작 값(qa 재생으로 잰다)
ASK_HEADS = ("▶", "답 기다림(")   # 물음 끝줄 두 꼴 — 새 물음 ▶ · 걸린 물음 「답 기다림(시각 · 카드)」(「재권님이 확인하실 것은 맨 아래에 둔다」 1번 · 작업우선순위 잼 12:00 — 둘째 꼴을 못 봐 「응 그렇게 해」 가 말씀으로)
SKIP_HEAD = ("<", "/")     # 세션 메시지 · 작업 알림 · 명령(/clear 같은)은 말씀이 아니다
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(os.path.dirname(HERE), "logs", "say-ledger.log")


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def last_answer_has_box(path):
    """기록의 마지막 답 글 끝 열두 줄 안에 물음 끝줄(▶ · 답 기다림)이 있나 — 못 읽으면 False(「말씀」 으로 쌓는 쪽이 안전 — 짝을 물을 뿐)."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()[-400:]
    except (OSError, TypeError):
        return False
    for l in reversed(lines):
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if d.get("type") != "assistant":
            continue
        texts = [c.get("text", "") for c in (d.get("message") or {}).get("content") or [] if isinstance(c, dict) and c.get("type") == "text"]
        if not texts:
            continue
        return any(x.lstrip().startswith(ASK_HEADS) for x in "\n".join(texts).splitlines()[-12:])
    return False


def main():
    if os.environ.get("KJC_SAY_HOOK") == "off":
        return 0
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return 0
    text = (d.get("prompt") or "").strip()
    if not text or text.startswith(SKIP_HEAD) or "<cross-session-message" in text:
        return 0
    try:
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(HERE, "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        kind = "답" if len(text) <= SHORT_ANSWER and last_answer_has_box(d.get("transcript_path")) else "말씀"
        r = bc.cmd_say(text, bc.session_name() or "?", kind=kind, note=d.get("transcript_path") or "")
        log("%s %d · %s" % (kind, r.get("n", 0), text[:40]))
    except SystemExit as e:
        log("못 씀 — %s" % e)
    except Exception as e:
        log("못 씀 — %s" % type(e).__name__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
