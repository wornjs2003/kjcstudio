# -*- coding: utf-8 -*-
"""받은 정보를 줄마다 쌓기만 한다 — 고쳐 쓰지도 지우지도 않는다 (2026-11-30).

재권님 「서버가 그날그날 내려받는 정보는 어떠한 일이 있어서 수정되면 안된다 … 지우는것도 절대 안된다」 ·
「날마다로 해놔 일괄된 룰이여야 해」 → 「가 로하고 읽을때는 내가 정할거야」(11-30 16:41 · 개발3 창) ·
CLAUDE.md 「서버는 받은 정보를 더하기만 한다 — 고쳐 쓰지도 지우지도 않는다 · 셈 결과는 저장하지 않는다」.

개발1 의 `list_batch.py`(목록을 통째로 받는 표) 와 같은 꼴이다 — 쌓는 표는 `<옛 표>_hist`(_day · _at · _part + 옛 칸 전부) ·
읽는 이름은 `<옛 표>_now`. 받은 날 · 받은 때 칸 이름에 밑줄을 붙인 것은 여기 표 대부분이 이미 day · at 칸을 갖고 있어서다(겹치면 못 만든다).
다른 것은 붙이는 길 하나다 — 여기 표들은 목록이 아니라 **줄 하나씩**(열쇠마다) 받아 덮어써서,
읽고 쓰는 코드 백수십 줄(남의 파일 포함)을 고치지 않게 DB 안에서 갈아 끼운다.

    전에     <표> 에 INSERT OR REPLACE · UPDATE · DELETE — 같은 열쇠면 앞 값이 사라졌다
    지금     <표>_old   옛 표 — 이름만 바꿨다 · 더 쓰지도 지우지도 않는다
             <표>_hist  처음 한 번 옛 표 내용을 「모름」 받은 때로 옮겨 담고(더하기) · 그 뒤 받을 때마다 앞 줄과 다르면 새 줄로 더한다
             <표>       보기 — 열쇠마다 가장 최근 줄. 읽는 코드는 옛 이름 그대로 읽어 지금과 같은 값을 본다(읽는 법은 재권님이 정하심)
             <표>_now   같은 보기(개발1 꼴과 이름을 맞춤)
             트리거     보기에 INSERT · REPLACE · UPDATE 가 오면 앞 줄과 다를 때만 _hist 에 새 줄 · DELETE 는 아무것도 안 하고 셈만 남긴다

**옛 코드로 돌아가도 안 깨진다** — 옛 코드의 쓰기는 보기로 가 트리거를 탄다. 읽기 전용 서버(8764 · 세션)는 보기를 읽는다.
**보기에 못 하는 것** — UPSERT(ON CONFLICT) · 색인 · 칸 더하기 · rowcount/lastrowid. 앞 둘은 아래 `merge` · `insert_new`,
뒤 둘은 `marketdb` 의 쓰는 연결이 갈아 끼운다(`ddl`). rowcount 를 보던 자리는 코드에서 고쳤다.
"""

import re
import sqlite3

HEAD = ("_day", "_at", "_part")   # _hist 앞 세 칸 — 받은 날 · 받은 때 · 묶음(늘 빈칸 · 개발1 꼴과 칸을 맞춤)
UNKNOWN_AT = "0000-00-00T00:00:00"     # 옮겨 담은 옛 줄의 받은 때 — 개발1 list_batch 와 같은 값
NOW_AT = "strftime('%Y-%m-%dT%H:%M:%S','now','+9 hours')"
NOW_DAY = "strftime('%Y%m%d','now','+9 hours')"

#: 쌓기로 바꾼 표 → 열쇠. 셈 결과를 저장하는 표(종가배팅 판 · 상위 · 순위 등)는 룰 4번(저장하지 않음)이라 여기 없다.
#: 개발1(목록 꼴) · 개발2(단타 판 · 봉) 몫도 여기 없다 — 개념정의 목록 ⑧(11-30 16:2x) 몫.
TABLES = {
    "investor_daily": ("code", "date"),
    "fin_quarter": ("code", "ym"),
    "float_shares": ("stock_code",),
    "short_daily": ("stock_code", "d"),
    "dart_disclosures": ("rcept_no",),
    "dart_gov": ("stock_code",),
    "dart_corps": ("corp_code",),
    "earnings_beat_doc": ("rcept_no",),
    "earnings_beat_naver": ("code",),
    "good_news_detail": ("rcept_no",),
    "vi_day": ("day", "code", "at"),
    "vi_day_meta": ("day",),
    "market_day": ("day",),
    "turnover_day": ("day", "code"),
    "turnover_slot": ("day", "slot", "code"),
    "vol_snap": ("day", "code", "bound"),
    "flow_snap": ("day", "kind", "code", "hm"),
    "pre_minute": ("day", "code", "hm"),
    "pre_vol_min": ("day", "hm", "code"),
    "nxt_board": ("day", "code"),
    "nxt_fut": ("day", "which"),
    "nxt_pre": ("day", "code"),
    "inv_est": ("day", "code", "seq"),
    "expect_log": ("day", "kind", "code", "hhmm"),
    "news_tr": ("orig",),
    "news_items": ("link",),
    "trade_journal": ("id",),
    "trade_journal_state": ("k",),
    "trade_result": ("journal_id", "pc"),
    "watch_log": ("day", "code"),
    "market_event": ("day", "market", "kind", "at"),
    "market_event_log": ("day", "at"),
    "auto_watch_day": ("day", "code"),
    "auto_watch_add": ("day",),
    "auto_watch_yearfill": ("code",),
    "auto_watch_pre": ("day", "code"),
}
#: 새 줄에 번호를 매겨 줘야 하는 칸(옛 표가 AUTOINCREMENT 로 매기던 것)
AUTO_ID = {"trade_journal": "id"}

BLOCKED = """CREATE TABLE IF NOT EXISTS row_hist_blocked (
               name TEXT NOT NULL, day TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (name, day))"""
# ↑ 막은 DELETE 를 날마다 센다 — 받은 정보가 아니라 이 장치의 셈이라 n 을 더해 간다

_done = set()          # 이 프로세스에서 쌓기로 바뀐 것을 확인한 표


def _q(name):
    return '"%s"' % name


def _kind(conn, name):
    r = conn.execute("SELECT type FROM sqlite_master WHERE name = ?", (name,)).fetchone()
    return r[0] if r else None


def _cols(conn, table):
    """(이름, 타입, 기본값) — 옛 표 또는 _hist 에서. _hist 의 앞 세 칸(_day · _at · _part)은 뺀다."""
    rows = conn.execute("PRAGMA table_info(%s)" % _q(table)).fetchall()
    out = [(r[1], r[2] or "", r[4]) for r in rows]
    if table.endswith("_hist"):
        out = [c for c in out if c[0] not in HEAD]
    return out


def _build(conn, table):
    """보기 · _now · 트리거를 _hist 칸에 맞춰 (다시) 만든다. 보기 · 트리거는 받은 정보가 아니다."""
    keys = TABLES[table]
    hist = table + "_hist"
    cols = _cols(conn, hist)
    names = [c[0] for c in cols]
    cl = ", ".join(_q(n) for n in names)
    conn.execute("DROP VIEW IF EXISTS %s" % _q(table + "_now"))
    conn.execute("DROP VIEW IF EXISTS %s" % _q(table))
    match = " AND ".join("h2.%s IS h.%s" % (_q(k), _q(k)) for k in keys)
    conn.execute("CREATE VIEW %s AS SELECT %s FROM %s h WHERE h.rowid = (SELECT MAX(h2.rowid) FROM %s h2 WHERE %s)"
                 % (_q(table), ", ".join("h.%s" % _q(n) for n in names), _q(hist), _q(hist), match))
    conn.execute("CREATE VIEW %s AS SELECT * FROM %s" % (_q(table + "_now"), _q(table)))

    def val(c, src):
        n, _t, d = c
        if AUTO_ID.get(table) == n:
            return "COALESCE(%s.%s, (SELECT COALESCE(MAX(%s), 0) + 1 FROM %s))" % (src, _q(n), _q(n), _q(hist))
        if d is not None and src == "NEW":
            return "COALESCE(NEW.%s, %s)" % (_q(n), d)
        return "%s.%s" % (src, _q(n))

    vals = [val(c, "NEW") for c in cols]
    same = " AND ".join("x.%s IS %s" % (_q(c[0]), v) for c, v in zip(cols, vals))
    ins = ("INSERT INTO %s (_day, _at, _part, %s) SELECT %s, %s, '', %s WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE %s)"
           % (_q(hist), cl, NOW_DAY, NOW_AT, ", ".join(vals), _q(table), same))
    for t in ("ins", "upd", "del"):
        conn.execute("DROP TRIGGER IF EXISTS %s" % _q("%s_hist_%s" % (table, t)))
    conn.execute("CREATE TRIGGER %s INSTEAD OF INSERT ON %s BEGIN %s; END"
                 % (_q(table + "_hist_ins"), _q(table), ins))
    changed = " OR ".join("OLD.%s IS NOT NEW.%s" % (_q(n), _q(n)) for n in names)
    conn.execute("CREATE TRIGGER %s INSTEAD OF UPDATE ON %s BEGIN "
                 "INSERT INTO %s (_day, _at, _part, %s) SELECT %s, %s, '', %s WHERE %s; END"
                 % (_q(table + "_hist_upd"), _q(table), _q(hist), cl, NOW_DAY, NOW_AT,
                    ", ".join("NEW.%s" % _q(n) for n in names), changed))
    conn.execute("CREATE TRIGGER %s INSTEAD OF DELETE ON %s BEGIN "
                 "INSERT INTO row_hist_blocked (name, day, n) VALUES ('%s', %s, 1) "
                 "ON CONFLICT(name, day) DO UPDATE SET n = n + 1; END"
                 % (_q(table + "_hist_del"), _q(table), table, NOW_DAY))


def _migrate(conn, table):
    """옛 표 → _old · _hist 를 만들어 옛 내용을 옮겨 담음 · 보기 · 트리거. 한 트랜잭션."""
    cols = _cols(conn, table)
    hist = table + "_hist"
    keys = TABLES[table]
    missing = [k for k in keys if k not in [c[0] for c in cols]]
    if missing:
        raise sqlite3.OperationalError("%s 에 열쇠 칸 %s 없음" % (table, ",".join(missing)))
    cl = ", ".join(_q(c[0]) for c in cols)
    defs = ", ".join("%s %s%s" % (_q(n), t, "" if d is None else " DEFAULT %s" % d) for n, t, d in cols)
    conn.execute("CREATE TABLE %s (_day TEXT NOT NULL, _at TEXT NOT NULL, _part TEXT NOT NULL DEFAULT '', %s)"
                 % (_q(hist), defs))
    has_rowid = True
    try:
        conn.execute("SELECT rowid FROM %s LIMIT 1" % _q(table))
    except sqlite3.OperationalError:
        has_rowid = False
    conn.execute("INSERT INTO %s (_day, _at, _part, %s) SELECT '', ?, '', %s FROM %s%s"
                 % (_q(hist), cl, cl, _q(table), " ORDER BY rowid" if has_rowid else ""), (UNKNOWN_AT,))
    conn.execute("CREATE INDEX IF NOT EXISTS %s ON %s (%s)"
                 % (_q("rh_%s_key" % table), _q(hist), ", ".join(_q(k) for k in keys)))
    # 옛 표에 걸려 있던 색인도 _hist 에 — 이름은 옛 표에 그대로 남으므로 rh_ 를 붙인다(안 옮기면 그 색인으로 읽던 셈이 느려진다)
    for (sql,) in conn.execute("SELECT sql FROM sqlite_master WHERE type = 'index' AND tbl_name = ? AND sql IS NOT NULL",
                               (table,)).fetchall():
        alt = _index_on_hist(sql, table)
        if alt:
            conn.execute(alt)
    conn.execute("ALTER TABLE %s RENAME TO %s" % (_q(table), _q(table + "_old")))
    _build(conn, table)


def ensure_all(conn):
    """쓰는 서버가 처음 DB 를 열 때 한 번. 옛 표가 남은 것만 쌓기로 바꾼다 — 표가 아직 없으면 넘긴다(다음 번에).
    돌려줌 {표: "바꿈" | "이미" | "없음" | 오류 글}."""
    out = {}
    conn.execute(BLOCKED)
    for t in TABLES:
        k = _kind(conn, t)
        if k == "view" and _kind(conn, t + "_hist") == "table":
            _done.add(t)
            out[t] = "이미"
            continue
        if k != "table":
            out[t] = "없음"
            continue
        if _kind(conn, t + "_hist") or _kind(conn, t + "_old"):
            out[t] = "_hist · _old 이름이 이미 있어 안 바꿈"
            continue
        try:
            conn.execute("SAVEPOINT row_hist")
            _migrate(conn, t)
            conn.execute("RELEASE row_hist")
            _done.add(t)
            out[t] = "바꿈"
        except sqlite3.Error as e:
            conn.execute("ROLLBACK TO row_hist")
            conn.execute("RELEASE row_hist")
            out[t] = "못 바꿈: %s" % e
    conn.commit()
    return out


# ── 보기에 못 하는 DDL 을 갈아 끼운다 (marketdb 의 쓰는 연결이 부른다) ─────────────────────────

_RE_INDEX = re.compile(r"^\s*CREATE\s+(UNIQUE\s+)?INDEX\s+(IF\s+NOT\s+EXISTS\s+)?(\S+)\s+ON\s+[\"`]?(\w+)[\"`]?\s*\(", re.I)
_RE_ADD = re.compile(r"^\s*ALTER\s+TABLE\s+[\"`]?(\w+)[\"`]?\s+ADD\s+(?:COLUMN\s+)?(.+?)\s*;?\s*$", re.I | re.S)


def ddl(conn, sql):
    """쌓기로 바뀐 표에 오는 DDL 이면 갈아 끼운 글을 돌려준다 — 아니면 None(그대로 돈다).
    색인 → _hist 에(UNIQUE 는 뺀다 — 같은 열쇠가 여러 줄이라) · 칸 더하기 → _hist 에 더하고 보기 · 트리거를 다시 만든다."""
    m = _RE_INDEX.match(sql or "")
    if m and m.group(4) in TABLES and m.group(4) in _done:
        return _index_on_hist(sql, m.group(4))
    m = _RE_ADD.match(sql or "")
    if m and m.group(1) in TABLES and m.group(1) in _done:
        t = m.group(1)
        conn.execute("ALTER TABLE %s ADD COLUMN %s" % (_q(t + "_hist"), m.group(2)), ())
        _build(conn, t)
        return "SELECT 0 WHERE 0"
    return None


def _index_on_hist(sql, table):
    """「CREATE [UNIQUE] INDEX [IF NOT EXISTS] 이름 ON 표 (…)」 → 「CREATE INDEX IF NOT EXISTS rh_이름 ON 표_hist (…)」.
    UNIQUE 는 뺀다 — 같은 열쇠가 여러 줄이다. 꼴이 다르면 None."""
    m = _RE_INDEX.match(sql or "")
    if not m or m.group(4) != table:
        return None
    name = m.group(3).strip('"`[]')
    return "CREATE INDEX IF NOT EXISTS %s ON %s (%s" % (_q("rh_" + name), _q(table + "_hist"), sql[m.end():])


def split_script(script):
    """executescript 글을 문장으로 나눈다 — 트리거 안의 ; 도 sqlite3.complete_statement 로 가른다."""
    out, buf = [], ""
    for line in (script or "").splitlines(True):
        buf += line
        if sqlite3.complete_statement(buf):
            if buf.strip().strip(";").strip():
                out.append(buf)
            buf = ""
    if buf.strip():
        out.append(buf)
    return out


def touches(sql):
    """그 글이 쌓기로 바뀐 표를 건드리나 — executescript 를 나눠 돌릴지 가른다."""
    return any(re.search(r"\b%s\b" % t, sql or "") for t in _done)


# ── 보기에 못 하는 쓰기 ─────────────────────────────────────────────────────

def _latest(conn, table, keyvals):
    keys = TABLES[table]
    w = " AND ".join("%s IS ?" % _q(k) for k in keys)
    cur = conn.execute("SELECT * FROM %s WHERE %s" % (_q(table), w), tuple(keyvals))
    r = cur.fetchone()
    if r is None:
        return None
    return dict(zip([d[0] for d in cur.description], tuple(r)))


def merge(conn, table, cols, rows, update=(), coalesce=()):
    """UPSERT(ON CONFLICT … DO UPDATE) 대신 — 앞 줄을 읽어 합친 한 줄을 보기에 넣는다(트리거가 다를 때만 쌓는다).
    update   새 값으로 바꾸던 칸(excluded.c) · coalesce  새 값이 없으면 앞 값을 두던 칸(COALESCE(excluded.c, t.c))
    그 밖 칸은 앞 줄이 있으면 앞 값 그대로(UPSERT 가 안 건드리던 칸) · 없으면 넣은 값."""
    keys = TABLES[table]
    upd, coa = set(update), set(coalesce)
    for r in rows:
        new = dict(zip(cols, r))
        old = _latest(conn, table, [new[k] for k in keys])
        if old is None:
            row = new
        else:
            row = dict(old)
            for c in cols:
                if c in keys:
                    continue
                if c in upd:
                    row[c] = new[c]
                elif c in coa:
                    row[c] = new[c] if new[c] is not None else old.get(c)
        names = list(row)
        conn.execute("INSERT INTO %s (%s) VALUES (%s)" % (_q(table), ", ".join(_q(n) for n in names),
                                                          ", ".join("?" * len(names))), tuple(row[n] for n in names))


def insert_new(conn, table, cols, rows):
    """INSERT OR IGNORE · ON CONFLICT DO NOTHING 대신 — 그 열쇠가 아직 없을 때만 넣는다. 넣은 줄의 차례 목록을 돌려준다."""
    keys = TABLES[table]
    put = []
    for i, r in enumerate(rows):
        new = dict(zip(cols, r))
        if _latest(conn, table, [new.get(k) for k in keys]) is not None:
            continue
        conn.execute("INSERT INTO %s (%s) VALUES (%s)" % (_q(table), ", ".join(_q(c) for c in cols),
                                                          ", ".join("?" * len(cols))), tuple(r))
        put.append(i)
    return put


def exists(conn, table, keyvals):
    return _latest(conn, table, keyvals) is not None
