#!/usr/bin/env python3
# 우리말 이름: 룰 탭 정의 글 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""단타 코드를 짜는 세션에 투자전략 「룰」 탭 정의 글을 넣어 준다 (2026-12-03 재권님 「만들어」).

까닭 — 정의 글은 서버 룰 문서(git 밖)에 있어 세션이 시작할 때 안 읽힌다. 없으면 「기준은 탭 글」 이 기억해야 지켜지는 룰이 된다.
읽는 셈은 tools/rule-text.py 한 곳(8765 GET → 못 읽으면 main 기본 글 · 까닭 가름).

두 자리(같은 파일 · hook_event_name 으로 가름)
    SessionStart   그 세션 담당의 doing 카드 제목에 「단타」 · 「dt30」 이 있으면 글 전문을 넣는다
    PreToolUse     ① 고치려는 파일 이름에 dt30 이 있거나 셸 명령에 dt30 이 있고(셸로 고치는 길 · qa 12-03) 이 세션이 아직 안 받았으면 전문
                   ② 이미 받은 세션인데 글이 바뀌었으면 바뀐 칸만 — 셈은 CHECK_SEC 마다 한 번(도구 호출마다 서버를 안 부른다)
막지 않는다 · 읽기만 · 못 읽으면 SessionStart 에서만 한 줄 + logs/rule-text.log.
받은 판은 세션마다 임시 폴더 한 파일 {칸: 글 해시} — 같은 것을 두 번 안 넣는다.
"""

import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.path.join(tempfile.gettempdir(), "claude-rule-text")
MAX_CHARS = 9000           # 넣는 글 한도 — 넘으면 칸 제목만 + 읽는 명령
CHECK_SEC = 120            # 받은 세션이 「바뀌었나」 를 다시 보는 사이(초)
WORDS = ("단타", "dt30")     # 「단타 일」 카드 낱말 · 파일 이름은 dt30


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def log(msg):
    try:
        os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
        with open(os.path.join(ROOT, "logs", "rule-text.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%m-%d %H:%M"), msg))
    except Exception:
        pass


def emit(event, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, ensure_ascii=False))


def sig(data):
    return {"%s:%s" % (tab, x.get("id")): hashlib.sha1(json.dumps(x.get("body"), ensure_ascii=False).encode()).hexdigest()[:12]
            for tab in ("rule", "stock") for x in (data.get(tab) or [])}


def state_path(sid):
    return os.path.join(STATE_DIR, "%s.json" % (sid or "nosid"))


def load(sid):
    try:
        with open(state_path(sid), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save(sid, st):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        p = state_path(sid)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(st, f)
        os.replace(p + ".tmp", p)
    except Exception:
        pass


def full(rt, data, head):
    t = rt.render(data, head)
    if len(t) > MAX_CHARS:
        t = rt.render(data, head, brief=True) + "\n(글이 길어 제목만 — 전문은 `python3 tools/rule-text.py`)"
    return "[룰 탭 정의 글]\n" + t


def dt30_session():
    """그 세션 담당 doing 카드에 단타 낱말이 있나 — 못 보면 False(편집 전 훅이 받는다)."""
    try:
        bc = _mod("board_card", "tools/board-card.py")
        label = bc.label_of(bc.session_name())
        if not label:
            return False
        doc, _ = bc.read()
        for t in bc.tasks(doc):
            if bc.who_of(t) == label and (t.get("column") or "todo") == "doing":
                title = t.get("text") or ""
                if any(w in title for w in WORDS):
                    return True
    except Exception as e:
        log("카드 못 읽음 (%s)" % type(e).__name__)
    return False


def main():
    try:
        data_in = json.loads(sys.stdin.read() or "{}")
    except Exception:
        data_in = {}
    event = data_in.get("hook_event_name") or "SessionStart"
    sid = data_in.get("session_id")
    st = load(sid)
    if event == "SessionStart":
        if not dt30_session():
            return 0
        rt = _mod("rule_text", "tools/rule-text.py")
        data, head = rt.fetch(data_in.get("cwd") or ROOT)
        if data is None:
            log("시작 — " + head)
            emit(event, "[룰 탭 정의 글] " + head + " — `python3 tools/rule-text.py` 로 다시 보십시오")
            return 0
        save(sid, {"sig": sig(data), "at": time.time()})
        emit(event, full(rt, data, head))
        return 0
    # PreToolUse
    ti = data_in.get("tool_input") or {}
    fp = os.path.basename(str(ti.get("file_path") or ti.get("notebook_path") or ""))
    tool = data_in.get("tool_name")
    first = st is None and ((tool in ("Edit", "Write", "MultiEdit", "NotebookEdit") and "dt30" in fp)
                            or (tool == "Bash" and "dt30" in str(ti.get("command") or "")))   # 셸로 고치는 길(cat > · sed -i) — 읽기도 한 번은 받는다(qa 12-03 시뮬)
    recheck = st is not None and time.time() - float(st.get("at") or 0) >= CHECK_SEC
    if not first and not recheck:
        return 0
    rt = _mod("rule_text", "tools/rule-text.py")
    data, head = rt.fetch(data_in.get("cwd") or ROOT)
    if data is None:
        log("도구 — " + head)
        if st is not None:
            st["at"] = time.time()
            save(sid, st)
        return 0
    now = sig(data)
    if first:
        save(sid, {"sig": now, "at": time.time()})
        emit("PreToolUse", full(rt, data, head))
        return 0
    changed = {k for k, v in now.items() if (st.get("sig") or {}).get(k) != v}
    save(sid, {"sig": now, "at": time.time()})
    if changed:
        emit("PreToolUse", "[룰 탭 정의 글 — 바뀐 칸]\n" + rt.render(data, head, only=changed))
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
    try:
        sys.exit(main())
    except Exception as e:                 # 훅은 막지 않는다
        log("훅 오류 (%s)" % type(e).__name__)
        sys.exit(0)
