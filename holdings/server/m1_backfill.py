# -*- coding: utf-8 -*-
"""빠진 1분봉 되받기 — 감시 목록(3천억 이상) 종목의 지난 거래일 중 1분봉이 비어 있는 날을 장 밖 시간에 받아 **더하기만** 한다 (2026-11-30).

재권님 — 단타 4 「3천억이상 1분봉 없는 종목들은 다 받는다」(11-24 09:3x · 시황분석1 창) → 새 룰 뒤 안
「비어 있는 시각의 봉만 새로 넣고, 이미 있는 봉은 그대로 두는 꼴 · 3천억 이상 종목의 1년 안 지난 날 · 장이 열리지 않은 시간에만」 에 「응」(11-30 18:1x · 개발 창).
룰 「서버는 받은 정보를 더하기만 한다 — 고쳐 쓰지도 지우지도 않는다」(CLAUDE.md · 11-30).

    대상      그날 감시 목록(dart.universe_rows_on — 쌓기 전 날은 지금 목록) × 지난 거래일(삼성전자 일봉 날 · market_hours.KEEP_TRADE_DAYS 안 · 오늘 뺌) · 최근 날부터
    건너뜀    그날 1분봉이 chip_live.DAY_FILL_HAVE 개 넘게 있음 · 받았다는 표시(sync_meta 「m1day:<종목>:<날>」 — chip_live.day_fill 과 같은 표시) 있음
    받는 길   kis_proxy._kr_past_chunk(주식일별분봉조회 · 20:00 에서 120분씩 거슬러 · 08:00 까지) — kis_proxy._kr_past_day 와 같은 길 · 호출 사이 BAR_FILL_CALL_GAP
    저장      1분 · 5분 다 `INSERT … ON CONFLICT DO NOTHING` — 이미 있는 시각의 봉은 안 고침(공용 save_candles 는 같은 시각을 덮어써서 안 씀)
    도는 때   쓰는 서버(8765)만 · 평일은 그날 감시 목록 하루치 쌓기(chip_live.day_fill)가 끝난 뒤부터 다음 날 ASK_UNTIL 까지 · 주말 · 휴장 날은 내내 · 낮은 차례(_prio.low)
    덧        봉을 더한 날은 승률 셈(dt30_win)과 단타 판 들고 있기(dt30._view)가 그날 것을 버림 — 늦게 더한 봉이 다음 셈에 들게(개념정의 덧 11-30 18:16)
"""
import threading
import time
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
ASK_UNTIL = (7, 30)           # 평일 아침 이 시각 전까지만(프리장 08:00 전 · 아침 받기들과 안 겹치게)
REST_SEC = 600                # 할 것이 없거나 때가 아닐 때 다시 보는 간격(DB 만 읽음 · KIS 안 부름)
REF_CODE = "005930"           # 거래일을 세는 일봉 — 삼성전자(휴장 · 정지 날이 없는 종목)

_INS = ("INSERT INTO candles (code, period, ts, open, high, low, close, volume) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(code, period, ts) DO NOTHING")
_done_days = set()            # 다 돈 날(못 받은 종목 없음) — 다음 바퀴에 DB 를 다시 안 훑음(메모리만)
_status = {"day": None, "done": 0, "skip": 0, "empty": 0, "fail": 0, "added": 0, "calls": 0, "at": None, "error": None}


def _now():
    return datetime.now(KST)


def status():
    return dict(_status)


def _days(proxy, today):
    import market_hours
    with proxy.db_conn() as conn:
        got = [r[0][:8] for r in conn.execute("SELECT ts FROM candles WHERE code = ? AND period = 'D' AND ts < ? ORDER BY ts DESC LIMIT ?",
                                              (REF_CODE, today, market_hours.KEEP_TRADE_DAYS))]
    return got                                         # 최근 날부터


def _have(proxy, code, day):
    with proxy.db_conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM candles WHERE code = ? AND period = '1m' AND ts >= ? AND ts < ?",
                            (code, day, day + "99")).fetchone()[0]


def _add(proxy, code, bars1):
    """1분 · 5분봉을 더하기만 → 새로 들어간 1분봉 수."""
    bars5 = proxy.aggregate_minutes(list(bars1), 5)
    bars1 = proxy.aggregate_minutes(list(bars1), 1)
    row = lambda p, b: (code, p, b["ts"], b["open"], b["high"], b["low"], b["close"], b["volume"])
    with proxy._db_lock, proxy.db_conn() as conn:
        before = conn.total_changes
        conn.executemany(_INS, [row("1m", b) for b in bars1])
        n = conn.total_changes - before
        conn.executemany(_INS, [row("5m", b) for b in bars5])
    return n


def one(proxy, cfg, code, day):
    """한 종목 하루 — 받아 더한 1분봉 수(빈 날이면 0) · 실패는 예외."""
    raw, t = {}, proxy.MINUTE_DAY_END
    for _ in range(proxy.KR_PAST_MAX_CALLS):
        if t < proxy.MINUTE_DAY_START:
            break
        rows = proxy._kr_past_chunk(cfg, code, day, "%02d%02d00" % (t // 60, t % 60))
        _status["calls"] += 1
        time.sleep(proxy.BAR_FILL_CALL_GAP)
        mine = [b for b in rows if b["ts"][:8] == day]
        for b in mine:
            m = int(b["ts"][8:10]) * 60 + int(b["ts"][10:12])
            if proxy.MINUTE_DAY_START <= m <= proxy.MINUTE_DAY_END:
                raw[b["ts"]] = b
        if not mine or len(mine) < len(rows):
            break
        t = min(int(b["ts"][8:10]) * 60 + int(b["ts"][10:12]) for b in mine) - 1
    return _add(proxy, code, raw.values()) if raw else 0


def _forget(day):
    """그날 봉을 더했으면 들고 있던 셈을 버림 — 저장한 것이 아니라 메모리만."""
    try:
        import dt30_win
        dt30_win.bars_forget(day)
    except Exception:
        pass
    try:
        import dt30
        with dt30._view["lock"]:
            dt30._view["d"].pop(day, None)
    except Exception:
        pass


def _may_run(proxy, now):
    """지금 받아도 되나 — 주말 · 휴장 날 내내 · 평일은 그날 하루치 쌓기가 끝난 뒤 ~ 다음 날 ASK_UNTIL 전."""
    import chip_live
    import market_hours
    hm = now.hour * 60 + now.minute
    if now.weekday() >= 5:
        return True
    day = now.strftime("%Y%m%d")
    if market_hours.today(proxy, day=day, now=now).get("open") is False:
        return True
    if hm < ASK_UNTIL[0] * 60 + ASK_UNTIL[1]:
        return True
    f = chip_live.status().get("dayFill") or {}
    return f.get("day") == day and f.get("sec") is not None


def run_once(proxy, cfg):
    """할 것을 최근 날부터 — 때가 지나면 멈춤 → 이번에 받은 종목 · 날 수."""
    import chip_live
    import dart
    today = _now().strftime("%Y%m%d")
    got = 0
    for day in _days(proxy, today):
        if day in _done_days:
            continue
        _status["day"] = day
        added_day, fail_day = 0, 0
        for r in dart.universe_rows_on(day):
            code = r["stock_code"] or ""
            if not (code.isdigit() and len(code) == 6):
                continue
            if not _may_run(proxy, _now()):
                return got
            key = "m1day:%s:%s" % (code, day)
            if proxy._meta_get(key) or _have(proxy, code, day) > chip_live.DAY_FILL_HAVE:
                _status["skip"] += 1
                continue
            try:
                n = one(proxy, cfg, code, day)
            except Exception as e:
                _status["fail"] += 1
                _status["error"] = type(e).__name__
                fail_day += 1
                continue
            proxy._meta_set(key, "1")                  # 받았다는 표시(빈 날 · 정지 날도) — 같은 날을 다시 안 부름
            _status["done" if n else "empty"] += 1
            _status["added"] += n
            added_day += n
            got += 1
        if not fail_day:
            _done_days.add(day)
        if added_day:
            _forget(day)
            print("  [1분봉 되받기] %s 더함 1분봉 %d개 · 지금까지 받은 종목·날 %d · 건너뜀 %d · 빈 날 %d · 못 받음 %d"
                  % (day, added_day, _status["done"], _status["skip"], _status["empty"], _status["fail"]), flush=True)
    return got


def start(proxy):
    """쓰는 서버(8765)가 뜰 때 한 번."""
    if not proxy.marketdb.writable():
        return False

    def loop():
        proxy._prio.low = True                         # 여유분으로 — 화면이 막 불렀으면 비켜선다
        time.sleep(120)
        while True:
            try:
                if _may_run(proxy, _now()):
                    _status["at"] = _now().strftime("%H:%M:%S")
                    run_once(proxy, proxy.load_secrets())
            except Exception as e:
                _status["error"] = type(e).__name__
                print("  [1분봉 되받기] 멈춤 — %s" % proxy.safe_message(e, 120), flush=True)
            time.sleep(REST_SEC)

    threading.Thread(target=loop, daemon=True, name="m1-backfill").start()
    return True
