# -*- coding: utf-8 -*-
"""종목 풍선 — 섹터 · 주요 매출원 (2026-10-26 재권님 「실시간 순위나 차트 종목 이름위에 마우스 올리면 해당 종목의 섹터나
주요매출원을 보고싶은데」 → 출처 「(다) 둘 다」 · 작업우선순위 경유).

    네이버(FnGuide) 기업분석   섹터 둘(거래소 업종 · WICS) + 기업개요 세 줄 — 순위 350종목 거의 다 · 비중 % 없음 · 비공식(바뀔 수 있다)
    DART 정기보고서           「주요 제품 및 서비스」 절의 매출 표 — 공식 · 비중 % 있음 · 표 모양이 회사마다 달라 읽히는 종목만

화면은 `/api/dart/profile?code=` 하나로 받는다(kis_proxy.py). **값은 이 파일 한 곳이 받는다** — Insight 의 회사 카드 도구
(company-setup/tools/fetch-company-cards.py)도 같은 DART 표를 읽는데, 두 구역이 같은 값을 쓰면 홀딩스 서버가 기준이다
(CLAUDE.md 「두 구역이 같은 값을 쓰면」). 표를 읽는 셈(`_section` · `_tables` · 매출 표 고르기)은 그 도구에서 옮겨 왔다 —
**지금은 두 벌이다.** 그 도구가 이 주소를 부르게 바뀌면 한 벌이 된다(시황분석에 알림).

받은 값은 서버 폴더의 `holdings/.company-profile.json`(git 밖)에 쥔다 — 개요는 PROFILE_TTL, DART 표는 DART_TTL 동안 다시 안 받는다.
못 받은 칸은 지어내지 않고 `null` + 까닭(`error`)을 남긴다. 처음 보는 종목은 그 자리에서 받는다(네이버 한 번 · DART 두 번).
"""
import io
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone

import dart
from docstore import write_json_atomic
from secrets_guard import safe_message

KST = timezone(timedelta(hours=9))
HOLDINGS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE_PATH = os.path.join(HOLDINGS_DIR, ".company-profile.json")

PROFILE_TTL = 7 * 86400        # 기업개요 · 섹터 — 거의 안 바뀐다
DART_TTL = 7 * 86400           # 새 정기보고서가 나왔나 일주일에 한 번 본다(분기마다 나온다)
FAIL_TTL = 86400               # 못 받았으면 하루 뒤 다시
NAVER_URL = "https://navercomp.wisereport.co.kr/v2/company/c1010001.aspx?cmp_cd=%s"
UA = "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/120 Safari/537.36"
TBL_ROWS, TBL_CELL = 12, 60    # 표는 줄 · 칸 그대로 옮기되 길이만 자른다(해석하지 않는다)
SUMMARY_MAX = 3
DART_VER = 2                   # 쥔 DART 값의 모양 — 바뀌면 다시 받는다(2: 합친 칸 spans · qa 검수 10-26)
NAVER_VER = 2                  # 쥔 네이버 값의 모양 — 바뀌면 다시 받는다(2: 발행주식수 · 유동비율 shares · floatPct · 11-23 단타 풀린 시총)
CODE_RE = r"[0-9A-Z]{6}"       # 개요를 받는 종목 코드 — 영문 섞인 새 코드(0004V0 꼴)도 네이버 · DART 가 받는다
ETN_RE = r"Q\d{6}"             # 상장지수증권 코드 — 회사 공시가 없어 받지 않고 「없음」 으로 답한다
ETN_NONE = "회사 개요 없음 — ETN 은 회사 공시가 없습니다"

_store = None
_lock = threading.Lock()
_busy = {}                     # code -> threading.Lock — 같은 종목을 둘이 동시에 받지 않게

STORE_PULL_SEC = 300           # 읽기 전용 서버가 상류(8765)에서 쥔 것을 다시 받는 간격
STORE_PULL_FAIL_SEC = 60       # 못 받았으면 이만큼 뒤 다시
_up = {"base": None, "at": 0.0, "pulledAt": None, "error": None}


def use_upstream(get_base):
    """읽기 전용 서버 — 쥔 것을 제 파일 대신 상류(8765)의 /api/dart/profile-store 에서 받는다.
    get_base() → 상류 주소 | None. 상류가 있으면 파일을 안 쓰고 · 네이버 · DART 를 안 부르고 · 채우기를 안 돈다(받는 곳은 8765 하나)."""
    _up["base"] = get_base


def _upstream():
    f = _up["base"]
    return f() if f else None


def _pull(base):
    """상류가 쥔 것 통째를 받아 _store 로 — 못 받으면 앞에 받은 것을 그대로 두고 까닭을 _up.error 에(처음이면 빈 것)."""
    global _store
    try:
        with urllib.request.urlopen(base + "/api/dart/profile-store", timeout=10) as r:
            j = json.loads(r.read().decode("utf-8"))
        if not j.get("ok") or not isinstance(j.get("data"), dict):
            raise ValueError(j.get("error") or "받은 모양이 다름")
        _store = j["data"]
        _up.update(at=time.time(), pulledAt=_now(), error=None)
    except Exception as e:
        _up.update(at=time.time() - STORE_PULL_SEC + STORE_PULL_FAIL_SEC, error="상류(8765)에서 못 받음: %s" % safe_message(e, 120))
        if _store is None:
            _store = {}


def _load():
    global _store
    base = _upstream()
    if base:
        if _store is None or time.time() - _up["at"] >= STORE_PULL_SEC:
            _pull(base)
        return _store
    if _store is None:
        try:
            with open(STORE_PATH, encoding="utf-8") as f:
                _store = json.load(f)
        except (OSError, ValueError):
            _store = {}
    return _store


def _save():
    if _upstream():
        return                                     # 읽기 전용 서버는 제 파일을 안 쓴다
    try:
        write_json_atomic(STORE_PATH, _store, indent=None)
    except Exception as e:
        print("[종목 풍선] 저장 못 함 (%s)" % type(e).__name__, flush=True)


def _now():
    return datetime.now(KST).isoformat(timespec="seconds")


def _age(part):
    try:
        return time.time() - datetime.fromisoformat(part["at"]).timestamp()
    except (KeyError, TypeError, ValueError):
        return float("inf")


def _clean(s):
    t = re.sub(r"<[^>]+>", " ", s or "")
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&#39;", "'")
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------- 네이버(FnGuide)

def fetch_naver(code):
    """섹터 둘 + 기업개요 줄. ETF 처럼 개요가 없는 종목은 빈 값 · error."""
    req = urllib.request.Request(NAVER_URL % code, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=10) as r:
        html = r.read().decode("utf-8", "replace")
    lines = [_clean(x) for x in re.findall(r'class="line-left">([^<]*)<', html)]
    krx = next((x.split(":", 1)[1].strip() for x in lines if re.match(r"(KOSPI|KOSDAQ|KONEX)\s*:", x)), None)
    wics = next((x.split(":", 1)[1].strip() for x in lines if x.startswith("WICS")), None)
    summary = [_clean(x) for x in re.findall(r'class="dot_cmp"[^>]*>(.*?)</li>', html, re.S)][:SUMMARY_MAX]
    # 발행주식수 · 유동비율(보통주) — 단타 판 풀린 시총(재권님 11-23 「전종목의 거래되는 총 시가」) · 못 읽으면 None(0 아님)
    flat = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    m = re.search(r"발행주식수/유동비율\s*([\d,]+)\s*주\s*/\s*([\d.]+)\s*%", flat)
    out = {"at": _now(), "v": NAVER_VER, "krx": krx or None, "wics": wics or None, "summary": [s for s in summary if s],
           "shares": int(m.group(1).replace(",", "")) if m else None, "floatPct": float(m.group(2)) if m else None,
           "from": "https://finance.naver.com/item/coinfo.naver?code=%s" % code}
    if not (out["krx"] or out["wics"] or out["summary"]):
        out["error"] = "개요 없음(ETF · 리츠 등)"
    return out


# ---------------------------------------------------------------- DART 정기보고서 매출 표
# 셈은 company-setup/tools/fetch-company-cards.py 의 `_section` · `_tables` · `biz_tables`(매출 표 갈래)에서 옮겼다.

def _section(x, pat):
    ts = [(m.start(), _clean(m.group(1))) for m in re.finditer(r"<TITLE[^>]*>(.*?)</TITLE>", x, re.S)]
    for i, (p, t) in enumerate(ts):
        if i and re.search(pat, t) and not t.startswith("목"):
            return x[p: ts[i + 1][0] if i + 1 < len(ts) else len(x)]
    return None


def _span(attrs, name):
    m = re.search(name + r'\s*=\s*"?(\d+)', attrs or "", re.I)
    return int(m.group(1)) if m and int(m.group(1)) > 1 else 1


def _tables(sec, spans=False):
    """표마다 줄 목록. spans=True 면 (줄 목록, 칸마다 [줄 합침, 칸 합침]) — 원본의 ROWSPAN · COLSPAN 을 남겨야
    화면이 칸을 제자리에 놓는다(안 남기면 「매출액 · 비중」 줄이 한 칸씩 왼쪽으로 밀린다 · qa 검수 10-26)."""
    out = []
    for m in re.finditer(r"<TABLE(.*?)</TABLE>", sec or "", re.S):
        rows, sp = [], []
        for tr in re.findall(r"<TR[^>]*>(.*?)</TR>", m.group(1), re.S):
            cells = re.findall(r"<T[DHEU]([^>]*)>(.*?)</T[DHEU]>", tr, re.S)
            row = [_clean(c)[:TBL_CELL] for _a, c in cells]
            if any(row):
                rows.append(row)
                sp.append([[_span(a, "ROWSPAN"), _span(a, "COLSPAN")] for a, _c in cells])
        out.append((rows, sp) if spans else rows)
    return out


def _unit_before(ts, i):
    if i and len(ts[i - 1]) == 1:
        u = " ".join(ts[i - 1][0])
        if "단위" in u:
            return u
    return None


def _corp_code(code):
    with dart._db_lock, dart.db_conn() as conn:
        r = conn.execute("SELECT corp_code FROM dart_corps WHERE stock_code = ?", (code,)).fetchone()
    return r["corp_code"] if r else None


def fetch_dart(code, key, prev=None):
    """최신 정기보고서의 「주요 제품」 매출 표. 쥔 보고서와 같으면 문서를 다시 안 받는다."""
    cc = _corp_code(code)
    if not cc:
        return {"at": _now(), "product": None, "error": "DART 고유번호 없음"}
    bgn = (datetime.now(KST) - timedelta(days=400)).strftime("%Y%m%d")
    q = urllib.parse.urlencode({"crtfc_key": key, "corp_code": cc, "bgn_de": bgn, "pblntf_ty": "A", "page_count": 20})
    lst = json.loads(dart._dart_get(dart.DART_API + "/list.json?" + q, 15).decode("utf-8", "replace"))
    reps = [x for x in lst.get("list") or [] if re.search(r"사업보고서|반기보고서|분기보고서", x.get("report_nm", ""))]
    if not reps:
        return {"at": _now(), "product": None, "error": "정기보고서 없음"}
    rep = reps[0]
    if prev and prev.get("rcept") == rep["rcept_no"] and "product" in prev and prev.get("v") == DART_VER:
        # 같은 보고서 — 다시 안 받는다. 앞서 오류로 붙은 failAt · error 는 뗀다(안 떼면 failAt 이 묵어 매번 다시 부른다 · 개념정의 검수 13:16)
        out = {k: v for k, v in prev.items() if k not in ("failAt", "error")}
        if not out.get("product"):
            out["error"] = "「주요 제품」 절에 매출 표 없음"
        out["at"] = _now()
        return out
    raw = dart._dart_get(dart.DART_API + "/document.xml?" + urllib.parse.urlencode(
        {"crtfc_key": key, "rcept_no": rep["rcept_no"]}), 40)
    z = zipfile.ZipFile(io.BytesIO(raw))
    main = [n for n in z.namelist() if re.fullmatch(r"\d+\.xml", n)] or z.namelist()
    x = z.read(main[0]).decode("utf-8", "replace")
    out = {"at": _now(), "v": DART_VER, "rcept": rep["rcept_no"], "report": rep["report_nm"].strip(), "reportDate": rep["rcept_dt"],
           "from": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + rep["rcept_no"], "product": None}
    pairs = _tables(_section(x, r"주요\s*제품"), spans=True)
    ts = [t for t, _sp in pairs]
    for i, (t, sp) in enumerate(pairs):
        if len(t) >= 2 and re.search(r"매출|비율|비중", " ".join(t[0])):
            out["product"] = {"rows": t[:TBL_ROWS], "unit": _unit_before(ts, i), "cut": len(t) > TBL_ROWS}
            if any(c != [1, 1] for r in sp[:TBL_ROWS] for c in r):
                out["product"]["spans"] = sp[:TBL_ROWS]
            break
    if not out["product"]:
        out["error"] = "「주요 제품」 절에 매출 표 없음"
    return out


# ---------------------------------------------------------------- 묶기

def _naver_stale(nv):
    if nv and not nv.get("error") and nv.get("v") != NAVER_VER:
        return True                                # 옛 모양(유동비율 칸 전) — 다시 받는다 · 실패 기록은 아래 FAIL_TTL 그대로
    return _age(nv) > (FAIL_TTL if (not nv or nv.get("error") and not nv.get("summary")) else PROFILE_TTL)


def _refresh_naver(code, rec):
    """네이버 몫이 낡았으면 다시 받아 rec 에 넣는다 → 받았나. 풍선(profile)과 순위 섹터 채우기(아래)가 같이 쓴다."""
    if not _naver_stale(rec.get("naver")):
        return False
    try:
        rec["naver"] = fetch_naver(code)
    except Exception as e:
        rec["naver"] = {"at": _now(), "error": "네이버 못 받음: %s" % safe_message(e, 80)}
    return True


def profile(code, refresh=True):
    """{naver, dart} — 쥔 것이 낡았으면 그 자리에서 다시 받는다(refresh=False 면 쥔 것만 · 읽기 전용 서버는 늘 쥔 것만)."""
    with _lock:
        rec = dict(_load().get(code) or {})
        lk = _busy.setdefault(code, threading.Lock())
    if not refresh or _upstream():
        return rec
    with lk:
        with _lock:
            rec = dict(_load().get(code) or {})
        changed = _refresh_naver(code, rec)
        dt = rec.get("dart")
        key = dart.get_key()
        # 판(DART_VER)이 다르면 다시 받는 것은 **받아 둔 표가 있을 때만** — 실패 기록(고유번호 · 정기보고서 없음 · 예외)은
        # 판 표시가 없어도 FAIL_TTL 을 따른다. 안 그러면 풍선을 띄울 때마다 DART 를 다시 부른다(개념정의 검수 10-26 13:12)
        # 받다가 오류가 났으면(failAt) 그때부터 FAIL_TTL — 쥔 옛 표는 그대로 보이되 판이 달라도 그동안 다시 안 부른다(qa 검수 10-26 13:14)
        old_ver = bool(dt and dt.get("product")) and dt.get("v") != DART_VER
        if dt and dt.get("failAt"):
            stale = _age({"at": dt["failAt"]}) > FAIL_TTL
        else:
            stale = old_ver or _age(dt) > (FAIL_TTL if (not dt or not dt.get("product")) else DART_TTL)
        if key and stale:
            try:
                rec["dart"] = fetch_dart(code, key, dt)
            except Exception as e:
                rec["dart"] = dict(dt or {}, failAt=_now(), error="DART 못 받음: %s" % safe_message(e, 80))
            changed = True
        if changed:
            with _lock:
                _load()[code] = rec
                _save()
    return rec


def public(code, rec):
    """화면에 내는 모양 — 받는 칸 이름(rcept 등)은 빼지 않고, 없으면 null."""
    nv = rec.get("naver") or {}
    dt = rec.get("dart") or {}
    return {
        "code": code,
        "sector": {"krx": nv.get("krx"), "wics": nv.get("wics")},
        "summary": nv.get("summary") or [],
        "summaryFrom": nv.get("from"), "summaryAt": nv.get("at"), "summaryError": nv.get("error"),
        "products": dt.get("product"),
        "productsReport": dt.get("report"), "productsDate": dt.get("reportDate"),
        "productsFrom": dt.get("from"), "productsError": dt.get("error") if not dt.get("product") else None,
    }


# ---------------------------------------------------------------- 순위표 섹터 (2026-11-04)
# 재권님 「실시간 순위 종목 이름 옆에 섹터」 → 출처 「응 해 — 네이버 WICS 로」(11-04 · 보드 카드 「실시간 순위 종목 이름 옆 섹터 표기」).
# 풍선과 같은 값(위 naver.wics)을 쓴다 — 받는 곳이 하나라 풍선과 순위표의 이름이 안 갈린다.
# 순위 목록(350종목쯤)을 한 번에 받지 않고 뒤에서 한 종목씩 채운다 — 네이버 몫만(DART 는 풍선을 열 때만 · 하루 한도).
# 다 채운 뒤에는 SECTOR_RECHECK_SEC 마다 낡은 것(PROFILE_TTL)만 다시 본다.

SECTOR_FILL_SEC = 3.0          # 한 종목 받고 다음 종목까지 — 네이버를 몰아 부르지 않게 · --slow 서버는 SECTOR_SLOW_X 배
SECTOR_SLOW_X = 5
SECTOR_RECHECK_SEC = 3600      # 다 채운 뒤 낡은 것을 다시 보는 간격
SECTOR_LIST_TTL = 60           # 화면이 롱폴을 못 쓸 때 다시 묻는 간격(폴백) — 채우는 동안 조금씩 는다

_fill = {"started": False, "done": 0, "left": None, "at": None}


def sectors():
    """{code: WICS 이름} — 쥔 것만 낸다(받지 않는다). 없는 종목은 안 넣는다 — 화면은 빈칸으로 둔다."""
    with _lock:
        st = _load()
        return {c: (r.get("naver") or {}).get("wics") for c, r in st.items()
                if (r.get("naver") or {}).get("wics")}


def floats():
    """{code: 풀린 주식수(주)} — 한 곳은 float_shares.floats_info(DART 셈 → 네이버 → DART 유통 어림 → KIS 상장 어림 · 2026-11-24 재권님 「응 해」).
    부르는 곳(turnover · 단타 판)은 그대로 이것을 부른다 · 어느 것인지는 floats_src()."""
    import float_shares
    return {c: v[0] for c, v in float_shares.floats_info().items()}


def floats_src():
    """{code: 「dart」 · 「naver」 · 「dart-유통」(어림) · 「kis」(어림)} — floats() 의 값이 어디서 왔나."""
    import float_shares
    return {c: v[1] for c, v in float_shares.floats_info().items()}


def naver_floats():
    """{code: (풀린 주식수, 「naver」)} — 네이버 발행주식수 × 유동비율 · 쥔 것만(받지 않는다) · 둘 중 하나라도 못 읽은 종목은 안 넣는다(화면은 「못 잼」).
    float_shares.floats_info 의 ② — DART 셈이 없는 종목의 빈칸 메우기(두 벌이 아니라 차례).
    우선주(코드 끝자리가 0 이 아님)는 안 넣는다 — 네이버 그 칸이 보통주 값이라(005935 가 005930 과 같은 5,846,278,608주 · 74.96% · qa 검수 11-23 08:33)
    넣으면 풀린 시총이 보통주 크기로 부푼다. 우선주 유동주식수 출처는 아직 없다(「아직」 이지 「영영」 이 아님)."""
    with _lock:
        st = _load()
        out = {}
        for c, r in st.items():
            if not c.endswith("0"):
                continue
            nv = r.get("naver") or {}
            if nv.get("shares") and nv.get("floatPct") is not None:
                out[c] = (int(nv["shares"] * nv["floatPct"] / 100), "naver")
        return out


def fill_status():
    if _upstream():
        return dict(_fill, upstream={"pulledAt": _up["pulledAt"], "error": _up["error"]})
    return dict(_fill)


def store():
    """쥔 것 통째(사본) — 상류 주소 /api/dart/profile-store 가 내고 읽기 전용 서버가 받는다."""
    with _lock:
        return dict(_load())


def start_sector_fill(get_codes, slow=False):
    """뒤에서 순위 목록의 섹터를 채운다. get_codes() → 종목 코드 목록(순위 목록 · 부를 때마다 새로). 읽기 전용 서버는 안 돈다."""
    if _fill["started"] or _upstream():
        return False
    _fill["started"] = True
    gap = SECTOR_FILL_SEC * (SECTOR_SLOW_X if slow else 1)

    def loop():
        time.sleep(30)                      # 뜬 직후의 다른 일과 겹치지 않게
        while True:
            try:
                codes = [c for c in (get_codes() or []) if re.fullmatch(CODE_RE, c or "")]
            except Exception:
                codes = []
            with _lock:
                st = _load()
                todo = [c for c in codes if _naver_stale((st.get(c) or {}).get("naver"))]
            _fill["left"] = len(todo)
            for c in todo:
                with _lock:
                    lk = _busy.setdefault(c, threading.Lock())
                with lk:
                    with _lock:
                        rec = dict(_load().get(c) or {})
                    if _refresh_naver(c, rec):
                        with _lock:
                            _load()[c] = rec
                            _save()
                _fill["done"] += 1
                _fill["left"] -= 1
                _fill["at"] = _now()
                time.sleep(gap)
            time.sleep(SECTOR_RECHECK_SEC)

    threading.Thread(target=loop, daemon=True, name="sector-fill").start()
    return True


_want = {"q": [], "busy": False}


def want_sectors(codes):
    """순위 목록 밖 종목의 섹터를 뒤에서 받는다(단타 목록에 든 VI · 급등 종목 등 — 위 채우기는 순위 목록만 본다 · 11-19 「응 해줘」).
    네이버 몫이 낡은 것만 · SECTOR_FILL_SEC 간격 · 부르는 쪽은 기다리지 않는다(다음 sectors() 부터 보임). 읽기 전용 서버는 안 받는다."""
    if _upstream():
        return 0
    with _lock:
        st = _load()
        new = [c for c in codes if re.fullmatch(CODE_RE, c or "") and c not in _want["q"]
               and _naver_stale((st.get(c) or {}).get("naver"))]
    if not new:
        return 0
    _want["q"].extend(new)
    if _want["busy"]:
        return len(new)
    _want["busy"] = True

    def run():
        try:
            while _want["q"]:
                c = _want["q"].pop(0)
                with _lock:
                    lk = _busy.setdefault(c, threading.Lock())
                with lk:
                    with _lock:
                        rec = dict(_load().get(c) or {})
                    if _refresh_naver(c, rec):
                        with _lock:
                            _load()[c] = rec
                            _save()
                time.sleep(SECTOR_FILL_SEC)
        finally:
            _want["busy"] = False

    threading.Thread(target=run, daemon=True, name="sector-want").start()
    return len(new)
