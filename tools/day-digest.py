#!/usr/bin/env python3
# 우리말 이름: 하루 되짚기 뽑기 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""모든 세션의 하루치(전날 07:00 ~ 그날 06:59 · 한국 시각) 말씀 · 세션 메시지 · 답 글 · 훅 막음을 한 장으로 뽑는다.
룰북 일하는 방식 「아침 되짚기 — 하루 말씀과 답 글을 빠짐없이 읽고 셋을 검수해 07:30 에 드린다」 1번(모으기)의 도구 몫.

    python3 tools/day-digest.py                   오늘 아침 날짜로 뽑아 /Users/kjc/data/하루되짚기/<날짜>.md 에 씀
    python3 tools/day-digest.py --day 2026-12-10  그 날짜 아침까지의 하루치
    python3 tools/day-digest.py --dry             쓰지 않고 맨 위 셈만 찍음

- 뽑는 것 — 재권님 말씀 · 세션 메시지 · 세션 답 글(본문) · 훅 막음 글 · 하위 작업자 끝 보고 글(그 도구 결과)
- 빼는 것 — 도구 출력 · 그림 · 하위 작업자 기록(뺀 수는 맨 위에) · 명령 줄(/clear 같은)
- 줄마다 세션 이름 · 시각 · 원문 자리(기록 파일 이름 앞 여덟 자:줄)
- 열쇠 · 비밀번호 꼴은 가린다 · 끝에 「끝 — <시각>」 한 줄(매일 점검이 셈)
- 종료 0 씀 · 2 못 셈(기록 자리를 못 읽음)
"""
import datetime
import glob
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECTS = os.path.expanduser("~/.claude/projects")
WORK_PREFIX = "-Users-kjc-work-"                 # 세션 작업 폴더 기록만 — 연습 · 임시 폴더는 뺌
SKIP_DIRS = ("replay", "temp-qa")                # 재생 · 시뮬 폴더
OUT_DIR = os.environ.get("KJC_DIGEST_DIR") or "/Users/kjc/data/하루되짚기"
KST = datetime.timezone(datetime.timedelta(hours=9))
DAY_START_H = 7                                  # 하루 창 시작 시 — 아침 7시부터 다음날 6시59분까지
SECRET = re.compile(r"(?i)((?:app[_-]?key|app[_-]?secret|secret|token|password|비밀번호|인증키)\s*[:=]\s*)\S+|\b[A-Za-z0-9_\-]{40,}\b")
KINDS = (("<local-command", None), ("<command-", None), ("[자동 깨우기", "깨우기"),
         ("Another Claude session sent a message", "세션 메시지"), ("Stop hook feedback", "훅 막음"))
AGENT_TOOLS = ("Agent", "Task")                  # 하위 작업자를 띄우는 도구 — 그 결과 글이 끝 보고


def window(day):
    """그 날짜 아침 기준 하루 창 — (시작, 끝) 시각."""
    end = datetime.datetime.combine(day, datetime.time(DAY_START_H), KST)
    return end - datetime.timedelta(days=1), end


def kind_of(text):
    """사용자 줄의 갈래 — 말씀 · 세션 메시지 · 깨우기 · 훅 막음 · None(뺌)."""
    for head, kind in KINDS:
        if text.startswith(head):
            return kind
    return "말씀"


def mask(text):
    """열쇠 · 비밀번호 꼴을 가린 글."""
    return SECRET.sub(lambda m: (m.group(1) or "") + "〔가림〕", text)


def _when(r, start, end):
    """그 줄의 시각이 창 안이면 한국 시각 글 · 아니면 None."""
    try:
        t = datetime.datetime.fromisoformat((r.get("timestamp") or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(KST).strftime("%m-%d %H:%M") if start <= t < end else None


def _user_rows(content, tools, hm, at):
    """사용자 줄에서 뽑을 것 — (시각, 갈래, 글, 자리) 목록."""
    if isinstance(content, str):
        k = kind_of(content)
        return [(hm, k, content, at)] if k else []
    rows = []
    for b in content or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "tool_result" and tools.get(b.get("tool_use_id")) in AGENT_TOOLS:
            body = b.get("content")
            if isinstance(body, list):
                body = " ".join(x.get("text", "") for x in body if isinstance(x, dict))
            rows.append((hm, "하위 작업자 끝 보고", str(body or ""), at))
        elif b.get("type") == "text" and b.get("text", "").strip():
            k = kind_of(b["text"])
            if k:
                rows.append((hm, k, b["text"], at))
    return rows


def live_names():
    """기록 파일 이름 앞 여덟 자 → 세션 이름 — 세션 주소 도구(tools/session-addr.py)의 표에서 · 못 읽으면 빈 표."""
    import subprocess
    try:
        out = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-addr.py")],
                             capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    names = {}
    for l in out.splitlines():
        parts = l.split()
        if len(parts) >= 4 and re.fullmatch(r"[0-9a-f]{8}", parts[-1]) and not parts[0].startswith("?"):
            names[parts[-1]] = parts[0]
    return names


def read_file(path, start, end, out, cnt, names=None):
    """기록 한 파일에서 창 안의 줄을 out[세션 이름] 에 더한다 · 이름은 창 이름 칸 → 세션 주소 표 → 「<폴더> <파일 앞 여덟 자>」."""
    sid = os.path.basename(path)[:8]
    name = (names or {}).get(sid) or "%s %s" % (os.path.basename(os.path.dirname(path))[len(WORK_PREFIX):], sid)
    tools, rows = {}, []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for no, line in enumerate(f, 1):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            name = r.get("customTitle") or r.get("agentName") or name
            content = (r.get("message") or {}).get("content")
            if r.get("type") == "assistant":
                for b in content or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        tools[b.get("id")] = b.get("name")
            hm = _when(r, start, end)
            if not hm:
                continue
            if r.get("isSidechain"):
                cnt["뺀 하위 작업자 기록"] += 1
                continue
            at = "%s:%d" % (os.path.basename(path)[:8], no)
            if r.get("type") == "user":
                rows += _user_rows(content, tools, hm, at)
            elif r.get("type") == "assistant":
                rows += [(hm, "답", b["text"], at) for b in content or []
                         if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip()]
    if rows:
        out.setdefault(name, []).extend(rows)


def build(day):
    """그 날짜의 뽑은 판 글과 셈 — 기록 자리를 못 읽으면 (None, 까닭)."""
    start, end = window(day)
    if not os.path.isdir(PROJECTS):
        return None, "기록 자리 없음 — %s" % PROJECTS
    dirs = [d for d in glob.glob(os.path.join(PROJECTS, WORK_PREFIX + "*")) if not any(x in d for x in SKIP_DIRS)]
    out, cnt, bad, names = {}, {"뺀 하위 작업자 기록": 0}, 0, live_names()
    for d in dirs:
        for f in glob.glob(os.path.join(d, "*.jsonl")):
            try:
                if os.path.getmtime(f) >= start.timestamp():
                    read_file(f, start, end, out, cnt, names)
            except OSError:
                bad += 1
    said = sum(1 for rows in out.values() for r in rows if r[1] == "말씀")
    last = (end - datetime.timedelta(minutes=1)).astimezone(KST).strftime("%m-%d %H:%M")
    lines = ["# 하루 되짚기 뽑은 판 — %s 아침까지(%s ~ %s)" % (day, start.astimezone(KST).strftime("%m-%d %H:%M"), last), "",
             "뽑은 말씀 %d · 읽은 세션 %d · 못 읽음 %d · 뺀 하위 작업자 기록 %d" % (said, len(out), bad, cnt["뺀 하위 작업자 기록"]), ""]
    for name in sorted(out):
        rows = sorted(out[name])
        lines += ["## %s — 말씀 %d · 답 %d" % (name, sum(1 for r in rows if r[1] == "말씀"), sum(1 for r in rows if r[1] == "답")), ""]
        for hm, kind, text, at in rows:
            lines.append("- %s %s 〔%s〕" % (hm, kind, at))
            lines += ["    " + l for l in mask(text).strip().splitlines()]
        lines.append("")
    lines.append("끝 — %s" % datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M"))
    return "\n".join(lines) + "\n", {"said": said, "sessions": len(out), "bad": bad}


def main():
    argv = sys.argv[1:]
    day = datetime.datetime.now(KST).date()
    if "--day" in argv:
        day = datetime.date.fromisoformat(argv[argv.index("--day") + 1])
    text, info = build(day)
    if text is None:
        print("못 셈 — %s" % info)
        return 2
    print("뽑은 말씀 %(said)d · 읽은 세션 %(sessions)d · 못 읽음 %(bad)d" % info)
    if "--dry" in argv:
        return 0
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "%s.md" % day)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    print("씀 — %s · %d 글자" % (path, len(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
