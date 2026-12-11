# -*- coding: utf-8 -*-
# 어디서: 개발 폴더 판 — 세션이 tools/ 로 불러도 도구 전 훅이 개발 폴더 판으로 부름(tools/tool_main.py)
"""세션 이름 ↔ 지금 보낼 주소 — 재부팅 · 재시작 뒤 세션끼리 대화가 끊기는 것을 막는다 (2026-10-02 지시).

재권님 말씀 — 「다른 세션에서 여기랑 대화가 안되는 곳이 있는데 … 재부팅이나 재시작시 발생하는데 재발 안하게 룰 만들어줘」.

왜 끊기나 (2026-10-02 실측)
  SendMessage 의 이름(`kjcstudio-b4` 같은 것)은 **세션이 다시 뜰 때마다 바뀐다** — 개념정의가 아침 `kjcstudio-8c`
  에서 재시작 뒤 `kjcstudio-b4` 가 됐다. 그 이름에는 세션 이름(개념정의 · qa …)이 없고, 개발 폴더 창 넷은 겉으로
  가를 수 없다. 옛 이름을 기억해 두고 보내면 **없는 이름**이라 안 가거나, 같은 폴더의 엉뚱한 세션에 간다.

그래서 기억하지 않고 **그 자리에서 센다.**
  세션 이름   herdr 창 이름(label) — 재권님이 붙인 이름. 세션 기록 id(agent_session)로 맞춘다
  보낼 주소   `uds:/tmp/cc-socks/<pid>.sock` — 그 프로세스가 사는 동안 그대로다. pid 는 `--resume <기록 id>` 로 맞춘다
              (SendMessage 의 to 에 이 꼴을 그대로 넣으면 간다 — 2026-10-02 qa 에 보내 확인)
  이름        ListAgents 의 이름 — 참고로만. 재시작하면 바뀐다

    python3 tools/session-addr.py            표 — 세션 이름 · 보낼 주소 · 폴더
    python3 tools/session-addr.py qa         그 세션의 보낼 주소 한 줄 (없으면 종료 1) — 「개발2」 처럼 끝만 써도 된다
    받은 메시지의 from(uds:…sock)이 누구인지도 이 표로 거꾸로 가른다 — from-name 은 폴더 이름이라 못 가른다

종료코드  0 다 맞춤 · 1 찾는 이름 없음 · 2 **못 쟀다**(herdr 를 못 읽음 · 소켓 0개 — 「없다」 가 아니라 「안 봤다」)
"""
import glob
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SOCKS = "/tmp/cc-socks"
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

# **세션 폴더 후보는 여기 한 곳** (2026-12-04) — Claude Code 는 프로세스마다 <설정 폴더>/sessions/<pid>.json 을 적는다.
# 그날 주식 넷 · 시황분석 둘이 새 계정(CLAUDE_CONFIG_DIR=~/.claude-2)으로 떠 그 파일이 ~/.claude-2/sessions 에만 생겼고,
# ~/.claude/sessions 만 보던 이 도구 · 현황판이 기록을 못 찾아 그 창들을 「멈춤」 으로 그렸다. 기록(projects)은 링크로 한 곳이다.
# 현황판(tools/현황판.py)은 아래 session_meta 를 가져다 쓴다 — 경로를 따로 들지 않는다.
def session_dirs():
    out = []
    for d in (os.environ.get("CLAUDE_CONFIG_DIR"), "~/.claude", "~/.claude-2"):
        if d:
            d = os.path.join(os.path.expanduser(d), "sessions")
            if d not in out:
                out.append(d)
    return out


def session_meta(pid):
    """그 프로세스의 sessions/<pid>.json 내용 — 후보 폴더를 차례로 본다. 없으면 {}."""
    for d in session_dirs():
        try:
            with open(os.path.join(d, "%s.json" % pid), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            continue
    return {}


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return ""


def labels():
    """{세션 기록 id: (창 이름, 폴더)} — herdr 를 못 읽으면 None."""
    try:
        panes = json.loads(run(["herdr", "pane", "list"]))["result"]["panes"]
    except Exception:
        return None
    out = {}
    for p in panes:
        sid = (p.get("agent_session") or {}).get("value")
        if sid:
            out[sid] = ((p.get("label") or "").strip() or "?", os.path.basename(p.get("cwd") or ""))
    return out


def sid_of(pid, known=()):
    """(세션 기록 id, 어디서 얻었나) — 후보는 `--resume <id>` 와 그 프로세스가 연 기록 **파일 이름**의 id 들.

    - 경로의 첫 id 를 집으면 안 된다 — 헤드리스 시험 세션은 기록 폴더 이름에 **부모 세션 id** 가 들어 있다(qa 실측).
    - **`--resume` 은 `/clear` 뒤 낡는다** — 프로세스 인자는 처음 그대로인데 세션은 새 기록으로 넘어간다.
      그날 개발1 이 /clear 한 뒤 옛 id 로 읽혀 「개발1」 이 0개가 됐다(2026-10-02 13:0x). 그래서 **herdr 창이 지금 아는 id**
      (known)가 후보에 있으면 그것을 쓴다. 없으면 --resume, 그것도 없으면 연 파일 중 가장 최근 것."""
    cands = []
    # **1순위 — Claude Code 가 프로세스마다 적는 ~/.claude/sessions/<pid>.json 의 sessionId** (2026-10-03).
    # /clear 하면 여기가 새 id 로 바뀐다. --resume 은 처음 그대로라, 개발 폴더처럼 창이 여럿인 곳에서
    # /clear 한 창(개념정의 · 작업우선순위)이 「?(창 이름 없음)」 이 됐다(작업우선순위 09:0x 지적).
    live = (session_meta(pid).get("sessionId") or "").strip()
    if live and live in known:
        return live, "sessions"
    m = re.search(r"--resume\s+(" + UUID.pattern + ")", run(["ps", "-o", "args=", "-p", pid]))
    resume = m.group(1) if m else ""
    files = re.findall(r"(\S*?(" + UUID.pattern + r")\.jsonl)", run(["lsof", "-p", pid]))
    for full, sid in files:
        cands.append(sid)
    if resume:
        cands.append(resume)
    for sid in cands:
        if sid in known:
            return sid, ("resume" if sid == resume else "lsof")
    if resume:
        return resume, "resume"
    if files:
        newest = max(files, key=lambda f: os.path.getmtime(f[0]) if os.path.exists(f[0]) else 0)
        return newest[1], "lsof"
    return "", ""


def cwd_of(pid):
    out = run(["lsof", "-a", "-d", "cwd", "-Fn", "-p", pid])
    for l in out.splitlines():
        if l.startswith("n"):
            return os.path.basename(l[1:])
    return ""


def table():
    lb = labels()
    socks = sorted(glob.glob(os.path.join(SOCKS, "*.sock")))
    if lb is None or not socks:
        return None
    best = {}                                 # 세션 기록 id → (얻은 길, 줄) — 같은 id 가 둘이면 --resume 쪽
    loose = []                                # 창이 아는 id 로 못 맞춘 프로세스 (/clear 뒤 --resume 이 낡은 것)
    # **뒤로 옮긴 세션(parked)** (2026-10-13) — 창의 세션을 백그라운드로 옮기면 옛 프로세스가 parkedJobId 를 들고 남고
    # 일은 jobId 가 같은 kind bg 프로세스가 이어 한다. 창(herdr)은 옛 기록 id 를 그대로 알아, 이름이 옛 프로세스로
    # 풀려 메시지가 아무도 안 읽는 큐에 쌓였다(시황분석1 · 70028 → 44276 · 작업우선순위 실측).
    # 그래서 parked 프로세스는 주소로 내지 않고, 그 창 id 를 이어 받은 bg 프로세스에 넘긴다.
    meta = {}
    for s in socks:
        pid = os.path.basename(s)[:-5]
        meta[pid] = session_meta(pid)
    heir = {}                                 # bg 프로세스 pid → 옛 창이 아는 기록 id
    for pid, m in meta.items():
        job = m.get("parkedJobId")
        if job:
            for p2, m2 in meta.items():
                if m2.get("kind") == "bg" and m2.get("jobId") == job and m.get("sessionId") in lb:
                    heir[p2] = m["sessionId"]
    for s in socks:
        pid = os.path.basename(s)[:-5]
        st = run(["ps", "-o", "stat=", "-p", pid]).strip()
        if not st:
            continue                          # 죽은 프로세스가 남긴 소켓
        if st.startswith("T"):
            continue                          # 멈춘(T) 옛 프로세스 — 메시지를 못 읽어 보내면 시간 초과다. 창을 다시 띄우면 옛 것이
                                              # 같은 기록 id 를 들고 남아 표가 그쪽을 냈다(2026-10-14 개발1 · 1013 멈춤 ↔ 13637 새 창)
        if meta[pid].get("parkedJobId"):
            continue                          # 세워 둔 옛 프로세스 — 메시지를 안 읽는다
        if pid in heir:
            sid, via = heir[pid], "parked"
        else:
            sid, via = sid_of(pid, lb)
        if sid in lb:
            row = (lb[sid][0], "uds:" + s, lb[sid][1], sid[:8])
            if sid not in best or (via == "resume" and best[sid][0] != "resume"):
                best[sid] = (via, row)
        else:
            loose.append((pid, s, sid))
    # 못 맞춘 프로세스는 **같은 폴더에서 짝 없는 창이 하나뿐일 때만** 그 창으로 맞춘다 — 둘 이상이면 모른다고 둔다
    # (개발 폴더처럼 창이 여럿인 곳은 짐작하지 않는다). 2026-10-02 개발1 /clear 뒤 이 길로 갈렸다
    taken = set(best)
    rest = []
    for pid, s, sid in loose:
        cwd = cwd_of(pid)
        free = [k for k, v in lb.items() if k not in taken and v[1] == cwd and not v[0].startswith("?")]
        if cwd and len(free) == 1:
            taken.add(free[0])
            rest.append((lb[free[0]][0], "uds:" + s, cwd, free[0][:8]))
        else:
            rest.append(("?(창 이름 없음)", "uds:" + s, cwd or "?", sid[:8]))
    return sorted([r for _, r in best.values()] + rest)


def resolve(rows, want):
    """이름 → 그 줄. 완전 일치가 먼저, 없으면 끝 일치(「개발2」 → 주식페이지_개발2) — **하나일 때만.**
    훅(hook-sendmessage-addr.py)도 이 함수를 쓴다 — 맞추는 셈이 두 곳이면 갈린다(작업우선순위 감사)."""
    exact = [r for r in rows if r[0] == want]
    if exact:
        return exact if len(exact) == 1 else exact
    return [r for r in rows if r[0].endswith(want)]


PLACE_HEAD = "### 무엇이 어디에 있나"     # 세션 → 자리 폴더의 원천 표(루트 설명서) — 이 도구는 그 표를 읽기만 한다


def places():
    """{세션 이름: (자리 폴더 경로, 창 폴더 경로)} — 루트 설명서 「무엇이 어디에 있나」 표의 세션 줄에서 · 창 폴더는 폴더 칸의
    「창은 `<폴더>`」(없으면 자리 폴더와 같음) · 못 읽으면 빈 사전. 자리 지킴 훅 · 시작 훅도 이 셈 한 곳을 쓴다."""
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CLAUDE.md"), encoding="utf-8") as f:
            text = f.read()
        part = text[text.index(PLACE_HEAD):]
    except (OSError, ValueError):
        return {}
    out = {}
    for line in part.splitlines()[1:]:
        if line.startswith("#"):
            break
        cells = line.split("|")
        if len(cells) < 4:
            continue
        paths = re.findall(r"`(/[^`]+)`", cells[3])
        win = re.search(r"창은\s*`(/[^`]+)`", cells[3])
        for name in re.findall(r"`([^`/]+)`", cells[2]):
            if paths:
                home = paths[0].rstrip("/")
                out[name] = (home, win.group(1).rstrip("/") if win else home)
    return out


def main():
    rows = table()
    if rows is None:
        print("못 쟀습니다 — herdr 창 목록을 못 읽었거나 소켓이 0개입니다. 「없다」 가 아니라 「안 봤다」 입니다.")
        return 2
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    if want:
        hit = resolve(rows, want)
        if len(hit) != 1:
            print("「%s」 에 맞는 세션이 %d개입니다 — 표를 보십시오: python3 tools/session-addr.py" % (want, len(hit)))
            return 1
        print(hit[0][1])
        return 0
    print("세션 이름 → 보낼 주소 (SendMessage 의 to 에 그대로 · 재시작하면 다시 돌린다)")
    home = places()
    for name, addr, cwd, sid in rows:
        seat, win = (os.path.basename(x) for x in (home.get(name) or ("", "")))
        note = ("  ← 자리 밖 — 자리(%s) · 창(%s) 폴더가 아닌 곳에서 뜸 · 그 창의 git · 훅은 이 폴더 것으로 돈다" % (seat, win)
                if seat and cwd and cwd not in (seat, win) else "")
        print("  %-18s %-30s %-12s %s%s" % (name, addr, cwd, sid, note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
