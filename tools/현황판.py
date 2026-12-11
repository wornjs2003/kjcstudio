# -*- coding: utf-8 -*-
"""세션 현황판 — 터미널 칸 하나에 그린다 (2026-10-01 지시 · B 안).

재권님 —
    「각 세션별로 하는 업무 실시간으로 볼 수 있는 거 없을까」
    「세션 하나 열어서 그것만 실시간으로 갱신되는 걸 말한 거야」
    「가로를 좁게 … 마지막 커밋은 그번호를 볼필요는 없을거같고 세로로길게」
    → A·B·C 중 **「b 로하면 될거같아」**

    python3 tools/현황판.py              한 번 그린다
    python3 tools/현황판.py --watch      3초마다 다시 그린다

**읽는 곳 셋** — 모두 남이 적은 것이고 이 판은 읽기만 한다.

    상태        `herdr agent list` 의 `agent_status`
    하는 일      **8765 보드**의 그 담당 `doing` 카드 (가장 최근 것 + 외 N개)
    확인대기     그 카드 메모의 **`묻는 중:`** 줄 — 「일은 보드에서 시작한다」 가 정한 표기
                 뒤에 **`답:`** 이 오면 닫힌 것으로 본다

**커밋은 안 적는다** — 재권님 「그번호를 볼필요는 없을거같고」.
"""
import json, os, re, subprocess, sys, time, unicodedata

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DIM, OFF, BOLD = "\033[2m", "\033[0m", "\033[1m"
BLUE, YEL, GRAY, GREEN = "\033[94m", "\033[33m", "\033[90m", "\033[92m"
BOARD = (os.environ.get("KJC_BOARD_URL") or "http://127.0.0.1:8765").rstrip("/")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


def w(s):
    """보이는 폭. **모호한 폭 글자(「—」 · 「·」 · 「…」 · 「▶」 등 A)도 두 칸으로 센다** (2026-10-02).
    한글 터미널은 그것을 두 칸으로 그리는 일이 많아, 한 칸으로 세면 줄이 폭을 넘어 접혔다
    (작업우선순위 12:3x 실측). 좁게 그리는 터미널이면 자리가 조금 남을 뿐 넘치지 않는다."""
    return sum(2 if unicodedata.east_asian_width(c) in "WFA" else 1 for c in s)

def pad(s, n):
    s = str(s)
    while w(s) > n:
        s = s[:-1]
    return s + " " * max(0, n - w(s))

def 접기(s, n, 최대=2):
    """n 칸에서 끊어 나눈다. **자르지 않는다** — 재권님이 하실 일이 적힌 자리다.
       2026-10-01 실측 — 보드 21장을 38칸에 넣으면 두 줄이 16장, 세 줄은 0장이다."""
    줄, 지금 = [], ""
    for c in s:
        if w(지금) + w(c) > n:
            줄.append(지금); 지금 = ""
            if len(줄) >= 최대:
                return 줄
        지금 += c
    if 지금:
        줄.append(지금)
    return 줄 or [""]

def 접기_꼬리(본문, 꼬리, n, 최대=2):
    """`(외 N개)` 같은 꼬리는 **늘 보이게** 한다 — 잘리면 「(외 1」 이 되어 뜻이 없다.
       자리가 모자라면 **본문을 줄여서** 꼬리 자리를 만든다."""
    조각 = 접기(본문, n, 최대)
    if not 꼬리:
        return 조각
    마지막 = 조각[-1]
    while 마지막 and w(마지막) + w(꼬리) > n:
        마지막 = 마지막[:-1]
    조각[-1] = 마지막 + 꼬리
    return 조각

def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=5)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
    except Exception:
        return ""

def 칸폭(기본=40):
    """이 판이 도는 터미널의 폭.

    **먼저 터미널에 직접 묻는다** (2026-10-02). 전에는 `herdr pane current` 로 물었는데, 그것은
    **지금 앞에 있는 칸**을 답해서 75열 창에 139자 가름줄이 나와 접히고 겹쳤다(작업우선순위 실측).
    터미널이 아닐 때(파이프 등)만 herdr 에 묻는다.
    """
    try:
        if sys.stdout.isatty():
            return max(32, os.get_terminal_size(sys.stdout.fileno()).columns - 1)
    except OSError:
        pass
    try:
        나 = json.loads(run(["herdr", "pane", "current"]))["result"]["pane"]["pane_id"]
        d = json.loads(run(["herdr", "pane", "layout"]))
        for p in d["result"]["layout"]["panes"]:
            if p["pane_id"] == 나:
                return max(32, p["rect"]["width"] - 2)
    except Exception:
        pass
    return 기본

# 세션 블록 순서 — **재권님이 정하신 순서다** (2026-10-02 12:4x · 「순서만 조절하자」).
# ⚠️ **복제다.** 세션 이름 목록이 `CLAUDE.md` 「세션 역할 분담」 표에도 있다 — 순서는 그 표와
# **다르다**(그 표는 홈페이지_정리 · 주식 넷 · 개념정의 · 엔진_개발 · 작업우선순위 · 시황분석 · qa).
# 세션이 늘거나 이름이 바뀌면 두 곳을 봐야 한다. 여기 없는 이름은 맨 아래로 간다 — 사라지지 않는다.
세션순서 = list(dict.fromkeys(seat_names.seat_all("총관리", ("작업우선순위",)) + seat_names.seat_all("총관리 직속 · 룰팀", ("개념정의",))
                           + seat_names.seat_all("qa팀", ("qa",)) + seat_names.seat_all("총관리 직속 · 창구", ("홈페이지_정리",))
                           + seat_names.seat_all("개발팀", ("주식페이지_개발", "주식페이지_개발1", "주식페이지_개발2", "주식페이지_개발3", "시황분석"))))   # 담당 파일 못 읽으면 옛 이름

def _창이름들():
    """{세션 기록 id: Herdr 창 이름} — `tools/session-addr.py` 의 `labels()` 를 그대로 쓴다.

    **터미널 제목으로 이름을 읽지 않는다** (2026-10-02). 재시작하면 제목이 「Claude Code」 로
    지워져 아홉 블록이 전부 그 이름 · 「보드에 카드 없음」 이 됐다(작업우선순위 12:18 실측).
    Herdr 창 이름(재권님이 붙이신 이름)은 재시작에도 남는다. **같은 셈을 두 곳에 두지 않으려고**
    그 도구를 불러 쓴다 — 못 부르면 `None`(아래가 옛 방식으로 떨어진다).
    """
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, "..", "tools", "session-addr.py"),
                 os.path.join(here, "session-addr.py")):
        try:
            spec = importlib.util.spec_from_file_location("session_addr", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            got = mod.labels()
            if got is not None:
                return {sid: v[0] for sid, v in got.items()}
        except Exception:
            continue
    return None

def 세션들():
    try:
        d = json.loads(run(["herdr", "agent", "list"]))
    except Exception:
        return []
    창 = _창이름들() or {}
    def 이름(a):
        sid = (a.get("agent_session") or {}).get("value")
        n = 창.get(sid) if sid else None
        if n and n != "?":
            return n
        # 창 이름을 못 얻은 때만 — 이 이름은 재시작하면 「Claude Code」 로 낡는다
        return (a.get("terminal_title_stripped") or a.get("name") or "").strip()
    # **순서를 고정한다** — herdr 순서는 바뀐다. 훑어보는 판이라 같은 세션이 늘 같은 줄에 있어야 한다.
    # 표에 없는 이름은 맨 아래, 그 안에서는 이름순.
    자리 = {n: i for i, n in enumerate(세션순서)}
    return sorted(({"이름": 이름(a), "상태": a.get("agent_status"), "창": a.get("pane_id")} for a in d["result"]["agents"]),
                  key=lambda x: (자리.get(x["이름"], len(세션순서)), x["이름"]))

# 세션 이름 색 — **묶음 넷** (2026-10-02 12:5x 재권님 · 작업우선순위 경유).
# 같은 묶음은 같은 색, 묶음끼리는 다른 색. **색은 박지 않고 `theme.css` 의 있는 변수에서 읽는다.**
# ⚠️ **보드 담당 동그라미 색(이름 해시 · projects/index.html 의 whoColor)과 갈린다** — 재권님이 현황판만
# 두고 정하신 것이라 보드는 그대로다. 묶음에 없는 이름은 회색(멈춤 색)이다.
색묶음 = [
    (seat_names.seat_all("총관리", ("작업우선순위",)) + seat_names.seat_all("총관리 직속 · 룰팀", ("개념정의",)) + seat_names.seat_all("qa팀", ("qa",)), "--kh-accent"),   # 파랑 #3182f6 · 담당 파일 못 읽으면 옛 이름
    (seat_names.seat_all("총관리 직속 · 창구", ("홈페이지_정리",)), "--kh-cat-violet"),                    # 보라 #8b5cf6
    (tuple(n for n in seat_names.seat_all("개발팀", ("주식페이지_개발", "주식페이지_개발1", "주식페이지_개발2", "주식페이지_개발3")) if n.startswith("주식페이지_")), "--kh-cat-teal"),  # 청록 #0ca678
    (("시황분석",), "--kh-cat-amber"),                          # 호박 #c77700
]
# **이름 색에는 빨강 · 초록 · 노랑을 안 쓴다** (12:5x) — 아래 상태 색과 헷갈리지 않게.
# ⚠️ theme.css 에 그 셋을 피한 색이 넉넉지 않아 청록(③)은 초록과, 호박(④)은 노랑과 가깝다 — 재권님이 보고 정하신다.

# 상태 줄 색 (2026-10-02 12:5x 재권님) — 멈춤 빨강 · 진행 중 초록 · 확인 필요(질문 걸림 · 확인대기) 노랑.
상태색변수 = {"멈춤": "--kh-danger", "진행": "--pj-done", "확인": "--kh-fav"}

def _변수색(이름):
    """theme.css 에서 그 변수의 #색을 읽어 터미널 색 글자로. 못 읽으면 빈 글자."""
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        theme = open(os.path.join(here, "..", "assets", "css", "theme.css"), encoding="utf-8").read()
        for _ in range(5):     # 공용 값 가리킴(var(--이름))은 따라가 푼다 — 구역 값이 공용 값을 가리키게 바뀌어도 색이 안 빔(화면 값 묶음 1)
            v = re.search(r"^\s*" + re.escape(이름) + r"\s*:\s*(?:#([0-9a-fA-F]{6})|var\((--[\w-]+)\))", theme, re.M)
            if not v:
                break
            if v.group(2):
                이름 = v.group(2)
                continue
            h = v.group(1)
            return "\033[38;2;%d;%d;%dm" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception:
        pass
    return ""

_묶음색 = {n: _변수색(var) for names, var in 색묶음 for n in names}
대기색 = _변수색("--kh-accent") or BLUE      # 파랑 #3182f6 (13:4x 재권님)

def 대기깜빡():
    """「답 기다림」 은 **늘** 깜빡인다 — 두 겹으로 건다.
    ① 터미널 깜빡임 `\033[5m` — 재권님 터미널(cmux · ghostty)에서 듣는지는 이쪽에서 못 잰다
    ② 듣지 않아도 보이게 갱신(3초)마다 반전 ↔ 보통을 번갈아 그린다"""
    return "\033[5m" + (REV if int(time.time() // 3) % 2 == 0 else "")

멈춤색 = _변수색(상태색변수["멈춤"]) or GRAY
진행색 = _변수색(상태색변수["진행"]) or GREEN
확인색 = _변수색(상태색변수["확인"]) or YEL

def 이름색(세션이름):
    """묶음 색. 묶음에 없거나 색을 못 읽으면 회색."""
    return _묶음색.get(세션이름) or GRAY

def 라벨(이름):
    """`tools/board-card.py` 와 **같은 규칙**이라야 카드를 찾는다."""
    return 이름.replace("주식페이지_", "")

def 보드():
    """{담당: [카드…]} — 못 읽으면 None(「없다」 와 다르다)."""
    try:
        import urllib.request
        with urllib.request.urlopen(BOARD + "/api/board/doc/projects", timeout=5) as r:
            d = json.load(r)
    except Exception:
        return None
    표 = {}
    for p in (d.get("data") or {}).get("projects") or []:
        for t in p.get("tasks") or []:
            s = t.get("text") or ""
            태그 = re.findall(r"\[([^\]]*)\]", s[:40])
            # 담당은 칸(`who`)이 먼저 · 없으면 제목 둘째 대괄호 (2026-10-03 — 라벨을 칸으로 옮기는 중)
            담당 = (t.get("who") or "").strip() or (태그[1].strip() if len(태그) > 1 else "")
            표.setdefault(라벨(담당), []).append({        # 담당을 긴 이름(주식페이지_개발1)으로 적은 카드도 한 꼴로 — 다섯 갈래 ④
                "제목": re.sub(r"^\s*(\[[^\]]*\]\s*){1,2}", "", s).strip(),
                "열": t.get("column") or "todo",
                "때": t.get("updatedAt") or t.get("createdAt") or 0,
                "메모": t.get("memo") or "",
                "순번": t.get("rank") or 0,
                "오늘": t.get("today") or "",
                "물음때": t.get("askedAt") or "",          # 카드 도구 ASKED_KEY — 열린 물음을 낸 날 · 시각
                "하위": [bool(x.get("done")) for x in (t.get("subs") or [])],
            })
    return 표

# **`doing` 만 보면 안 된다** — 「열은 검수 흐름을 따른다」(2026-10-01) 뒤로
# 커밋한 카드는 훅이 **`review`** 로 옮긴다. 빼면 **커밋하자마자 「카드 없음」** 이 된다.
# `doing` 을 먼저 보여 주고 `review` 는 「검수 대기」 로 붙인다.
도는열 = ("doing", "review")

# 오늘 우선 거르기 — 켜고 끄기는 이 상수 하나(재권님 「가로 해」 12-10 11:4x · 룰북 일하는 방식 「오늘 우선」 현황판 줄)
오늘거르기 = True

def 오늘카드(표):
    """오늘 우선 표가 달린 카드(done 뺌 · 가장 늦게 단 것) — 없으면 None. 칸 이름은 카드 도구 TODAY_KEY 와 같다."""
    on = [c for cs in (표 or {}).values() for c in cs if c.get("오늘") and c["열"] != "done"]
    return max(on, key=lambda c: c["오늘"]) if on else None

def 묻는중(메모):
    """`묻는 중:` 줄 중 마지막. 그 뒤에 `답:` 이 오면 닫힌 것으로 본다."""
    # **줄 앞에 있을 때만 센다** (시각 「HH:MM」 은 건너뛴다) — 「일은 보드에서 시작한다」 가
    # 「메모 줄 **앞에** `묻는 중:`」 이라 정했다. 줄 가운데 낱말로 세면 그 표기를 **설명한 줄**까지
    # 물음으로 잡힌다(2026-10-02 실측 — 「기준은 묻는 중:/답: 과 …」 가 물음이 됐다).
    머리 = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?(묻는 중|답):\s*(.*)$")
    남은 = None
    for 줄 in 메모.split("\n"):
        m = 머리.match(줄)
        if not m:
            continue
        if m.group(1) == "묻는 중":
            남은 = m.group(2).strip()
        elif 남은:
            남은 = None
    return 남은

_커밋대기글 = re.compile(r"커밋\s*(지시)?\s*대기|커밋대기중|커밋할까요")

def _커밋대기(메모):
    """메모 **마지막 줄**이 커밋 지시를 기다린다고 적었나. 앞 줄에 있던 것은 지난 일이다."""
    줄들 = [x for x in (메모 or "").split("\n") if x.strip()]
    return bool(줄들) and bool(_커밋대기글.search(줄들[-1]))

def _대기사정(돌고):
    """doing 카드 중 메모 **마지막 줄**에 「대기」 가 있는 것의 그 줄(시각은 뗀다). 없으면 빈 글자.
    최신 카드부터 본다 — `돌고` 는 최신 먼저로 정렬돼 온다."""
    for c in 돌고:
        줄들 = [x for x in (c["메모"] or "").split("\n") if x.strip()]
        if 줄들 and "대기" in 줄들[-1]:
            return re.sub(r"^\s*\d{1,2}:\d[\dxX]\s+", "", 줄들[-1]).strip()   # 「13:1x」 처럼 끝이 x 인 시각도 뗀다
    return ""

def 표뒤물음(c, 단때):
    """카드의 열린 물음이 오늘 우선 표를 단 뒤(단때 「YYYY-MM-DD HH:MM」)에 낸 것인가 — 카드의 물음때 칸으로 견줌.
    메모 줄은 시각만 들어 날을 못 가른다(전날 늦은 물음이 표 뒤로 읽힘 · qa 재생) — 물음때 칸이 없는 옛 물음은 표 앞으로 봄."""
    return bool(묻는중(c["메모"])) and bool(c.get("물음때")) and bool(단때) and c["물음때"] >= 단때[:16]


def 카드세움(표, 이름):
    """그 세션 카드 가운데 세운 물음이 있나 — 세운 물음을 답 끝 글로 다시 올리지 않게."""
    return any(c.get("세움") for c in (표 or {}).get(라벨(이름), []))


def 물음들(카드):
    """그 세션이 지금 걸어 둔 물음 전부."""
    return [q for q in (묻는중(c["메모"]) for c in 카드) if q]

# ── 바뀐 세션 깜빡이기 (2026-10-02 13:0x 재권님 「중간에 진행이 바뀌면 인지되게 깜빡이게」) ──
# **전 판을 들고 있다가** 상태(멈춤 · 일하는 중 · 질문 걸림 · 검수 대기)나 하는 일 줄이 바뀐 세션의
# 이름 줄을 `깜빡임초` 동안 **갱신마다 반전 ↔ 보통으로 번갈아** 그린다.
# ANSI 5(blink)는 쓰지 않는다 — 재권님 터미널에서 실제로 깜빡이는지 이쪽에서 잴 방법이 없다.
# 반전(7)은 어느 터미널이나 보인다. 처음 그린 판은 견줄 「전 판」 이 없어 안 깜빡인다.
깜빡임초 = 30
REV = "\033[7m"
_전판 = {}       # 세션 이름 → (상태 글, 하는 일 첫 줄, 물음)
_바뀐때 = {}     # 세션 이름 → 바뀐 시각

def _깜빡일까(이름, 표시):
    지금 = time.time()
    if 이름 in _전판 and _전판[이름] != 표시:
        _바뀐때[이름] = 지금
    _전판[이름] = 표시
    t = _바뀐때.get(이름)
    if t is None or 지금 - t >= 깜빡임초:
        return False
    # 갱신(3초)마다 번갈아 — 바뀐 순간부터 센다
    return int((지금 - t) // 3) % 2 == 0

# ── 키로 그 세션 창 가기 (2026-10-14 재권님 「응 해줘」 · 작업우선순위 경유 · 개발1 조사) ──
# 세션 줄 앞에 키를 붙이고, --watch 중 그 키를 누르면 `herdr agent focus <pane_id>` 로 그 창에 간다.
# 키는 줄 순서(위 「순서를 고정한다」)를 따른다. --dry 면 옮기지 않고 판 아래에 부를 명령만 적는다.
키들 = "123456789abcdefghijklmnopqrstuvwxyz"
_키창 = {}          # 키 → (세션 이름, pane_id) — 그릴 때마다 새로 채운다
# 키는 줄 순서대로 작업우선순위부터 1 (2026-11-07 재권님 「현황판 단축키에 작업우선순위부터 1 로해서 다시 지정해줘」 · 작업우선순위 경유).
# 그 전(2026-10-14)에는 「작업우선순위 개념정의 qa 는 번호 없어도 돼」 라 셋을 빼고 홈페이지_정리부터 1 이었다
키없음 = {"엔진_개발"}                # 재권님 「엔진_개발은 없어도 돼」(2026-11-07)
키따로 = {"시황분석1": "0"}           # 재권님 「시황분석1 은 0 으로」(2026-11-07) — 줄 순서 번호와 따로
_알림 = ""          # 판 맨 아래 한 줄 — 방금 누른 키의 결과


def 창가기(키, dry):
    global _알림
    if 키 not in _키창:
        _알림 = ""          # 없는 키 — 앞 키의 알림이 남아 먹은 것처럼 보이지 않게(qa)
        return
    이름, 창 = _키창[키]
    if not 창:
        _알림 = "%s — 창 번호를 못 얻었습니다" % 이름
    elif dry:
        _알림 = "(--dry) → %s 창(%s)" % (이름, 창)          # 좁은 판에서도 이름 · 창 번호가 보이게 짧게
    else:
        r = subprocess.run(["herdr", "agent", "focus", 창], capture_output=True, text=True)
        _알림 = ("%s 창으로 옮김" % 이름) if r.returncode == 0 else ("%s 창으로 못 옮김 — %s" % (이름, (r.stderr or r.stdout).strip()[:60]))


# ── 쉬는 세션은 마지막 답 끝으로 가른다 (2026-10-14 재권님 「멈춤과 일없음의 구별을 정확히 해줘」 · 두 세션 검토) ──
# Stop 훅 tools/hook-confirm-box.py 가 답 끝을 「▶ 확인란」 · 「지금 답하실 것은 없습니다」 둘 중 하나로 강제한다 — 그것이 곧 신호다.
# 셈(마지막 답 읽기 · 확인란 줄 · 「없습니다」)은 그 훅 것을 가져다 쓴다. 기록 자리는 session-addr 의 이름 → 주소 → 그 프로세스의
# <설정 폴더>/sessions/<pid>.json sessionId(뒤로 옮긴 세션도 이어 받은 쪽)로 찾는다. 못 읽으면 None — 카드 셈으로 떨어진다.
def _모듈(이름, 파일):
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        spec = importlib.util.spec_from_file_location(이름, os.path.join(here, 파일))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None

_기록자리 = {"때": 0, "표": {}}


def _기록들():
    """{세션 이름: 기록 파일} — 30초마다 다시 센다(프로세스 셈이 가볍지 않다)."""
    if time.time() - _기록자리["때"] < 30:
        return _기록자리["표"]
    표 = {}
    sa = _모듈("session_addr", "session-addr.py")
    rows = (sa.table() if sa else None) or []
    for name, addr, _cwd, _sid in rows:
        pid = addr.rsplit("/", 1)[-1].replace(".sock", "")
        sid = (sa.session_meta(pid).get("sessionId") or "") if sa else ""   # 세션 폴더 후보는 session-addr 한 곳(새 계정 ~/.claude-2 포함)
        if not sid:
            continue
        import glob
        got = glob.glob(os.path.expanduser("~/.claude/projects/*/%s.jsonl" % sid)) if sid else []
        if got:
            표[name] = got[0]
    _기록자리.update(때=time.time(), 표=표)
    return 표


def 마지막답(이름):
    """(갈래, 시각 HH:MM) — 갈래는 box(▶ 확인란) · none(「지금 답하실 것은 없습니다」) · other(둘 다 아님 · 끊김). 못 읽으면 None."""
    path = _기록들().get(이름)
    cb = _모듈("hook_confirm_box", "hook-confirm-box.py")
    if not path or not cb:
        return None
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - (1 << 20)))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("isSidechain") or r.get("isMeta") or r.get("isCompactSummary"):
            continue                            # 문맥 압축 요약 · 시스템이 넣은 줄은 「받은 말」 이 아니다
        m = r.get("message") or {}
        if r.get("type") == "user":
            c = m.get("content")
            글 = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") == "text")
            앞 = 글.lstrip()
            # <task-notification> · <local-command…> · <bash-…> · /clear 는 사람 말이 아니다. 붙여넣기 · 사람이 부른 /스킬은 사람 말이다(qa)
            사람 = bool(앞) and (not 앞.startswith("<") or 앞.startswith("<pasted_content")
                                or (앞.startswith("<command-name>") and "/clear" not in 앞[:40]))
            if 사람 and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in (c if isinstance(c, list) else [])):
                return ("other", "")            # 마지막 답 뒤에 받은 말이 있는데 답이 없다 — 끊김
            continue
        if r.get("type") != "assistant" or r.get("isApiErrorMessage") or m.get("model") == "<synthetic>":
            continue
        t = "\n".join(b.get("text", "") for b in m.get("content") or [] if isinstance(b, dict) and b.get("type") == "text")
        if not t.strip():
            continue
        때 = ""
        try:
            때 = time.strftime("%H:%M", time.localtime(time.mktime(time.strptime(r["timestamp"][:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone))
        except Exception:
            pass
        끝 = "\n".join(t.strip().splitlines()[-6:])
        if cb.box_lines(끝):
            return ("box", 때, cb.box_lines(끝)[-1].replace(cb.ARROW, "", 1).strip())
        # 줄로 감싼 「답 기다림(HH:MM …) — <물음>」 — 물음은 살아 있다 · 맨 위 「재권님이 하실 것」 에 넣고 세션 줄도 「답 기다림」
        # (2026-12-08 재권님 「가」 · 작업우선순위 창 — 09:26 「원래대로」 되돌림 뒤 그 끝줄 세션 물음이 숨던 구멍)
        h = cb.HELD_RE.search(끝)
        if h:
            return ("held", 때, 끝[h.start():].split("\n", 1)[0].strip())
        if cb.NONE_RE.search(끝):
            return ("none", 때)
        return ("other", 때)
    return ("clear", "")                        # 기록은 읽었는데 답이 없다 — /clear 직후 · 새로 연 세션(멈춤이 아니다 · qa)


_뒤에 = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?뒤에 진행:\s*(.+)$")


def 뒤에진행(카드):
    """todo 카드 메모의 마지막 「뒤에 진행:」 — 무엇을 기다리는지. 없으면 빈 글자."""
    for c in 카드:
        for 줄 in reversed((c["메모"] or "").split("\n")):
            m = _뒤에.match(줄)
            if m:
                return m.group(1).strip()
    return ""


def 부하단():
    """맥미니 부하 단 · 까닭(tools/load_gate.py 한 곳) · 못 읽으면 None — 넘음 · 주의일 때만 맨 위에 보인다."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import load_gate
        k, _, why = load_gate.state()
        return k, why
    except Exception as e:
        print("부하 셈 못 읽음 %s" % type(e).__name__, file=sys.stderr)
        return None


def 말씀대기():
    """보드 장부에 아직 못 넣은 재권님 말씀 — (줄 수, 가장 이른 「MM-DD HH:MM」, 깨진 줄 수) · 못 읽으면 None.
    방금 1분 안에 들어온 줄은 넣는 훅이 아직 도는 중일 수 있어 안 센다(말씀 넣기 훅은 먼저 대기에 적고 넣은 뒤 지움).
    파일은 여기서 직접 읽는다 — 훅의 읽기는 못 읽음을 빈 목록으로 삼키고 기록 파일에 쓴다."""
    import glob as _glob
    m = _모듈("hook_say_ledger", "hook-say-ledger.py")
    if m is None:
        return None
    try:
        p = m.pending_path()
    except Exception:
        return None
    줄들, 깨짐 = [], 0
    for f in [p] + _glob.glob(p + ".taking.*"):
        try:
            글 = open(f, encoding="utf-8").read()
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError):
            return None
        for l in 글.splitlines():
            if not l.strip():
                continue
            try:
                r = json.loads(l)
            except ValueError:
                r = None
            if isinstance(r, dict):
                줄들.append(r)
            else:
                깨짐 += 1
    t = time.time()
    방금 = {time.strftime("%m-%d %H:%M", time.localtime(t - d)) for d in (0, 60)}
    이달 = time.strftime("%m")

    def 차례(at):                       # 해를 넘긴 줄(지금 달보다 뒤 달)은 지난해라 앞에
        return ("0" if at[:2] > 이달 else "1") + at
    묵은 = sorted((str(r.get("at") or "?") for r in 줄들 if str(r.get("at")) not in 방금), key=차례)
    return len(묵은), (묵은[0] if 묵은 else ""), 깨짐


def 그리기():
    W = 칸폭()
    표 = 보드()
    세션 = 세션들()
    줄 = "─" * W
    쓸 = []

    def 적기(s=""):
        쓸.append(s)

    적기(BOLD + pad(" 세션 현황판", W - 9) + OFF + DIM + time.strftime("%H:%M:%S") + OFF)
    적기(DIM + 줄 + OFF)
    대기 = 말씀대기()
    if 대기 is None:
        적기(YEL + " ⚠ 말씀 장부 대기 — 못 읽음(「없다」 가 아니라 「못 봤다」)" + OFF)
    elif 대기[0] or 대기[2]:
        적기(YEL + BOLD + " ⚠ 말씀 장부 대기 %d" % 대기[0] + OFF + YEL
             + (" — 보드에 못 적은 말씀 · 가장 이른 %s · 다음 훅이 넣음" % 대기[1] if 대기[0] else "")
             + (" · 깨진 줄 %d(훅이 건너뜀 — 대기 파일을 보십시오)" % 대기[2] if 대기[2] else "") + OFF)

    부하 = 부하단()
    if 부하 is None:
        적기(DIM + " 맥미니 부하 — 못 읽음(부하 셈 도구)" + OFF)
    elif 부하[0] == "못 잼":
        적기(DIM + " 맥미니 부하 — 못 잼 · " + 부하[1] + OFF)
    elif 부하[0] in ("넘음", "주의"):
        적기(YEL + BOLD + " ⚠ 맥미니 부하 %s" % 부하[0] + OFF + DIM + " — " + 부하[1] + OFF)

    # ── 맨 위 「재권님이 하실 것」 — 몇 개 걸려 있는지 한눈에 보이는 자리 ──
    물음 = []
    # **물음이 살았는지는 그 세션의 마지막 답 끝이 정한다** (2026-10-15 재권님 「내가 답할게 없는데 또 답기다림 이라고 나와」).
    # 카드의 `묻는 중:` 줄은 `--answer` 를 안 붙이면 영영 열려 있다 — 답은 그 창에서 받고 카드를 안 닫은 것이 그날 둘이었다(개발2).
    # 묻는 답은 Stop 훅(`hook-confirm-box.py`)이 ▶ 확인란으로 끝내게 하므로, 마지막 답이 「지금 답하실 것은 없습니다」(none) ·
    # /clear(clear) 로 끝났으면 카드에 남은 물음은 **안 닫힌 물음**이다 — 재권님이 하실 것으로 세지 않는다. 못 읽으면(None) 옛 셈 그대로
    끝들 = {x["이름"]: 마지막답(x["이름"]) for x in 세션}
    def 묵은(이름):
        e = 끝들.get(이름)
        return bool(e) and e[0] in ("none", "clear")
    오늘 = 오늘카드(표) if 오늘거르기 else None
    세운 = 0
    if 오늘 is not None:
        # 오늘 우선 표를 달기 전에 걸려 있던 물음만 세워 둔다 — 그 뒤 새로 낸 물음은 응답 대기로 보임(룰북 일하는 방식 「오늘 우선」 2번 · 현황판 줄)
        # 세움은 표를 단 그날만 — 날을 넘기면 세운 물음이 다시 올라간다(구멍 목록 4번 · 카드 도구 세움기한() 과 같은 셈)
        기한안 = str(오늘["오늘"] or "")[:10] == time.strftime("%Y-%m-%d")
        for cs in 표.values():
            for c in cs:
                if 기한안 and c is not 오늘 and c["열"] in 도는열 + ("todo",) and 묻는중(c["메모"]) and not 표뒤물음(c, 오늘["오늘"]):
                    c["세움"] = True
                    세운 += 1
        끝 = sum(오늘["하위"])
        적기(진행색 + BOLD + " ◆ 오늘 우선  " + OFF + 접기(오늘["제목"], W - 14, 최대=1)[0])
        적기(DIM + "   하위 %d 중 끝 %d" % (len(오늘["하위"]), 끝) + (" · 세운 물음 %d — 「%s」 동안" % (세운, 오늘["제목"][:16]) if 세운 else "")
             + ("" if 기한안 else " · 표를 단 날(%s)이 지나 세움 풀림 — 거둘지 작업우선순위" % str(오늘["오늘"])[:10]) + OFF)
        적기(DIM + 줄 + OFF)
    if 표 is not None:
        for s in 세션:
            # 물음은 todo 카드에서도 센다 — 착수 승인을 묻는 카드는 룰상 todo 다(2026-10-14 작업우선순위 실측 · 「업무 흐름」)
            카드 = [c for c in 표.get(라벨(s["이름"]), []) if c["열"] in 도는열 + ("todo",) and not c.get("세움")]
            qs = 물음들(카드)
            e = 끝들.get(s["이름"])
            if not qs and not 카드세움(표, s["이름"]) and e and e[0] in ("box", "held") and len(e) > 2 and e[2]:
                qs = [e[2]]                     # 카드 없이 창에서만 낸 물음 — 답 끝 글 그대로(다섯 갈래 ③)
            if qs and not 묵은(s["이름"]):
                물음.append((s["이름"], qs))
    if 표 is None:
        적기(YEL + " ▶ 보드를 못 읽었습니다 — " + BOARD + OFF)
        적기(DIM + "   「없다」 가 아니라 「못 봤다」 입니다" + OFF)
    elif 물음:
        적기(확인색 + BOLD + " ▶ 재권님이 하실 것  " + str(sum(len(q) for _, q in 물음)) + OFF)
        for 누구, 무엇들 in 물음:
            적기("   " + 확인색 + 누구 + OFF)
            for 무엇 in 무엇들:
                # **여기서는 네 줄까지 둔다** — 재권님이 하실 일이 적힌 자리라
                # 뒷말이 없어지면 안 된다. 아래 세션 블록은 훑어보는 자리라 두 줄이다.
                조각 = 접기(무엇, W - 7, 최대=4)
                적기("     · " + 조각[0])
                for 더 in 조각[1:]:
                    적기("       " + 더)
    else:
        적기(DIM + " ▶ 재권님이 하실 것  없음" + OFF)
    적기(DIM + 줄 + OFF)

    # ── 세션마다 세로 블록 ──
    _키창.clear()
    번 = 0
    for s in 세션:
        키 = ""
        if s["이름"] in 키따로:
            키 = 키따로[s["이름"]]
            _키창[키] = (s["이름"], s.get("창"))
        elif s["이름"] not in 키없음 and 번 < len(키들):
            키 = 키들[번]; 번 += 1
            _키창[키] = (s["이름"], s.get("창"))
        # **`doing` 을 먼저, 그 안에서 최신 먼저.**
        # 파이썬 `sorted` 는 안정 정렬이라 **두 번 나눠 거는 것이 맞다** —
        # 뒤에 건 기준이 1차, 앞서 건 기준이 그 안의 2차로 남는다.
        # ⚠️ **`doing` 과 `review` 를 섞어 「외 N개」 로 묶으면 검수 대기가 묻힌다.**
        # 2026-10-01 실측 — 카드 하나를 review 로 옮겨도 **판이 한 글자도 안 바뀌었다**
        # (doing 이 둘 더 있어 맨 위가 그대로였다). **가르지 못하는 값이었다.**
        # 그래서 **따로 센다** — 하는 일은 `doing` 만, 검수 대기는 제 줄을 갖는다.
        전부 = (표 or {}).get(라벨(s["이름"]), [])
        목록 = [c for c in 전부 if c["열"] in 도는열]
        돌고 = sorted([c for c in 목록 if c["열"] == "doing"],
                      key=lambda c: str(c["때"]), reverse=True)
        검수 = [c for c in 목록 if c["열"] == "review"]
        카드 = 돌고 + 검수
        qs = 물음들([c for c in 카드 + [c for c in 전부 if c["열"] == "todo"] if not c.get("세움")])   # todo 의 착수 물음도(위와 같은 까닭)
        q = qs[0] if qs else None

        # 상태 다섯 — 룰 「현황 보고는 표로만 한다」 의 상태에 맞춘다 (2026-10-02 13:1x 재권님
        # 「멈춤과 응답대기는 달라야 할 것 같다」). Herdr 상태 + 보드 카드 메모로 센다.
        #     일하는 중   Herdr working                                   초록
        #     답 기다림    idle · 카드에 답 없는 「묻는 중:」 줄            파랑 · 늘 깜빡임 (확인대기중)
        #     커밋대기     idle · doing 카드 메모 마지막 줄이 커밋 지시 대기  노랑
        #     세션 기다림  idle · doing 카드 메모 마지막 줄에 「대기」 — 사정을 붙인다  흐린 회색
        #     일 없음      idle · 담당 doing 카드가 없다                    회색   (지시대기중)
        # 이름에 「대기」 를 겹쳐 쓰지 않는다 (2026-10-02 13:5x 재권님 「색이 달르고 이름도 다르게」)
        #     멈춤         idle · doing 은 있는데 묻는 것도 커밋대기도 없다  빨강   ← 왜 서 있는지 모르는 자리
        # 표기는 「일은 보드에서 시작한다」 의 `묻는 중:` · `답:` 이다. 낱말이 다르면 못 가르고 「멈춤」 이 된다.
        쉼 = False
        if s["상태"] == "working":
            글, 색 = "일하는 중", 진행색
        elif q and not 묵은(s["이름"]):
            글, 색 = "답 기다림", 대기색 + 대기깜빡()   # 13:5x 재권님 「가」 — 파랑 깜빡임은 이쪽
        elif any(_커밋대기(c["메모"]) for c in 돌고):
            글, 색 = "커밋대기", 확인색
        elif _대기사정(돌고):
            # 여섯째 갈래 「대기」 (2026-10-02 13:3x 재권님 「응 넣어줘」) — 사정이 적힌 기다림. 회색.
            # 낱말 위치는 세션마다 갈려 있어(「대기:」 로 시작 · 「… 재검 대기」 로 끝) 어디 있든 잡는다.
            # 13:4x 재권님 「대기는 파란색으로 해주고 깜빡이고 있게」 — 파랑 · 계속 깜빡임(아래 대기깜빡)
            # 13:5x 재권님 — 이름 「세션 기다림」 · 흐린 회색 · 안 깜빡임
            글, 색 = "세션 기다림 · " + _대기사정(돌고), DIM + GRAY
        else:
            # 쉬는 세션 — 마지막 답 끝으로 가른다(2026-10-14). 못 읽으면 None 이라 옛 셈(doing 있으면 멈춤)으로 떨어진다
            끝 = 끝들.get(s["이름"])
            다음들0 = [c for c in 전부 if c["열"] == "todo"]
            뒤 = 뒤에진행(다음들0)
            if 끝 and 끝[0] in ("box", "held"):    # 줄로 감싼 「답 기다림(…)」 끝줄도 응답 대기 — 다섯 갈래 ②
                글, 색 = "답 기다림" + (" · " + 끝[1] if 끝[1] else ""), 대기색   # 시각 — 다른 창에서 답하신 뒤 낡은 ▶ 가 보이게(창구)
            elif (끝 and 끝[0] == "other") or (끝 is None and 돌고):
                글, 색 = "멈춤", 멈춤색
            elif 뒤:
                글, 색 = "진행 예정 — " + 뒤 + " 뒤", DIM + GRAY       # 재권님 「어떤 일 후에 진행 예정」 · 세션 기다림과 같은 흐린 회색
            elif 끝 and 끝[0] == "clear":
                글, 색 = "일 없음 · 새로 시작", GRAY
                쉼 = True
            else:
                글, 색 = "일 없음", GRAY
                쉼 = True

        # **쉬는 세션은 doing 카드 제목 줄을 안 그린다** (2026-10-15 재권님 「없어도 돼」 · 「응 해줘」) — 일을 끝내고
        # 「없습니다」 로 쉬는데 닫지 않은 카드 제목이 세션 줄 아래 남아 **끝난 일이 하는 일로 보였다.** 몇 장 열렸는지는
        # 상태 글의 「카드 열림 N」 이 말한다. 검수 대기(review)는 그대로 보인다 — 쉬는 동안 기다리는 것이 그것이다
        # **2026-11-11 넓힘 — 쉬는 세션은 이름 줄 하나만** (재권님 「지금 하는일이 없으면 현황판에 아무것도 안나와야」 · 「응」) —
        # 검수 대기 카드 제목 · 「다음 ·」 할 일 · 「안 닫힌 물음」 · 「카드 열림 N」 까지 뺀다. 시황분석1 「일 없음」 아래에 review 카드 제목이 남아 있었다
        if 쉼:
            돌고 = []
            검수 = []
            q = ""

        앞 = 돌고 or 검수
        표시 = (글, 앞[0]["제목"] if (돌고 or 검수) else "", q or "")
        반전 = REV if _깜빡일까(s["이름"], 표시) else ""
        # ① 상태는 이름 옆에 (2026-10-02 13:1x 재권님) — 상태 줄은 따로 안 둔다
        # 깜빡일 때는 이름과 상태 글 둘 다 반전 — 사이에서 색을 끊으므로 반전을 다시 건다
        적기((DIM + 키 + " " + OFF if 키 else "  ") + BOLD + 반전 + 이름색(s["이름"]) + s["이름"] + OFF + 반전 + "  " + 색 + 글 + OFF)
        if 앞:
            더 = (" (외 %d개)" % (len(앞) - 1)) if len(앞) > 1 else ""
            조각 = 접기_꼬리(앞[0]["제목"], 더, W - 4)
            적기("  - " + (GREEN if not 돌고 else "") + 조각[0] + (OFF if not 돌고 else ""))
            for 더줄 in 조각[1:]:
                적기("    " + 더줄)
        elif 표 is not None and not 쉼:
            # ⚠️ **두 가지 「없다」 를 가른다.** 섞으면 신호가 죽는다 —
            # 「일은 보드에서 시작한다」 가 잡으려는 것은 **앞엣것**이다.
            #     카드가 아예 없다      → 아직 안 만들었다. **신호다**
            #     있는데 다 끝났다      → 정상이다
            적기("  - " + DIM + ("보드에 카드 없음" if not 전부
                                 else "들고 있는 것 없음") + OFF)
        # **검수 대기는 제 줄을 갖는다** — 「외 N개」 에 묻히면 안 보인다
        if 검수 and 돌고:
            적기("  - " + GREEN + "검수 대기 %d건" % len(검수) + OFF)
        if q:
            더q = (" (외 %d개)" % (len(qs) - 1)) if len(qs) > 1 else ""
            if 묵은(s["이름"]):
                # 안 닫힌 물음 — 그 세션이 `--answer` 로 닫을 자리. 흐리게 한 줄만(재권님이 하실 것이 아니다)
                조각 = 접기_꼬리("안 닫힌 물음 · " + q, 더q, W - 4)
                적기("  - " + DIM + 조각[0] + OFF)
            else:
                조각 = 접기_꼬리("확인대기 · " + q, 더q, W - 4)
                적기("  - " + 확인색 + BOLD + 조각[0] + OFF)
                for 더줄 in 조각[1:]:
                    적기("    " + 확인색 + 더줄 + OFF)
        # ② 그다음 업무 — 그 담당의 todo 카드를 **보드 순서 그대로** (2026-10-02 13:1x 재권님).
        # 하는 일(doing)과 갈리게 「다음 ·」 머리말. 두 줄까지, 넘으면 「외 N개」.
        다음들 = [] if 쉼 else [c for c in 전부 if c["열"] == "todo"]   # 쉬는 세션은 「다음 ·」 도 안 그린다(2026-11-11 위)
        # 재권님이 정한 순번(`rank` · 2026-10-03)이 있으면 그 차례가 먼저 — 없는 것은 보드 순서 그대로 뒤에
        다음들 = sorted(다음들, key=lambda c: (0, c["순번"]) if c["순번"] else (1, 0))
        for i, c in enumerate(다음들[:2]):
            꼬리 = (" (외 %d개)" % (len(다음들) - 2)) if (i == 1 and len(다음들) > 2) else ""
            머리 = "다음 · " if i == 0 else "       "
            줄들 = [x for x in (c["메모"] or "").split("\n") if x.strip()]
            if 줄들 and "홀딩" in 줄들[-1]:
                꼬리 = " (홀딩)" + 꼬리                 # 미뤄 두신 것 — 당장 할 일로 안 읽히게(2026-10-14)
            조각 = 접기_꼬리(c["제목"], 꼬리, W - 4 - w(머리), 최대=1)
            적기("  " + DIM + 머리 + OFF + 조각[0])
        # 세션 사이 가름줄 (2026-10-02 · 재권님 「세션별로 줄도 그어서 인지가 잘 되게」)
        적기(DIM + 줄 + OFF)

    for 조각 in 접기("상태 herdr · 하는 일과 확인대기 8765 보드 카드 · 이름 앞 키를 누르면 그 세션 창으로", W - 2, 최대=3):
        적기(DIM + " " + 조각 + OFF)
    if _알림:
        적기(YEL + " " + _알림 + OFF)
    return "\n".join(자르기(x, W) for x in 쓸)

_ANSI = re.compile(r"\033\[[0-9;?]*[A-Za-z]")

def 자르기(줄, n):
    """보이는 폭이 n 을 넘으면 「…」 로 끊는다. 색 글자(ANSI)는 폭으로 안 센다.
    **접혀 다음 줄로 넘어가면 갱신 때 그 자리가 안 지워져 글이 겹친다** — 그래서 넘기지 않는다."""
    if w(_ANSI.sub("", 줄)) <= n:
        return 줄
    out, 폭, i = "", 0, 0
    while i < len(줄):
        m = _ANSI.match(줄, i)
        if m:
            out += m.group(0); i = m.end(); continue
        c = 줄[i]
        if 폭 + w(c) > n - w("…"):     # 「…」 자리를 그 폭만큼 남긴다
            break
        out += c; 폭 += w(c); i += 1
    return out + "…" + OFF

def _온전(경로):
    """다시 뜰 파일이 비어 있지 않고 문법이 맞나 — 고쳐 쓰는 도중의 파일로 다시 뜨지 않게."""
    try:
        with open(경로, encoding="utf-8") as f:
            글 = f.read()
        if len(글) < 1000 or "def main" not in 글:
            return False
        compile(글, 경로, "exec")
        return True
    except (OSError, SyntaxError, ValueError):
        return False


def main():
    보기 = "--watch" in sys.argv
    if not 보기:
        print(그리기()); return
    키받기 = False
    try:
        sys.stdout.write("\033[?25l")                 # 커서 감추기
        나 = os.path.abspath(__file__)
        처음 = os.path.getmtime(나)
        dry = "--dry" in sys.argv
        키받기 = sys.stdin.isatty()
        if 키받기:
            import select, termios, tty
            옛단말 = termios.tcgetattr(sys.stdin)
            tty.setcbreak(sys.stdin.fileno())        # 줄 끝을 안 기다리고 한 글자씩 · 끝날 때 되돌린다
        while True:
            # **지우고 그리지 않는다** — 깜빡인다. 홈으로 보내고 덮어쓴 뒤 아래를 지운다.
            # 줄 끝마다 `\033[K` — 앞 갱신이 더 길었으면 그 꼬리가 남아 겹쳐 보인다
            # **창 높이를 넘겨 그리지 않는다** (2026-11-18 재권님 「현황판 단축키 누르면 … 이화면저화면 왔다갔다」 → 「응그래」) —
            # 판(108줄)이 창(97줄)보다 길어 3초마다 화면이 밀려 위 · 아래가 번갈아 보였다(그 창 스크롤 기록 19,010줄).
            # 넘치는 아래 줄은 한 줄로 접는다 · 방금 누른 키의 알림(맨 끝 줄)은 남긴다 · 마지막 줄 뒤에 줄바꿈을 안 써 밀리지 않게
            줄들 = 그리기().split("\n")
            try:
                높이 = os.get_terminal_size(sys.stdout.fileno()).lines
            except OSError:
                높이 = 0
            if 높이 > 2 and len(줄들) > 높이:
                끝 = [줄들[-1]] if _알림 else []
                남 = 높이 - 1 - len(끝)
                줄들 = 줄들[:남] + [DIM + " … 아래 %d줄 더 — 창을 키우시면 보입니다" % (len(줄들) - 남 - len(끝)) + OFF] + 끝
            판 = "\033[K\n".join(줄들)
            sys.stdout.write("\033[H" + 판 + "\033[K\033[J")
            sys.stdout.flush()
            if 키받기:
                r, _, _ = select.select([sys.stdin], [], [], 3)
                if r:
                    창가기(sys.stdin.read(1).lower(), dry)
            else:
                time.sleep(3)
            # **이 파일이 바뀌면 스스로 다시 뜬다** (2026-10-02) — 고칠 때마다 창을 다시 띄우지 않게
            # 다시 뜨기 전에 새 파일이 온전한지 본다 (2026-12-08 재권님 「현황판에 번호 쓰면 kjc@macmini KJCStudio % 여기에 써지는데 이거 고쳐」) —
            # 파일을 고쳐 쓰는 도중(비운 뒤 채우기 전)에 다시 뜨면 빈 코드로 떠 곧바로 끝나 창이 셸로 떨어졌다(개념정의 재현 09:5x).
            # 바뀐 시각이 한 바퀴(3초) 그대로이고 · 비어 있지 않고 · 문법이 맞을 때만 다시 뜬다. 아니면 옛 코드로 계속 돈다
            try:
                지금 = os.path.getmtime(나)
                if 지금 != 처음 and 지금 == globals().get("_본시각") and _온전(나):
                    sys.stdout.write("\033[?25h")
                    sys.stdout.flush()
                    if 키받기:
                        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, 옛단말)
                    os.execv(sys.executable, [sys.executable] + sys.argv)
                globals()["_본시각"] = 지금
            except OSError:
                pass
    except KeyboardInterrupt:
        pass
    finally:
        try:
            if 키받기:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, 옛단말)
        except Exception:
            pass
        sys.stdout.write("\033[?25h\n")               # 커서 되돌리기

main()
