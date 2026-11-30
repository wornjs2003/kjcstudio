# -*- coding: utf-8 -*-
"""받아 오는 목록을 날짜별로 쌓기만 한다 — 지우지도 덮어쓰지도 않는다 (2026-11-30).

재권님 「서버가 그날그날 내려받는 정보는 어떠한 일이 있어서 수정되면 안된다 … 지우는것도 절대 안된다」 ·
「전부다 날마다 쌓는건데 … 그날그날 데이터만 불러오면되고」 → 안 「응」(11-30 16:38 · 개발1 창) ·
CLAUDE.md 「서버는 받은 정보를 더하기만 한다 — 고쳐 쓰지도 지우지도 않는다 · 셈 결과는 저장하지 않는다」.

    전에     목록(네이버 기간 묶음 · 테마 종목 · 미국 종목 · 지수 구성)을 받을 때마다 표를 통째로 지우고 다시 넣었다
    지금     옛 표 이름 뒤에 _hist 를 붙인 표에 받은 날(day) · 받은 때(at) 칸을 더해 넣기만 한다
             앞 벌과 내용이 같으면 줄은 안 넣고 받은 때만 list_batch 에 한 줄(미국 종목 1만 3천 줄을 날마다 다 쌓지 않게)
             읽는 곳은 <옛 표>_now 보기 — 묶음(part)마다 내용이 있는 가장 최근 벌
    옛 표     더 쓰지도 지우지도 않는다 · 처음 한 번 그 내용을 그때 받은 때(updated_at)로 벌 하나 옮겨 담는다(더하기)
    묶음      한 표를 여러 곳이 따로 받으면(지수 구성 — 코스피200 · 나스닥100 …) part 칸으로 갈라 벌을 따로 센다
"""

import sqlite3
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
UNKNOWN_AT = "0000-00-00T00:00:00"     # 옮겨 담은 옛 표에 받은 때 칸이 없을 때 — 어느 받은 때보다 앞으로 셈된다
LOG = """CREATE TABLE IF NOT EXISTS list_batch (
           name TEXT NOT NULL, part TEXT NOT NULL, at TEXT NOT NULL, day TEXT, rows INTEGER, same_as TEXT, seed INTEGER,
           PRIMARY KEY (name, part, at))"""   # seed 1 = 쌓기 전 옛 표를 옮겨 담은 벌(받은 때는 그 표의 updated_at)


def _cols(conn, table):
    return [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)]


def _has(conn, name, kind="table"):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = ? AND name = ?", (kind, name)).fetchone() is not None


def ensure(conn, table, part_col=None):
    """<table>_hist · <table>_now · 기록 표를 만들고(있으면 그대로) 옛 표 내용을 처음 한 번 벌로 옮겨 담는다.
    옛 표에 칸이 늘면 _hist 에도 그 칸을 더한다(옛 칸은 그대로). 쓰는 서버만 부른다."""
    conn.execute(LOG)
    cols = _cols(conn, table)
    hist = table + "_hist"
    if not _has(conn, hist):
        conn.execute("CREATE TABLE %s (day TEXT NOT NULL, at TEXT NOT NULL, part TEXT NOT NULL, %s)" % (hist, ", ".join(cols)))
        conn.execute("CREATE INDEX IF NOT EXISTS idx_%s_at ON %s (part, at)" % (hist, hist))
    have = set(_cols(conn, hist))
    for c in cols:
        if c not in have:
            conn.execute("ALTER TABLE %s ADD COLUMN %s" % (hist, c))
    conn.execute("DROP VIEW IF EXISTS %s_now" % table)            # 보기는 받은 정보가 아니다 — 칸이 늘면 다시 만든다
    conn.execute("CREATE VIEW %s_now AS SELECT %s FROM %s h WHERE h.at = (SELECT MAX(b.at) FROM list_batch b "
                 "WHERE b.name = '%s' AND b.part = h.part AND b.same_as IS NULL)" % (table, ", ".join(cols), hist, table))
    if not conn.execute("SELECT 1 FROM list_batch WHERE name = ? LIMIT 1", (table,)).fetchone():
        _seed(conn, table, cols, part_col)


def _seed(conn, table, cols, part_col):
    """옛 표 내용을 묶음마다 벌 하나로 옮겨 담는다 — 받은 때는 그 표의 updated_at 가장 늦은 값 ·
    그 칸이 없으면 「모름」(UNKNOWN_AT · day 빈칸) — 지금 시각을 붙이면 같은 초에 받은 새 벌보다 늦은 것으로 셈된다."""
    parts = [r[0] for r in conn.execute("SELECT DISTINCT %s FROM %s" % (part_col, table))] if part_col else [""]
    for p in parts:
        where, args = ("WHERE %s = ?" % part_col, (p,)) if part_col else ("", ())
        at = None
        if "updated_at" in cols:
            at = conn.execute("SELECT MAX(updated_at) FROM %s %s" % (table, where), args).fetchone()[0]
        at = at or UNKNOWN_AT
        n = conn.execute("SELECT COUNT(*) FROM %s %s" % (table, where), args).fetchone()[0]
        if not n:
            continue
        conn.execute("INSERT INTO %s_hist (day, at, part, %s) SELECT ?, ?, ?, %s FROM %s %s" % (
            table, ", ".join(cols), ", ".join(cols), table, where), (_day(at), at, p or "") + args)
        conn.execute("INSERT OR IGNORE INTO list_batch (name, part, at, day, rows, same_as, seed) VALUES (?, ?, ?, ?, ?, NULL, 1)",
                     (table, p or "", at, _day(at), n))


def _day(at):
    return "" if at == UNKNOWN_AT else at[:10].replace("-", "")


def latest(conn, table, part=""):
    """그 묶음의 내용 있는 가장 최근 벌의 받은 때 — 없으면 None."""
    r = conn.execute("SELECT MAX(at) FROM list_batch WHERE name = ? AND part = ? AND same_as IS NULL", (table, part)).fetchone()
    return r[0] if r else None


def on_day(conn, table, day, part=""):
    """그날 끝까지 받은 것 중 내용 있는 가장 늦은 벌의 받은 때(YYYYMMDD) — 그날 줄이 없으면 그 앞 가장 가까운 벌 · 없으면 None."""
    r = conn.execute("SELECT MAX(at) FROM list_batch WHERE name = ? AND part = ? AND same_as IS NULL AND day <= ?",
                     (table, part, day)).fetchone()
    return r[0] if r else None


def last_seen(conn, table, part=None):
    """가장 최근에 받은 때(같은 내용이라 줄을 안 넣은 때 포함) — 없으면 None."""
    q, a = "SELECT MAX(at) FROM list_batch WHERE name = ?", [table]
    if part is not None:
        q += " AND part = ?"
        a.append(part)
    r = conn.execute(q, a).fetchone()
    return r[0] if r else None


def save(conn, table, cols, rows, part="", skip=("updated_at",), at=None):
    """받은 목록을 벌 하나로 더한다 — 앞 벌과 내용이 같으면(skip 칸은 빼고 견줌) 줄은 안 넣고 받은 때만 남긴다.
    rows 는 cols 차례의 튜플. 돌려줌 {at, rows, same}. 같은 받은 때(초)를 두 번 부르면 두 번째는 아무것도 안 함."""
    at = at or datetime.now(KST).isoformat(timespec="seconds")
    if conn.execute("SELECT 1 FROM list_batch WHERE name = ? AND part = ? AND at = ?", (table, part, at)).fetchone():
        return {"at": at, "rows": 0, "same": None}
    keep = [i for i, c in enumerate(cols) if c not in skip]
    key = lambda r: tuple(r[i] for i in keep)
    prev = latest(conn, table, part)
    same = None
    if prev:
        old = conn.execute("SELECT %s FROM %s_hist WHERE part = ? AND at = ?" % (", ".join(cols[i] for i in keep), table),
                           (part, prev)).fetchall()
        if sorted(map(tuple, old), key=repr) == sorted(map(key, rows), key=repr):
            same = prev
    day = _day(at)
    if same is None:
        conn.executemany("INSERT INTO %s_hist (day, at, part, %s) VALUES (?, ?, ?, %s)" % (
            table, ", ".join(cols), ", ".join("?" * len(cols))), [(day, at, part) + tuple(r) for r in rows])
    conn.execute("INSERT INTO list_batch (name, part, at, day, rows, same_as) VALUES (?, ?, ?, ?, ?, ?)",
                 (table, part, at, day, len(rows), same))
    return {"at": at, "rows": 0 if same else len(rows), "same": same}


def ready(conn, table):
    """읽는 곳이 _now 보기를 쓸 수 있나 — 읽기 전용 서버는 쓰는 서버가 보기를 만들기 전까지 옛 표를 읽는다."""
    try:
        return _has(conn, table + "_now", "view") and conn.execute(
            "SELECT 1 FROM list_batch WHERE name = ? LIMIT 1", (table,)).fetchone() is not None
    except sqlite3.Error:
        return False


def src(conn, table):
    """읽을 이름 — 보기가 준비됐으면 <table>_now · 아니면 옛 표."""
    return table + "_now" if ready(conn, table) else table
