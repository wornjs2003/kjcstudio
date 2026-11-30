#!/usr/bin/env python3
"""서버 바뀜 날마다 세기 — 그날 누가 · 언제 개발 서버(8765) · 메인(8764)을 다시 띄우고, 서버 코드 · 룰 탭 · 지난 기록을 바꿨나.

재권님 「매일 서버 누가 바꾸는지 확인할수 있도록 루프로 돌아갈거 하나 만들어」 → 「나」(2026-11-30 16:1x · qa 창) → 안에 「만들어」(16:2x · 개념정의 창).
CLAUDE.md 「서버는 받은 정보를 더하기만 한다」 를 지키는지 보는 자리이기도 하다(넷째 칸).

    python3 tools/server-watch.py              오늘
    python3 tools/server-watch.py 20261130     그날
    python3 tools/server-watch.py --no-card    보드 카드에 안 적음(시험)

세는 것 넷 — 모두 읽기만 한다(개발 DB 는 mode=ro · 서버 기록 · git 기록).
  ① 다시 띄움 · 옮김   logs/main-ok.log(KJC_MAIN_OK 를 붙인 재시작 · 옮기기 명령 — 시각 · 세션) + 지금 떠 있는 8765 · 8764 프로세스가 뜬 시각
                        재권님이 손으로 하신 재시작은 main-ok.log 에 없다 — 프로세스 뜬 시각으로 마지막 하나만 보인다
  ② 서버 코드          개발 서버 5분 기록(dt30_snap)의 코드 표시(dt30.py@<고친 시각>)가 바뀐 때 = 새 코드가 올라간 때 ·
                        그날 main(개발 서버) · service(메인) 가지에 든 holdings/server 커밋(시각 · 해시 · 제목 · 카드)
  ③ 룰 탭 저장         보드 문서 git 기록(holdings/data/docs)의 strategy-rules.json 저장 시각
  ④ 지난 기록          표마다 날짜별 줄 수를 남겨 두고(logs/server-watch/counts-<날>.json) 앞 셈과 견줘 지난 날 줄이 줄었거나 없어진 표 ·
                        지난 판(dt30)이 그날 다시 저장된 날(saved_at)
                        첫 셈 날은 견줄 앞 셈이 없어 「첫 셈 — 견줄 것 없음」 으로 낸다(0 으로 내지 않는다)

남기는 곳   logs/server-watch/<날>.json(보고) · counts-<날>.json(다음 날 견줄 줄 수) · 보드 카드 한 줄(「서버 바뀜 날마다 세기」)
종료        0 걸린 것 없음 · 1 지난 기록이 줄거나 다시 저장됨 · 2 못 잼(DB · 기록을 못 읽음)
알림은 보내지 않는다.
"""

import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DB = os.path.join(ROOT, "holdings", "market.db")                 # 개발 서버(8765) DB — 5분 기록은 이 서버만 쓴다
DOCS = os.path.join(ROOT, "holdings", "data", "docs")             # 보드 문서 git
MAIN_OK = os.path.join(ROOT, "logs", "main-ok.log")
OUT = os.path.join(ROOT, "logs", "server-watch")
CARD = "서버 바뀜 날마다 세기"
PORTS = (8765, 8764)                                              # 묻고 재시작하는 둘 — 「재시작은 둘만 묻는다」
RESTART = re.compile(r"kickstart|install\.command|service-deploy|launchctl|\bkill\b|pkill|killall|다시 띄")
SKIP_TABLES = {"sqlite_sequence"}
SAVED = "dt30:saved_at"                                           # counts 안 지난 판 저장 시각 칸(줄 수가 아님)


def sh(args, cwd=ROOT):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return None


def sessions():
    """세션 기록 id 앞 8자리 → 세션 이름 (tools/session-addr.py 표 · 못 읽으면 빈 사전)."""
    out, names = sh([sys.executable, os.path.join(ROOT, "tools", "session-addr.py")]) or "", {}
    for line in out.splitlines():
        p = line.split()
        if len(p) >= 4 and p[1].startswith("uds:"):
            names[p[-1][:8]] = p[0]
    return names


def restarts(day):
    """① main-ok.log 의 그날 재시작 · 옮기기 명령 + 지금 떠 있는 두 서버가 뜬 시각."""
    names, rows = sessions(), []
    d = "%s-%s-%s" % (day[:4], day[4:6], day[6:])
    try:
        for line in open(MAIN_OK, encoding="utf-8", errors="replace"):
            p = line.rstrip("\n").split("\t")
            why = p[4] if len(p) > 4 else ""                       # 훅이 붙인 「무엇을 했나」 — 명령 칸은 앞부분만 남아 이쪽이 갈린다
            if len(p) >= 4 and p[0].startswith(d) and (RESTART.search(p[3]) or RESTART.search(why)) and not p[3].lstrip().startswith("until "):
                rows.append({"at": p[0][11:19], "who": names.get(p[2][:8], "모름(" + p[2][:8] + ")"), "folder": os.path.basename(p[1]),
                             "what": why.split("—")[0].strip()[:60] or p[3][:60], "cmd": p[3][:120]})   # until … = 끝나기를 기다리기만 한 줄
    except OSError:
        rows = None
    live = {}
    for port in PORTS:
        pid = (sh(["lsof", "-t", "-nP", "-iTCP:%d" % port, "-sTCP:LISTEN"]) or "").split()
        st = (sh(["ps", "-o", "lstart=", "-p", pid[0]]) or "").strip() if pid else ""
        live[str(port)] = st or None                                   # None = 못 잼(떠 있지 않거나 못 읽음)
    return {"byLog": rows, "liveSince": live,
            "note": "재권님 손 재시작 · 저절로 다시 뜸은 main-ok.log 에 없음 — liveSince 가 그날 마지막 하나만 보임"}


def code(day, conn):
    """② 5분 기록의 코드 표시가 바뀐 때 + 그날 main · service 의 holdings/server 커밋."""
    loads = None
    if conn is not None:
        try:
            loads, last = [], None
            for at, key in conn.execute("SELECT at, key FROM dt30_snap WHERE day = ? ORDER BY at", (day,)):
                m = re.search(r"dt30\.py@\d+", key or "")
                tag = m.group(0) if m else None
                if tag != last:
                    loads.append({"at": at, "code": tag})
                    last = tag
        except sqlite3.Error:
            loads = None
    since, until = "%s-%s-%s 00:00" % (day[:4], day[4:6], day[6:]), "%s-%s-%s 23:59:59" % (day[:4], day[4:6], day[6:])
    commits = {}
    for br in ("main", "service"):
        out = sh(["git", "log", br, "--since", since, "--until", until, "--format=%h%x09%ad%x09%s%x09%b%x1e", "--date=format:%H:%M",
                  "--", "holdings/server/"])
        if out is None:
            commits[br] = None
            continue
        rows = []
        for rec in out.split("\x1e"):
            p = rec.strip().split("\t", 3)
            if len(p) >= 3:
                card = re.search(r"^카드:\s*(.+)$", p[3] if len(p) > 3 else "", re.M)
                rows.append({"hash": p[0], "at": p[1], "title": p[2][:80], "card": card.group(1).strip()[:60] if card else None})
        commits[br] = rows
    return {"loads": loads, "commits": commits,
            "note": "loads = 개발 서버 5분 기록이 그 코드로 처음 적힌 때(새 코드가 올라간 때 · 개발 서버만) · commits = 그날 그 가지에 커밋된 서버 코드"}


def rules(day):
    """③ 룰 탭(strategy-rules) 저장 시각 — 보드 문서 git."""
    since, until = "%s-%s-%s 00:00" % (day[:4], day[4:6], day[6:]), "%s-%s-%s 23:59:59" % (day[:4], day[4:6], day[6:])
    out = sh(["git", "log", "--since", since, "--until", until, "--format=%ad", "--date=format:%H:%M:%S", "--", "strategy-rules.json"], cwd=DOCS)
    return None if out is None else sorted(out.split())


def counts(conn):
    """표마다 {날: 줄 수} — 날 칸(day)이 있는 표 · 봉(candles)은 주기 · 날로 · 그 밖 표는 전체 줄 수."""
    out = {}
    for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'"):
        if t in SKIP_TABLES:
            continue
        cols = [r[1] for r in conn.execute('PRAGMA table_info("%s")' % t)]
        try:
            if t == "candles":
                for p, d, n in conn.execute("SELECT period, substr(ts, 1, 8), COUNT(*) FROM candles GROUP BY period, substr(ts, 1, 8)"):
                    out.setdefault("candles:" + str(p), {})[d] = n
            elif "day" in cols:
                out[t] = {str(d): n for d, n in conn.execute('SELECT day, COUNT(*) FROM "%s" GROUP BY day' % t)}
            else:
                out[t] = {"*": conn.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]}
        except sqlite3.Error:
            out[t] = None                                             # 못 셈
    try:                                                              # 지난 판 저장 시각 — saved_at 은 날짜 없이 「HH:MM:SS」 라 그 값만으로 날을 못 가른다(qa 11-30)
        out[SAVED] = {str(d): str(a) for d, a in conn.execute("SELECT day, saved_at FROM dt30")}   # → 앞 셈과 견줘 바뀐 날 = 다시 저장된 날
    except sqlite3.Error:
        out[SAVED] = None
    return out


def past(day, conn, now_counts):
    """④ 앞 셈과 견줘 지난 날 줄이 줄었거나 없어진 표 · 그날 다시 저장된 지난 판."""
    prev_path, prev = None, None
    if os.path.isdir(OUT):
        olds = sorted(f for f in os.listdir(OUT) if f.startswith("counts-") and f < "counts-%s.json" % day)
        if olds:
            prev_path = olds[-1]
            try:
                prev = json.load(open(os.path.join(OUT, prev_path), encoding="utf-8"))
            except (OSError, ValueError):
                prev = None
    shrunk = []
    if prev is not None:
        for t, days in prev.items():
            cur = now_counts.get(t)
            if days is None or t == SAVED:
                continue
            if cur is None:
                shrunk.append({"table": t, "day": "*", "before": sum(days.values()), "now": "표가 없거나 못 셈"})
                continue
            for d, n in days.items():
                if d != "*" and d >= day:
                    continue                                          # 그날 · 뒤 날은 늘어나는 중이라 안 견줌
                m = cur.get(d, 0)
                if m < n:
                    shrunk.append({"table": t, "day": d, "before": n, "now": m})
    resaved = None                                                    # None = 못 잼 · 첫 셈
    if prev is not None and prev.get(SAVED) is not None and now_counts.get(SAVED) is not None:
        resaved = sorted(d for d, a in prev[SAVED].items() if d < day and now_counts[SAVED].get(d, a) != a)
    return {"against": prev_path, "first": prev is None, "shrunk": shrunk, "resavedBoards": resaved}


def main(argv):
    day = next((a for a in argv if re.fullmatch(r"\d{8}", a)), datetime.now().strftime("%Y%m%d"))
    os.makedirs(OUT, exist_ok=True)
    conn, err = None, None
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
    except sqlite3.Error as e:
        err = "개발 DB 못 엶 — %s" % type(e).__name__
    rep = {"day": day, "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "restarts": restarts(day), "code": code(day, conn), "rules": rules(day)}
    now_counts = None
    if conn is not None:
        try:
            now_counts = counts(conn)
        except sqlite3.Error as e:
            err = "줄 수 못 셈 — %s" % type(e).__name__
    rep["past"] = past(day, conn, now_counts) if now_counts is not None else None
    rep["error"] = err
    if now_counts is not None and day == datetime.now().strftime("%Y%m%d"):
        with open(os.path.join(OUT, "counts-%s.json" % day), "w", encoding="utf-8") as f:   # 도구 기록(받은 정보 아님) — 다음 날 견줄 값
            json.dump(now_counts, f, ensure_ascii=False)
    with open(os.path.join(OUT, "%s.json" % day), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)

    r, c, p = rep["restarts"], rep["code"], rep["past"]
    n_re = "못 잼" if r["byLog"] is None else "%d번" % len(r["byLog"])
    n_ld = "못 잼" if c["loads"] is None else "%d번" % max(0, len(c["loads"]) - 1)
    n_cm = " · ".join("%s %s" % ({"main": "개발 서버", "service": "메인"}[b], "못 잼" if v is None else "%d건" % len(v)) for b, v in c["commits"].items())
    n_ru = "못 잼" if rep["rules"] is None else "%d번" % len(rep["rules"])
    if p is None:
        n_pa = "못 잼"
    elif p["first"]:
        n_pa = "첫 셈 — 견줄 것 없음"
    else:
        n_pa = "줄어든 날 %d곳" % len(p["shrunk"])
    rs = "첫 셈 — 견줄 것 없음" if p is not None and p["first"] else "못 잼" if p is None or p["resavedBoards"] is None else ("%d날" % len(p["resavedBoards"]) + (("(" + " · ".join(p["resavedBoards"][:6]) + ")") if p["resavedBoards"] else ""))
    line = ("%s 서버 바뀜 — 재시작 · 옮김(허락 표시) %s · 개발 서버 새 코드 올라감 %s · 서버 코드 커밋 %s · 룰 탭 저장 %s · 지난 기록 %s · 지난 판 다시 저장 %s · 보고 logs/server-watch/%s.json%s"
            % (day, n_re, n_ld, n_cm, n_ru, n_pa, rs, day, (" · " + err) if err else ""))
    print(line)
    for x in (r["byLog"] or []):
        print("  재시작 · 옮김 %s %s(%s) %s" % (x["at"], x["who"], x["folder"], x["what"]))
    print("  지금 뜬 때 — " + " · ".join("%s %s" % (k, v or "못 잼") for k, v in r["liveSince"].items()))
    for i, x in enumerate(c["loads"] or []):
        print("  %s %s %s" % ("그날 처음 코드" if not i else "새 코드", x["at"], x["code"]))
    for b, v in c["commits"].items():
        for x in (v or []):
            print("  커밋(%s) %s %s %s%s" % (b, x["at"], x["hash"], x["title"][:50], (" · 카드: " + x["card"]) if x["card"] else ""))
    if rep["rules"]:
        print("  룰 탭 저장 " + " · ".join(rep["rules"]))
    for x in ((p or {}).get("shrunk") or [])[:30]:
        print("  ⚠ 줄어듦 %s %s %s → %s" % (x["table"], x["day"], x["before"], x["now"]))
    if "--no-card" not in argv:
        sh([sys.executable, os.path.join(ROOT, "tools", "board-card.py"), CARD, line])
    if err or p is None:
        return 2
    return 1 if (p["shrunk"] or p["resavedBoards"]) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
