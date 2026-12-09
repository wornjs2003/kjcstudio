"""미국 실적 일정 — 빅테크 M7 · 반도체 연관 종목의 앞 2주 실적 발표일을 나스닥 실적 달력에서 받는다.

재권님 10-26 17:3x(시황분석 창) — Insight 「다가오는 일정」 에 「빅테크 M7 이랑 미국 주요 반도체 연관 종목들도 같이 체크」
→ 안 「서버가 하루 한 번 나스닥 실적 달력에서 앞 2주를 받아 M7 + 반도체 목록만 /api/macro/calendar 응답에 더함」 에 「응 해줘」(17:45 · 작업우선순위 경유 · 개발2).

    받는 곳   https://api.nasdaq.com/api/calendar/earnings?date=YYYY-MM-DD — 날마다 한 번 부른다(키 없음 · 브라우저 이름표가 있어야 답함)
              12-09 실측 하루치: rows 40 · 칸 symbol · name · time(time-after-hours / time-pre-market / time-not-supplied) · fiscalQuarterEnding
    언제      처음 부를 때 뒤에서 받고 그 뒤 RECEIVE_SEC 마다 다시 — 받는 동안 응답은 앞서 받은 것(없으면 빈 목록 + meta 「받는 중」)
    한국 시각  장 마감 뒤 = 미국 동부 16:00 · 장 전 = 08:30 을 macro 의 서머타임 셈(_release_at)에 넣는다 · 시각 없음은 kst 없음(지어내지 않음)

**일정 파일(holdings/data/market-calendar.json)은 안 고친다** — 결과 알림(events.py)이 그 파일의 회사 목록을 쓰므로, 받은 미국 실적은
응답에만 더해 알림 통 수가 늘지 않는다(개발1 확인 10-26). 같은 날 같은 회사가 파일에 이미 있으면 파일 줄을 쓰고 받은 줄은 뺀다.
"""
import json
import threading
import time
import urllib.request
from datetime import datetime, timedelta

from dart import KST
from secrets_guard import safe_message

URL = "https://api.nasdaq.com/api/calendar/earnings?date=%s"
_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36"

#: 앞으로 며칠을 받나(오늘 포함) — 안 「앞 2주」
DAYS_AHEAD = 14
#: 다시 받는 간격(초) — 안 「하루 한 번」
RECEIVE_SEC = 24 * 3600
#: 날짜마다 부르는 사이 쉬는 초 — 남의 공개 주소라 몰아 부르지 않는다
CALL_GAP_SEC = 1.0

#: 보는 종목 — 빅테크 M7 + 미국 주요 반도체 연관(설계 · 장비 · 메모리 · 파운드리 ADR). 늘리거나 줄이는 자리는 여기 한 곳
M7 = ("AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA")
SEMIS = ("AVGO", "AMD", "QCOM", "INTC", "MU", "TXN", "ADI", "MRVL", "NXPI", "MCHP", "ON", "ARM", "SNDK",
         "AMAT", "LRCX", "KLAC", "ASML", "TSM")
WATCH = M7 + tuple(s for s in SEMIS if s not in M7)

#: 나스닥 time 칸 → 미국 동부 시각(장 마감 뒤 · 장 전) · 그 밖은 시각 없음
TIME_ET = {"time-after-hours": "16:00", "time-pre-market": "08:30"}
TIME_NOTE = {"time-after-hours": "미국 장 마감 뒤", "time-pre-market": "미국 장 전"}

_state = {"rows": [], "at": None, "error": None, "busy": False}
_lock = threading.Lock()


def _get_day(day):
    req = urllib.request.Request(URL % day, headers={"User-Agent": _UA, "Accept": "application/json, */*"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    return (data.get("data") or {}).get("rows") or []


def _receive():
    """앞 DAYS_AHEAD 날을 받아 보는 종목 줄만 남긴다 → [{date, symbol, name, time, quarter}]. 하루라도 못 받으면 그 날은 빈다(오류는 error 에)."""
    today = datetime.now(KST).date()
    out, errs = [], []
    for i in range(DAYS_AHEAD):
        day = (today + timedelta(days=i)).isoformat()
        try:
            for r in _get_day(day):
                if r.get("symbol") in WATCH:
                    out.append({"date": day, "symbol": r["symbol"], "name": r.get("name") or r["symbol"],
                                "time": r.get("time") or "", "quarter": r.get("fiscalQuarterEnding") or ""})
        except Exception as e:
            errs.append("%s %s" % (day, safe_message(e, 80)))
        time.sleep(CALL_GAP_SEC)
    return out, errs


def _loop():
    while True:
        try:                                   # 한 바퀴가 터져도 받기 줄은 안 죽는다 — 오류는 error 칸 · 로그에(qa 덧 12-09)
            rows, errs = _receive()
            with _lock:
                _state.update(rows=rows, at=datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
                              error=("못 받은 날 %d — %s" % (len(errs), errs[0])) if errs else None)
            print("  미국 실적  : 앞 %d일 보는 종목 %d건 · 못 받은 날 %d" % (DAYS_AHEAD, len(rows), len(errs)))
        except Exception as e:
            with _lock:
                _state["error"] = "받기 바퀴 실패 — %s" % safe_message(e, 120)
            print("  미국 실적  : 받기 바퀴 실패 (%s)" % type(e).__name__)
        time.sleep(RECEIVE_SEC)


def snapshot():
    """받아 둔 줄과 상태. 처음 부르면 뒤에서 받기를 켠다(서버마다 한 번)."""
    with _lock:
        if not _state["busy"]:
            _state["busy"] = True
            threading.Thread(target=_loop, daemon=True, name="us-earnings").start()
        return list(_state["rows"]), {"at": _state["at"], "error": _state["error"], "days": DAYS_AHEAD,
                                      "watch": len(WATCH), "source": "api.nasdaq.com 실적 달력"}


def events(names, release_at):
    """일정 파일 줄과 같은 꼴로 바꾼다. names — {티커: 한글 이름} · release_at — macro._release_at(같은 서머타임 셈)."""
    rows, meta = snapshot()
    out = []
    for r in rows:
        et = TIME_ET.get(r["time"])
        kst = release_at({"et": et}, r["date"]) if et else None
        note = TIME_NOTE.get(r["time"], "발표 시각 안 나옴")
        if r["quarter"]:
            note += " · 회계 분기 끝 %s" % r["quarter"]
        out.append({
            "date": r["date"], "kind": "실적", "country": "US", "symbol": r["symbol"],
            "title": "%s 실적" % (names.get(r["symbol"]) or r["name"]),
            "note": note, "source": "nasdaq",
            "kst": kst.strftime("%Y-%m-%d %H:%M") if kst else None,
            "kstDate": kst.strftime("%Y-%m-%d") if kst else r["date"],
        })
    return out, meta
