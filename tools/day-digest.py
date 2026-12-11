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
SECRET_KEYED = re.compile(r"(?i)((?:app[_-]?key|app[_-]?secret|secret|token|password|비밀번호|인증키|앱\s*키|앱키)\s*[:=]\s*)[^\s,·<]{6,}")
SECRET_FORM = re.compile(r"sk-ant-[A-Za-z0-9_\-]+|AKIA[0-9A-Z]{16}|(?i:bearer)\s+[A-Za-z0-9._\-]{10,}|eyJ[A-Za-z0-9._\-]{20,}")
LONG_TOKEN = re.compile(r"\b[A-Za-z0-9_\-]{32,}\b")       # 긴 낱말 — 숫자만 · 16진수만(커밋 해시)이면 안 가림
SKIP_HEADS = ("<local-command", "<command-", "<bash-input>", "<bash-stdout>", "<bash-stderr>", "<system-reminder",
              "[Request interrupted", "/clear", "/compact")              # 사람 말이 아닌 줄 — 명령 · 명령 입출력 · 시스템 글 · 끊김
KINDS = (("[자동 깨우기", "깨우기"), ("Another Claude session sent a message", "세션 메시지"), ("<cross-session-message", "세션 메시지"),
         ("Stop hook feedback", "훅 막음"), ("<task-notification", "작업 알림"), ("<agent-message", "하위 작업자 끝 보고"))
IMAGE_ONLY = re.compile(r"^\s*\[Image[^\]]*\]\s*$")                    # 그림 자리표만 든 글 조각
AGENT_TOOLS = ("Agent", "Task")                  # 하위 작업자를 띄우는 도구 — 그 결과 글이 끝 보고
AGENT_NOTICE = ("Async agent launched", "This agent's report was delivered")   # 띄웠다 · 보고는 메시지로 갔다는 안내 — 끝 보고가 아님
START_NAME = re.compile(r"\[(?:자리|열린 일|기억) · ([^\]\s%]+)\]")   # 시작 훅(SessionStart)이 넣은 자기 이름 줄 — 그 기록 파일이 누구 창인지
HOOK_FILE = re.compile(r"(hook[-_][\w-]+)\.py")
REPEAT_WORDS = ("또 ", "또?", "또.", "몇번", "몇 번", "아직도", "다시 말", "했잖", "말했", "안되잖", "왜 또", "덜 된", "덜된", "이러네")   # 되풀이 지적 후보 낱말 — 판단은 읽는 쪽
HOOK_MANY = 3                                    # 훅 막음이 하루 이보다 많으면 후보(룰북 「아침 되짚기」 2번 「같은 훅 하루 세 번 넘게」)
SPLIT_DIR = "%s.세션별"                           # 세션별로 가른 파일 자리 — <날짜>.세션별/<세션>-<쪽>.md
SPLIT_BYTES = 180000                             # 세션 파일 한 쪽의 바이트 한도 — 읽기 도구 한 번에 드는 크기(작업우선순위 12-11 「한 파일이 읽기 한도 안에」)
PAGE_EDGE = 400                                  # 쪽 머리 줄 · 끝 표시 몫 — 한도 안에 들게 미리 뺌(qa 12-11 덧 — 54~79 바이트 넘음)
BLOCKS_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "hook-blocks.log")   # 답 끝 훅 막음 — 훅 파일 · 세션 번호가 함께 든 기록(tools/hook_retry.py 가 씀)


def window(day):
    """그 날짜 아침 기준 하루 창 — (시작, 끝) 시각."""
    end = datetime.datetime.combine(day, datetime.time(DAY_START_H), KST)
    return end - datetime.timedelta(days=1), end


def kind_of(text, meta=False):
    """사용자 줄의 갈래 — 말씀 · 세션 메시지 · 깨우기 · 훅 막음 · 작업 알림 · 하위 작업자 끝 보고 · None(뺌) · 메타 줄은 알려진 갈래만."""
    t = text.lstrip()
    if t.startswith(SKIP_HEADS) or IMAGE_ONLY.match(t):
        return None
    for head, kind in KINDS:
        if t.startswith(head):
            return kind
    return None if meta else "말씀"


def _long(m):
    w = m.group(0)
    # 16진수 · 숫자만(커밋 해시 · 기록 이름) · 글자나 숫자 한쪽만(주소 낱말) 이면 그대로 — 글자와 숫자가 섞인 긴 낱말만 가림
    if re.fullmatch(r"[0-9a-f\-]+", w) or not (re.search(r"[A-Za-z]", w) and re.search(r"[0-9]", w)):
        return w
    return "〔가림〕"


def mask(text):
    """열쇠 · 비밀번호 꼴을 가린 글 — 이름 붙은 값 · 알려진 열쇠 꼴 · 긴 낱말(해시 · 숫자 뺌)."""
    text = SECRET_KEYED.sub(lambda m: m.group(1) + "〔가림〕", text)
    text = SECRET_FORM.sub("〔가림〕", text)
    return LONG_TOKEN.sub(_long, text)


def _when(r, start, end):
    """그 줄의 시각이 창 안이면 (정렬 열쇠, 한국 시각 글) · 아니면 None."""
    try:
        t = datetime.datetime.fromisoformat((r.get("timestamp") or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return (t.isoformat(), t.astimezone(KST).strftime("%m-%d %H:%M")) if start <= t < end else None


def _block_text(body):
    if isinstance(body, list):
        return " ".join(x.get("text", "") for x in body if isinstance(x, dict))
    return str(body or "")


def _user_rows(r, tools):
    """사용자 줄에서 뽑을 것 — (갈래, 글) 목록 · 압축 요약 · 도구 출력은 뺌(도구 전 훅 막음 · 하위 작업자 끝 보고만 넣음)."""
    if r.get("isCompactSummary"):
        return []
    content, meta = (r.get("message") or {}).get("content"), bool(r.get("isMeta"))
    if isinstance(content, str):
        k = kind_of(content, meta)
        return [(k, content)] if k else []
    rows = []
    for b in content or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "tool_result":
            body = _block_text(b.get("content"))
            if body.startswith("PreToolUse:") and "hook error" in body[:60]:      # 막음을 먼저 — 하위 작업자 띄우기를 막은 글도 여기로
                rows.append(("훅 막음(도구 전)", body))
            elif tools.get(b.get("tool_use_id")) in AGENT_TOOLS and not body.lstrip().startswith(AGENT_NOTICE):
                rows.append(("하위 작업자 끝 보고", body))
        elif b.get("type") == "text" and b.get("text", "").strip():
            k = kind_of(b["text"], meta)
            if k:
                rows.append((k, b["text"]))
    return rows


def _attach_rows(r):
    """덧붙은 줄 — 대기열로 들어온 말 · 메시지(queued_command) · 막는 훅 글(hook_blocking_error)."""
    a = r.get("attachment") or {}
    if a.get("type") == "queued_command":
        text = a.get("prompt") if isinstance(a.get("prompt"), str) else _block_text(a.get("prompt"))
        k = kind_of(text or "")
        return [(k, text)] if k else []
    if a.get("type") == "hook_blocking_error" and a.get("hookName") != "Stop":   # Stop 막음은 「Stop hook feedback」 줄로 이미 셈
        e = a.get("blockingError")
        e = e.get("blockingError") if isinstance(e, dict) else e
        return [("훅 막음(%s)" % (a.get("hookName") or "?"), str(e or ""))]
    return []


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


LEDGER_ROW = re.compile(r"^\s*(\d{1,2}:\d{2})\s+(?:넘김\([^)]*\)\s+)?(말씀|답) (\d+) ([^:]+):\s*(.*)$")


def ledger_rows(day):
    """하루 창에 걸친 말씀 장부 두 장(전날 · 그날)의 줄 — [(장부 날짜, 번호, 시각, 창, 갈래, 글, 짝 글)] · 보드를 못 읽으면 None.
    짝 셈은 카드 도구(tools/board-card.py 의 ledger_lines · is_ledger) 한 곳을 부른다."""
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("board_card_dd", os.path.join(os.path.dirname(os.path.abspath(__file__)), "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        doc, _ = bc.read()
        ts = bc.tasks(doc)
    except Exception:          # 보드를 못 읽음 — 후보 표에 「장부 못 읽음」 으로 내고 뽑기는 이어 감
        return None
    want = {(day - datetime.timedelta(days=1)).isoformat(), day.isoformat()}
    out = []
    for t in ts:
        if not bc.is_ledger(t) or t["text"][-10:] not in want:
            continue
        _, pairs = bc.ledger_lines(t.get("memo"))
        for l in (t.get("memo") or "").split("\n"):
            m = LEDGER_ROW.match(l)
            if m:
                n = int(m.group(3))
                out.append((t["text"][-10:], n, m.group(1), m.group(4).strip(), m.group(2), m.group(5), " / ".join(pairs.get(n, []))))
    return out


NEAR_MIN = 3                                     # 말씀과 장부 줄 시각이 이 분 안이면 같은 말씀으로 봄 — 「응」 같은 짧은 답이 다른 때 줄에 붙지 않게


def _near(hm, b):
    """기록 시각(「MM-DD HH:MM」)과 장부 줄(날짜 · 시각)이 같은 날 NEAR_MIN 분 안인가."""
    if hm[:5] != b[0][5:]:
        return False
    h1, m1 = map(int, hm[6:].split(":"))
    h2, m2 = map(int, b[2].split(":"))
    return abs((h1 * 60 + m1) - (h2 * 60 + m2)) <= NEAR_MIN


def _flat(s):
    return re.sub(r"\s+", "", s or "")[:24]


def candidates(out, day, start, sids):
    """맨 위 후보 표 줄 — 말씀 표(장부 번호 · 짝) · 훅 막음 창별 갈래별 · 되풀이 지적 낱말 · 판단은 읽는 쪽(룰북 「아침 되짚기」 2번)."""
    book = ledger_rows(day)
    lines = ["## 후보 표 — 도구가 센 것(판단은 작업우선순위)", ""]
    said = sorted(((r[0], r[2], name, r[4]) for name, rows in out.items() for r in rows if r[3] == "말씀"), key=lambda x: x[0])
    lines += ["### 말씀 표 — %d 줄" % len(said), ""]
    if book is None:
        lines += ["- 장부 못 읽음 — 장부 번호 · 짝 칸은 비움(「없음」 이 아님)", ""]
    lines += ["| 번호 | 시각 | 창 | 장부 번호 | 장부 짝 |", "|---|---|---|---|---|"]
    used, no_pair, no_book, before = set(), 0, 0, 0
    first = {}
    for b in book or []:
        first[b[0][5:]] = min(first.get(b[0][5:], "99:99"), b[2].zfill(5))
    for i, (_, hm, name, text) in enumerate(said, 1):
        hit = None
        for b in book or []:
            key = (b[0], b[1])
            if key in used:
                continue
            if b[3] == name and _flat(b[5])[:16] and _flat(text).startswith(_flat(b[5])[:16]) and _near(hm, b):
                hit = b
                used.add(key)
                break
        if book is None:
            ln, pr = "못 읽음", "못 읽음"
        elif hit is None and hm[6:] < first.get(hm[:5], "99:99") and hm[:5] in first or hit is None and hm[:5] not in first:
            ln, pr = "장부 생기기 전", "—"
            before += 1
        elif hit is None:
            ln, pr = "장부에 없음", "—"
            no_book += 1
        else:
            ln = "%s %s %d" % (hit[0][5:], hit[4], hit[1])
            pr = hit[6] or ("답(짝 안 물음)" if hit[4] == "답" else "없음")
            no_pair += pr == "없음"
        lines.append("| %d | %s | %s | %s | %s |" % (i, hm, name, ln, pr.replace("|", "/")[:80]))
    lines += ["", "- 장부 짝 없음 %s · 장부에 없음 %s · 장부 생기기 전 %s" % ((no_pair, no_book, before) if book is not None else ("못 셈",) * 3), ""]
    hooks = {}
    for name, rows in out.items():
        for r in rows:
            if r[3].startswith("훅 막음") and r[3] != "훅 막음":       # 답 끝 막음(「훅 막음」)은 아래 기록 파일이 훅 이름째 셈
                key = (name, hook_label(r[4]))
                hooks[key] = hooks.get(key, 0) + 1
    logged = stop_blocks(start, sids)
    if logged is None:
        lines += ["- 답 끝 훅 막음 기록(%s) 못 읽음 — 답 끝 막음은 안 셈" % BLOCKS_LOG]
    for key, n in (logged or {}).items():
        hooks[key] = hooks.get(key, 0) + n
    many = sorted(((n, k) for k, n in hooks.items() if n > HOOK_MANY), reverse=True)
    lines += ["### 훅 막음 — 창 · 훅마다 하루 %d 번 넘는 것 %d 줄(막음 전체 %d)" % (HOOK_MANY, len(many), sum(hooks.values())), ""]
    lines += ["- %s · %s — %d 번" % (k[0], k[1], n) for n, k in many] or ["- 없음"]
    rep = [(hm, name, text) for _, hm, name, text in said if any(w in text for w in REPEAT_WORDS)]
    lines += ["", "### 되풀이 지적 낱말이 든 말씀 — %d 줄(낱말 목록은 도구 상수 REPEAT_WORDS)" % len(rep), ""]
    lines += ["- %s %s — %s" % (hm, name, re.sub(r"\s+", " ", mask(text))[:120]) for hm, name, text in rep] or ["- 없음"]
    return lines + [""]


def hook_label(text):
    """도구 전 훅 막음 글의 훅 — 파일 이름 · 머리 [표] · 앞 글자."""
    m = HOOK_FILE.search(text)
    if m:
        return m.group(1)
    body = re.sub(r"^[^\n]*?hook error:\s*", "", text.strip())
    m = re.match(r"\[([^\]]{1,30})\]", body)
    return "도구 전 「%s」" % (m.group(1) if m else body[:20])


def stop_blocks(start, sids):
    """답 끝 훅 막음 기록 — {(세션, 훅 파일): 수} · 기록 파일을 못 읽으면 None · 세션 번호를 모르면 「번호 <앞 여덟 자>」."""
    try:
        f = open(BLOCKS_LOG, encoding="utf-8", errors="ignore")
    except OSError:
        return None
    lo = start.astimezone(KST).strftime("%Y-%m-%d %H:%M")
    hi = (start + datetime.timedelta(days=1)).astimezone(KST).strftime("%Y-%m-%d %H:%M")
    out = {}
    with f:
        for l in f:
            p = l.split("\t")
            if len(p) < 3 or not (lo <= p[0] < hi):
                continue
            who = sids.get(p[2][:8]) or ("번호 %s" % p[2][:8] if p[2].strip("- ") else "번호 모름")
            key = (who, p[1].replace(".py", ""))
            out[key] = out.get(key, 0) + 1
    return out


def _safe(name):
    return re.sub(r"[/\\:\s]+", "_", name).strip("_") or "이름없음"


def read_file(path, start, end, out, cnt, names=None):
    """기록 한 파일에서 창 안의 줄을 out[세션 이름] 에 더한다 · 이름은 창 이름 칸 → 세션 주소 표 → 「<폴더> <파일 앞 여덟 자>」."""
    sid = os.path.basename(path)[:8]
    titled, started = "", ""
    tools, rows = {}, []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for no, line in enumerate(f, 1):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            titled = r.get("customTitle") or r.get("agentName") or titled
            a = r.get("attachment") if r.get("type") == "attachment" else None
            if isinstance(a, dict) and str(a.get("hookName") or "").startswith("SessionStart"):
                m = START_NAME.search(str(a.get("content") or "") + str(a.get("stdout") or ""))
                started = m.group(1) if m else started
            content = (r.get("message") or {}).get("content")
            if r.get("type") == "assistant":
                for b in content or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        tools[b.get("id")] = b.get("name")
            w = _when(r, start, end)
            if not w:
                continue
            if r.get("isSidechain"):
                cnt["뺀 하위 작업자 기록"] += 1
                continue
            at = "%s:%d" % (sid, no)
            if r.get("type") == "user":
                got = _user_rows(r, tools)
            elif r.get("type") == "attachment":
                got = _attach_rows(r)
            elif r.get("type") == "assistant":
                got = [("답", b["text"]) for b in content or [] if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip()]
            else:
                got = []
            rows += [(w[0], no, w[1], k, t, at) for k, t in got]
    sub = os.path.join(os.path.dirname(path), os.path.basename(path)[:-6], "subagents")
    for f in glob.glob(os.path.join(sub, "*.jsonl")):          # 하위 작업자 기록은 따로 든 파일 — 셈만
        with open(f, encoding="utf-8", errors="ignore") as h:
            for line in h:
                try:
                    if _when(json.loads(line), start, end):
                        cnt["뺀 하위 작업자 기록"] += 1
                except ValueError:
                    continue
    # 이름 차례 — 창 이름 칸 → 시작 훅 이름 줄(지난 기록도 남음) → 지금 세션 주소 표 → 「<폴더> <앞 여덟 자>」
    name = titled or started or (names or {}).get(sid) or "%s %s" % (os.path.basename(os.path.dirname(path))[len(WORK_PREFIX):], sid)
    cnt.setdefault("sids", {})[sid] = name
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
    said = sum(1 for rows in out.values() for r in rows if r[3] == "말씀")
    if not out:
        return None, "창 안 기록 없음 — %s ~ %s" % (start.astimezone(KST).strftime("%m-%d %H:%M"), end.astimezone(KST).strftime("%m-%d %H:%M"))
    last = (end - datetime.timedelta(minutes=1)).astimezone(KST).strftime("%m-%d %H:%M")
    lines = ["# 하루 되짚기 뽑은 판 — %s 아침까지(%s ~ %s)" % (day, start.astimezone(KST).strftime("%m-%d %H:%M"), last), "",
             "뽑은 말씀 %d · 읽은 세션 %d · 못 읽음 %d · 뺀 하위 작업자 기록 %d" % (said, len(out), bad, cnt["뺀 하위 작업자 기록"]),
             "세션별로 가른 파일 — 같은 자리 「%s/」(세션마다 한 장 · 끊어 읽기용)" % (SPLIT_DIR % day), ""]
    lines += candidates(out, day, start, cnt.get("sids", {}))
    parts = {}
    for name in sorted(out):
        rows = sorted(out[name], key=lambda r: (r[0], r[1]))     # 시각 · 기록 줄 차례 — 대화 차례 그대로
        one = ["## %s — 말씀 %d · 답 %d" % (name, sum(1 for r in rows if r[3] == "말씀"), sum(1 for r in rows if r[3] == "답")), ""]
        for _, _, hm, kind, text, at in rows:
            one.append("- %s %s 〔%s〕" % (hm, kind, at))
            one += ["    " + l for l in mask(text).strip().splitlines()]
        one.append("")
        lines += one
        parts[name] = one
    stamp = "끝 — %s" % datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    lines.append(stamp)
    return "\n".join(lines) + "\n", {"said": said, "sessions": len(out), "bad": bad, "parts": parts, "stamp": stamp}


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import load_gate
    if load_gate.heavy_head("하루 되짚기 뽑기"):
        return 2
    argv = sys.argv[1:]
    day = datetime.datetime.now(KST).date()
    known = {"--dry"}
    if "--day" in argv:
        i = argv.index("--day")
        try:
            day = datetime.date.fromisoformat(argv[i + 1])
        except (IndexError, ValueError):
            print("못 셈 — --day 뒤에 날짜(YYYY-MM-DD)를 주십시오")
            return 2
        argv = argv[:i] + argv[i + 2:]
    odd = [a for a in argv if a not in known]
    if odd:
        print(__doc__)
        print("모르는 인자 — %s · 아무것도 쓰지 않았습니다" % " ".join(odd))
        return 2
    text, info = build(day)
    if text is None:
        print("못 셈 — %s" % info)
        return 2
    st, en = window(day)
    print("창 %s ~ %s · 뽑은 말씀 %d · 읽은 세션 %d · 못 읽음 %d" % (st.astimezone(KST).strftime("%m-%d %H:%M"), en.astimezone(KST).strftime("%m-%d %H:%M"), info["said"], info["sessions"], info["bad"]))
    if "--dry" in argv:
        return 0
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "%s.md" % day)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    print("씀 — %s · %d 글자" % (path, len(text)))
    sub = os.path.join(OUT_DIR, SPLIT_DIR % day)
    os.makedirs(sub, exist_ok=True)
    for old in glob.glob(os.path.join(sub, "*.md")):          # 다시 뽑으면 지난 판 세션 파일이 남지 않게
        os.remove(old)
    pages = 0
    for name, one in info["parts"].items():
        chunks, cur, size = [], [], 0
        for l in one:                                           # 줄 사이에서만 끊음 — 한 줄이 한도보다 크면 그 줄만 한 쪽
            n = len(l.encode("utf-8")) + 1
            if cur and size + n > SPLIT_BYTES - PAGE_EDGE:
                chunks.append(cur)
                cur, size = [], 0
            cur.append(l)
            size += n
        chunks.append(cur)
        for i, c in enumerate(chunks, 1):
            p = os.path.join(sub, "%s-%d.md" % (_safe(name), i))
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                f.write("# 하루 되짚기 — %s · %s · %d / %d 쪽\n\n" % (day, name, i, len(chunks)) + "\n".join(c) + "\n" + info["stamp"] + "\n")
            os.replace(p + ".tmp", p)
        pages += len(chunks)
    print("세션별 — %s · 세션 %d · %d 쪽" % (sub, len(info["parts"]), pages))
    return 0


if __name__ == "__main__":
    sys.exit(main())
