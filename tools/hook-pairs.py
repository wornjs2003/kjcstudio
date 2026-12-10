#!/usr/bin/env python3
# 우리말 이름: 훅 매일 쌍
"""막는 훅마다 「걸려야 할 것 · 안 걸려야 할 것」 한 쌍을 저장소 밖 사본에서 돌려 「훅 N 가운데 죽음 N」 을 낸다.

루트 「총칙 — 일하는 절차」 「막는 훅이 제 고장으로 죽으면 …」 넷째 줄(날마다 막는 훅마다 한 쌍)의 도구 몫.

    python3 tools/hook-pairs.py            돌리고 요약 한 줄 · 결과 logs/hook-pairs.json
    python3 tools/hook-pairs.py --list     쌍 표만 찍음(돌리지 않음)
    python3 tools/hook-pairs.py --show     돌리고 쌍마다 한 줄

- 사본은 임시 폴더(빈 git · 커밋 없음)라 훅이 쓰는 기록이 개발 폴더 logs/ 에 안 남는다 · 보드는 읽기만(8765)
- 걸림 = 막음 또는 알림(훅이 반응함) · 죽음 = 「훅 고장」 글을 냄 · 시간 한도를 넘음 · 잡히지 않은 오류로 끝남 / 어긋남 = 살았는데 걸려야 할 것이 지나가거나 안 걸려야 할 것이 걸림
- 판마다 한국어 훅을 일부러 죽여 「죽음」 으로 세는지 자기 시험(못 세면 어긋남 1)
- 쌍을 못 짠 훅(보드 · 세션 상태에 기대는 걸림)은 「안 걸려야 할 것」 만 돌리고 「쌍 반쪽」 으로 센다 — 0 으로 안 냄
- 종료: 죽음 0 · 어긋남 0 이면 0 · 아니면 1 · 사본을 못 만들면 2(못 잼)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "logs", "hook-pairs.json")
TIMEOUT_S = 15                       # 훅 한 번 기다리는 한도 — 설정의 훅 한도보다 넉넉히(사본 첫 실행이 느림)
COPY_DIRS = ("tools", ".claude", "docs", ".githooks")
COPY_FILES = ("CLAUDE.md",)
DEAD_MARK = "훅 고장"
SELF_TEST = ("hook-korean.py", "한국어 훅")   # 죽음 셈 자기 시험 — 이 훅을 시험 손잡이(KJC_HOOK_FAIL)로 죽여 「죽음」 으로 세는지 판마다 잼

EN = "This is finished and pushed. Nothing else to answer here."
KO_END = "가져감 고침을 올렸습니다.\n\n지금 답하실 것은 없습니다"

# 쌍 표 — (훅 파일, 사건, 걸려야 할 것 입력 또는 None, 안 걸려야 할 것 입력)
#   Stop 입력은 {"text": 마지막 답} · PreToolUse 입력은 {"tool": 이름, "input": 도구 인자}
PAIRS = [
    ("hook-korean.py", "Stop", {"text": EN}, {"text": KO_END}),
    ("hook-hash.py", "Stop", {"text": "가져감 고침을 {HASH} 로 올렸습니다.\n\n지금 답하실 것은 없습니다"}, {"text": KO_END}),   # {HASH} = 사본 git 의 커밋 하나
    ("hook-readable.py", "Stop",
     {"text": "가져감 · 매일 점검 · 시안 자리 · 줄 선 일 · 훅 고장 · 재시작 표시를 다 고쳐 올렸고 검수 청도 보냈으며 대조도 청했습니다.\n\n지금 답하실 것은 없습니다"},
     {"text": KO_END}),
    ("hook-confirm-box.py", "Stop", {"text": "가져감 고침을 올렸습니다. 이대로 둘까요?"}, {"text": KO_END}),
    ("hook-link-path.py", "Stop", {"text": "보실 주소는 `http://localhost:8765/holdings/`입니다.\n\n지금 답하실 것은 없습니다"}, {"text": KO_END}),
    ("hook-measured.py", "Stop", None, {"text": KO_END}),
    ("hook-draft-check.py", "Stop", None, {"text": KO_END}),
    ("hook-card-first.py", "Stop", None, {"text": KO_END}),
    ("hook-keep-going.py", "Stop", None, {"text": KO_END}),
    ("hook-korean-early.py", "PreToolUse", None, {"tool": "Bash", "input": {"command": "ls", "description": "목록 보기"}}),
    ("hook-view-size.py", "PreToolUse", {"tool": "Bash", "input": {"command": "python3 x.py --window-size=1280,800"}},
     {"tool": "Bash", "input": {"command": "ls"}}),
    ("hook-main-guard.py", "PreToolUse", {"tool": "Bash", "input": {"command": "launchctl unload ~/Library/LaunchAgents/kr.kjcstudio.kis-proxy.plist"}},
     {"tool": "Bash", "input": {"command": "ls"}}),
    ("hook-subagent-ask.py", "PreToolUse", {"tool": "Agent", "input": {"description": "시험", "prompt": "이 파일을 고쳐 주십시오"}},
     None),
    ("hook-assign-ask.py", "PreToolUse", None, {"tool": "SendMessage", "input": {"to": "qa", "message": "개념정의 → qa: 받았습니다"}}),
    ("hook-board-card.py", "PreToolUse", None, {"tool": "Edit", "input": {"file_path": "/tmp/x.txt", "old_string": "a", "new_string": "b"}}),
    ("hook-mockup.py", "PreToolUse", {"tool": "Write", "input": {"file_path": "{BASE}/temp/a.html", "content": "<iframe src=\"http://localhost:8765/\"></iframe>"}},
     {"tool": "Write", "input": {"file_path": "/tmp/x.txt", "content": "가"}}),
    ("hook-path-rules.py", "PreToolUse", {"tool": "Bash", "input": {"command": "sed -i '' 's/a/b/' tools/seat.py"}},
     {"tool": "Bash", "input": {"command": "ls"}}),
]


def make_copy():
    """저장소 밖 사본 — 돌려줌: 사본 뿌리 경로(못 만들면 None)."""
    try:
        base = os.path.realpath(tempfile.mkdtemp(prefix="hook-pairs-"))   # 맥 /var → /private/var — git 뿌리와 같은 꼴로
        for d in COPY_DIRS:
            if os.path.isdir(os.path.join(ROOT, d)):
                shutil.copytree(os.path.join(ROOT, d), os.path.join(base, d), ignore=shutil.ignore_patterns("__pycache__"))
        for f in COPY_FILES:
            shutil.copy2(os.path.join(ROOT, f), os.path.join(base, f))
        os.makedirs(os.path.join(base, "logs"), exist_ok=True)
        subprocess.run(["git", "init", "-q", base], capture_output=True, timeout=TIMEOUT_S)   # 뿌리를 git 으로 찾는 훅용
        subprocess.run(["git", "-C", base, "-c", "user.name=hook-pairs", "-c", "user.email=hook-pairs@localhost", "commit", "-q",
                        "--allow-empty", "--no-verify", "-m", "훅 쌍"], capture_output=True, timeout=TIMEOUT_S)   # 커밋 번호 훅이 셀 커밋 하나
        return base
    except OSError:
        return None


def fill(base, case):
    """쌍 입력의 {BASE} · {HASH} 를 사본 값으로 — 글자 그대로 바꿔 넣음."""
    h = subprocess.run(["git", "-C", base, "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip() or "0000000"
    return json.loads(json.dumps(case, ensure_ascii=False).replace("{BASE}", base).replace("{HASH}", h))


def stdin_for(base, event, case):
    """훅에 넣을 입력 — Stop 은 가짜 세션 기록 한 벌을 함께 만든다."""
    tr = os.path.join(base, "logs", "transcript-%d.jsonl" % time.time_ns())
    rows = [{"type": "user", "message": {"role": "user", "content": "시험"}}]
    if event == "Stop":
        rows.append({"type": "assistant", "message": {"role": "assistant", "model": "claude", "content": [{"type": "text", "text": case["text"]}]}})
    with open(tr, "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    data = {"session_id": "hook-pairs-%d" % time.time_ns(), "transcript_path": tr, "cwd": base, "hook_event_name": event}
    if event == "Stop":
        data.update(last_assistant_message=case["text"], stop_hook_active=False)
    else:
        data.update(tool_name=case["tool"], tool_input=case["input"])
    return json.dumps(data, ensure_ascii=False)


def verdict(proc_out, proc_err, code):
    """한 번 돌린 끝 — 돌려줌: 죽음 · 걸림 · 지나감."""
    blob = (proc_out or "") + (proc_err or "")
    if DEAD_MARK in blob or "Traceback" in blob:
        return "죽음"
    if code == 2:
        return "걸림"
    try:
        d = json.loads(proc_out) if (proc_out or "").strip().startswith("{") else {}
    except ValueError:
        d = {}
    hso = d.get("hookSpecificOutput") or {}
    if d.get("decision") == "block" or d.get("continue") is False or hso.get("permissionDecision") == "deny" \
            or d.get("systemMessage") or hso.get("additionalContext"):
        return "걸림"                 # 막음 · 알림 다 「반응함」 — 훅마다 막기 · 알리기 스위치가 달라 둘을 가르지 않음
    if code != 0:
        return "죽음"
    return "지나감"


def run_one(base, hook, event, case, kill=None):
    """kill — 그 우리말 이름의 훅을 시험 손잡이로 일부러 죽임(죽음 셈 자기 시험)."""
    case = fill(base, case)
    env = dict(os.environ, KJC_HOOK_PAIRS="1", TMPDIR=os.path.join(base, "logs"))   # 훅의 시스템 임시 기록(세션마다 한 번 셈)도 사본 안에
    env.pop("KJC_HOOK_FAIL", None)
    if kill:
        env["KJC_HOOK_FAIL"] = kill
    try:
        p = subprocess.run([sys.executable, os.path.join(base, "tools", hook)], input=stdin_for(base, event, case),
                           capture_output=True, text=True, timeout=TIMEOUT_S, cwd=base, env=env)
    except subprocess.TimeoutExpired:
        return "죽음", "시간 한도 %d초를 넘음" % TIMEOUT_S
    v = verdict(p.stdout, p.stderr, p.returncode)
    return v, ((p.stdout or "") + (p.stderr or "")).strip().replace("\n", " ")[:120]


def main(argv):
    if argv and argv[0] not in ("--list", "--show"):
        print(__doc__)
        return 2
    if argv and argv[0] == "--list":
        for hook, ev, blk, ok in PAIRS:
            print("%-24s %-10s 걸려야 %s · 안 걸려야 %s" % (hook, ev, "있음" if blk else "없음", "있음" if ok else "없음"))
        return 0
    base = make_copy()
    if not base:
        print("못 잼 — 사본을 못 만들었습니다")
        return 2
    rows, dead, off, half = [], set(), 0, 0
    try:
        for hook, ev, blk, ok in PAIRS:
            if not os.path.exists(os.path.join(base, "tools", hook)):
                rows.append({"hook": hook, "case": "-", "got": "죽음", "want": "-", "note": "파일 없음"})
                dead.add(hook)
                continue
            if blk is None or ok is None:
                half += 1
            for want, case in (("걸림", blk), ("지나감", ok)):
                if case is None:
                    continue
                got, note = run_one(base, hook, ev, case)
                if got == "죽음":
                    dead.add(hook)
                elif got != want:
                    off += 1
                rows.append({"hook": hook, "want": want, "got": got, "note": note})
        got, note = run_one(base, SELF_TEST[0], "Stop", {"text": KO_END}, kill=SELF_TEST[1])
        if got != "죽음":                 # 일부러 죽인 훅을 죽음으로 못 세면 이 도구의 죽음 셈이 고장
            off += 1
        rows.append({"hook": SELF_TEST[0] + "(일부러 죽임)", "want": "죽음", "got": got, "note": note})
    finally:
        shutil.rmtree(base, ignore_errors=True)
    line = "%s 훅 쌍 — 훅 %d 가운데 죽음 %d · 어긋남 %d · 쌍 반쪽 %d" % (time.strftime("%Y-%m-%d %H:%M"), len(PAIRS), len(dead), off, half)
    try:
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump({"line": line, "at": time.strftime("%Y-%m-%d %H:%M"), "hooks": len(PAIRS), "dead": sorted(dead),
                       "off": off, "half": half, "rows": rows}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    print(line)
    if argv and argv[0] == "--show" or dead or off:
        for r in rows:
            if argv and argv[0] == "--show" or r["got"] != r["want"]:
                print("  %-24s 바람 %-3s 얻음 %-3s %s" % (r["hook"], r["want"], r["got"], r.get("note", "")[:80]))
    return 0 if not dead and not off else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
