# -*- coding: utf-8 -*-
# 우리말 이름: 초안 검사 안 돌림 훅
"""재권님께 가는 긴 답을 초안 검사(tools/answer-check.py) 없이 냈으면 턴 끝에 잡는다 — Stop 훅 (2026-12-08 지시).

재권님 「영어로 실수한 부분 재발안되도록 룰 확인해서 보완해」(12-08 17:3x · 개념정의 창).
그날 17:35 개념정의 마지막 답이 통째로 영어였다 — 한국어 훅은 글이 화면에 나간 뒤에 막았고, 그 답에는 초안 검사를 안 돌렸다.
초안 검사는 「재권님께 여쭙는 글은 읽기 쉽게」 6번(내기 전에 초안을 잰다)에 있었지만 **기억해야 지켜지는 줄**이었다.
답 끝 훅은 글이 나간 뒤에 돌아 그 글을 못 막는다 — 이 훅은 **다음 답부터 초안 검사를 돌리게** 만드는 자리다.

무엇을 세나 — 마지막 답(last_assistant_message)이 MIN_CHARS 보다 길고, 이번 턴(마지막 사람 말 · 세션 메시지 뒤)의
도구 호출 가운데 명령에 「answer-check.py」 가 든 것이 하나도 없으면 걸린다. 끝줄만인 짧은 답은 안 센다.
턴 가름은 한국어 훅(hook-korean.py)의 셈을 가져다 쓴다 — 두 벌 두지 않는다.
`stop_hook_active` 면 지나간다(이미 다른 훅에 막혀 다시 쓰는 턴).

막을 때 돌려주는 글은 「다시 쓰지 말고 방금 글을 재고 끝줄만」 — 막힌 글도 재권님 화면에 보이므로 더 보이는 것은 끝줄 한 줄이다.
`KJC_DRAFT_HOOK=block|look|off` · 기본 look(알리기만 — 사람 화면에만 보임). 걸린 것은 logs/draft-check.log 에 한 줄.
block 이어도 **재권님 말씀으로 시작한 턴만 막는다** — 세션 메시지 · 작업 알림으로 시작한 턴은 알리기만(재권님 「가」 12-08 18:2x · 17:42 물음).
못 보는 것 — 초안 검사를 돌린 글과 실제로 낸 글이 같은지 · 도구 사이 중간 안내(그것은 hook-korean-early.py).

**글을 잰다 · 돌렸나를 세지 않는다** — 안 돌린 긴 답도 이 자리에서 초안 검사 여섯 갈래(answer-check.checks — 셈 한 곳)로 재서
걸린 것이 없으면 조용히 지나가고 · 걸렸을 때만 걸린 줄을 들어 막는다. 「돌렸나」 만 세면 깨끗한 글도 막혀 같은 답이 두 번 나간다.
기록 줄 끝 칸 — 깨끗 · 걸림 N · 못 잼 · 다름(잰 초안과 낸 글이 다름).
"""
import importlib.util
import json
import os
import re
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook_guard  # noqa: E402 — 엄격 스위치 · 파일 다시 읽기(훅 고장 감싸개)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
try:
    import hook_retry as _retry
except Exception:
    _retry = None

MODE = os.environ.get("KJC_DRAFT_HOOK", "look")
SAME = 0.4        # 낸 글과 초안이 이만큼 겹쳐야 「잰 글을 냈다」 — 이 세션 재생: 다듬어 낸 한국어 0.61~0.87 · 영어로 옮겨 낸 글 0.09 · qa 재생으로 다듬는다
MIN_CHARS = 200     # 이보다 짧은 답(끝줄 · 한두 줄 알림)은 안 센다 — 짐작 값 · qa 재생으로 다듬는다
RUN = re.compile(r"(?:^|[;&|(\s])python3?\s+(?:\S*/)?tools/answer-check\.py")
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(os.path.dirname(HERE), "logs", "draft-check.log")


def _korean():
    spec = importlib.util.spec_from_file_location("hook_korean", os.path.join(HERE, "hook-korean.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def drafts(lines, k):
    """이번 턴에 answer-check.py 로 잰 초안 글들(heredoc 몸) — 없으면 빈 목록."""
    out = []
    start = 0
    for i, line in enumerate(lines):
        if k.turn_start(line):
            start = i + 1
    for line in lines[start:]:
        if "answer-check.py" not in line:
            continue
        r = k._row(line)
        if not r or r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        for b in (r.get("message") or {}).get("content") or []:
            cmd = (b.get("input") or {}).get("command") or "" if isinstance(b, dict) and b.get("type") == "tool_use" else ""
            if not RUN.search(cmd):
                continue
            m = re.search(r"<<\s*'?(\w+)'?\n(.*)\n\1\s*$", cmd, re.S)
            if m:
                out.append(m.group(2))
    return out


def same_as_draft(last, ds):
    """낸 글이 잰 초안 중 하나와 거의 같나 — 초안을 재고 다른 글(다른 말)로 낸 것을 잡는다(12-08 17:49 영어로 옮겨 낸 일)."""
    import difflib
    norm = lambda t: re.sub(r"\s+", "", t)
    return any(difflib.SequenceMatcher(None, norm(last), norm(d)).ratio() >= SAME for d in ds)


def ran_check(lines, k):
    """이번 턴 줄들에서 answer-check.py 를 부른 도구 호출이 있나 — 있으면 True."""
    start = 0
    for i, line in enumerate(lines):
        if k.turn_start(line):
            start = i + 1                         # 이번 턴은 마지막 사람 말 · 세션 메시지 뒤부터
    for line in lines[start:]:
        if "answer-check.py" not in line:
            continue
        r = k._row(line)
        if not r or r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        for b in (r.get("message") or {}).get("content") or []:
            # 실제로 돌린 것만 — 그 파일을 읽거나 고친 호출(cat · sed · Edit)은 안 센다(만들며 시험하다 헛통과로 찾음)
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash" \
                    and RUN.search((b.get("input") or {}).get("command") or ""):
                return True
    return False


def jaekwon_turn(lines, k):
    """이번 턴을 연 줄이 재권님 말씀인가 — 세션 메시지 · 작업 알림이면 False · 턴 시작을 못 찾으면 False(못 잰 것을 막는 쪽으로 읽지 않는다 · qa 18:3x).
    턴 가름은 한국어 훅의 turn_start 한 곳(isMeta 줄 · 그림 읽기는 턴을 안 연다)."""
    for line in reversed(lines):
        if k.turn_start(line):
            return not any(m in k._text(k._row(line) or {}) for m in k.PEER_MARKS)
    return False


def hits_of(last):
    """낸 글을 초안 검사 여섯 갈래로 잰 걸린 줄 목록 — 「못 잼」 줄은 뺀다(못 잰 것으로 막지 않는다) · 도구를 못 부르면 None."""
    try:
        spec = importlib.util.spec_from_file_location("answer_check", os.path.join(HERE, "answer-check.py"))
        ac = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ac)
        return [(lab, x) for lab, xs in ac.checks(last) for x in xs if not x.startswith("못 잼")]
    except Exception:
        if hook_guard.STRICT:
            raise
        return None


def needs_check(last):
    return len((last or "").strip()) >= MIN_CHARS


def log(path, n, what="안 돌림"):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\t%d\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), os.path.basename(path or "-"), n, what))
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
    if not needs_check(last):
        return 0
    path = data.get("transcript_path") or ""
    try:
        k = _korean()
        lines = k.tail_lines(path)
    except Exception:
        if hook_guard.STRICT:
            raise
        return 0                                  # 못 읽으면 막지 않는다
    block = MODE == "block" and jaekwon_turn(lines, k)
    if ran_check(lines, k):
        ds = drafts(lines, k)
        if not ds or same_as_draft(last, ds):
            return 0                              # 초안을 못 뽑았으면(파일로 넘김 등) 지나간다
        log(path, -len(last.strip()), "다름")
        reason = ("초안 검사를 돌린 글과 실제로 낸 글이 다릅니다 — 잰 초안을 그대로 내십시오(다른 말로 옮겨 쓰면 검사가 빈다 · 12-08 17:49 한국어 초안을 재고 영어로 낸 일). "
                  "방금 글은 다시 쓰지 말고, 걸린 것이 있으면 그 줄만 고쳐 끝줄과 함께 냅니다.")
        if block:
            print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
        else:
            print(json.dumps({"systemMessage": reason}, ensure_ascii=False))
        return 0
    hits = hits_of(last)
    if hits is None:
        log(path, len(last.strip()), "못 잼")
        return 0                                  # 검사 도구를 못 불렀으면 막지 않는다 — 못 잰 것으로 막지 않는다(qa 시뮬 12-09)
    if not hits:
        log(path, len(last.strip()), "깨끗")
        return 0                                  # 안 돌렸어도 글이 깨끗하면 막지 않는다 — 막으면 같은 답이 두 번 나간다
    log(path, len(last.strip()), "걸림 %d" % len(hits))
    listed = " / ".join("%s — %s" % (lab, x) for lab, x in (hits or [])[:4])
    reason = ("초안 검사 없이 낸 답에 걸린 줄이 있습니다 — CLAUDE.md 「재권님께 여쭙는 글은 읽기 쉽게」 6번(내기 전에 초안을 잰다)" +
              (" · 걸린 것: " + listed if listed else "") + ". "
              "방금 글을 통째로 다시 쓰지 말고 걸린 줄만 고쳐 끝줄과 함께 냅니다. "
              "다음 답부터는 내기 전에 `python3 tools/answer-check.py` 로 먼저 잽니다.")
    if block:
        print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry and hasattr(_retry, "add") else reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "초안 검사 안 돌림 훅"))
