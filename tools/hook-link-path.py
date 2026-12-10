# -*- coding: utf-8 -*-
# 우리말 이름: 주소 꼴 훅 — 룰 문서 「총칙」 표 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳 · 2026-12-07)
"""확인란에 그림 · 화면 파일 경로를 드리면 턴 끝에서 잡는다 — Stop 훅 (2026-10-06 지시).

재권님 말씀 — 「주소 클릭하면 herdr 에서 보여지는데 크롬으로 열리도록 해달라했잖아.
룰체크하고 이 룰 개념정의한테 전달해서 훅 만들어 달라해」(16:2x · 시황분석 창). 확인란에
`/private/tmp/…/insight-mock-1612.png` 를 드렸더니 Herdr 가 자기 뷰어로 열었다. Herdr 는
파일 경로를 자기 뷰어로 열고 `http` 주소만 크롬으로 넘긴다.

룰은 CLAUDE.md 「재권님이 확인하실 것은 맨 아래에 둔다」 의 「그림 · 화면은 http 주소로 드린다」.

무엇을 세나 — 마지막 답의 **확인란 줄(`▶` 로 시작)** 만. 본문은 안 센다 — 재권님이 손으로
돌리실 `.command` 처럼 전체 경로를 드려야 하는 정상 안내가 본문에 있다(창구 검토).
  걸리는 것 — `/` · `~` · `file://` 로 시작하고 끝이 그림 · 화면 확장자(png · jpg · gif · webp · svg · html)인 경로.
  안 걸리는 것 — `http(s)://` 주소 안의 경로 · `.command` · `.md` 같은 그 밖 확장자 · 본문.

외부접속일 때는 `localhost` 주소가 안 열려 파일을 보낸다(SendUserFile). 그때 「보냈습니다: <경로>」
를 확인란에 넣으면 걸린다 — 그 줄은 본문에 둔다.

둘째 — 확인란 줄의 `holdings/stock.html` 은 알리기만 한다(2026-10-07 · 「홀딩스 작업은 홈 첫 화면으로 보여 드린다」).

셋째 — 주소 바로 뒤에 붙은 글자(2026-11-06 재권님 「…market.html로 이렇게 주면 링크열때 에러나잖아」 · 「주소는 백틱으로 감싼다」 아래 줄).
  확인란 줄 — 백틱으로 감싼 http 주소의 닫는 백틱 바로 뒤가 띄어쓰기 · 줄 끝이 아니면 막는다(괄호 · 마침표 · 쉼표도 · 누르면 그 글자까지 주소로 잡힌다).
  본문 줄 — 같은 꼴을 알리기만. 긴 한글 주소(한글 GLUE_HANGUL 자 넘게)는 줄이 꺾여 앞부분만 눌릴 수 있어 알리기만.
  안 세는 것 — 코드블록 안 · 「 」 인용 안.

넷째 — 백틱 없는 맨 주소(본문 줄 · 2026-12-09 재권님 「링크가 파란색으로 안보여지고」 · 작업우선순위 잼). 확인란 ▶ 줄은
  hook-confirm-box 의 「백틱 없는 http」 가 보고, 본문 줄은 두 훅이 서로 미뤄 어느 쪽에도 안 걸렸다 — 이 훅이 본문 줄을 알리기만.
  초안 검사(answer-check.py)도 같은 함수(bare)를 불러 내기 전에 잡는다.
  2026-12-09 재권님 「고친뒤에 나가게」 — 이 갈래만 기본 막기(KJC_LINK_BARE=block · qa 재생 사흘 1,377 글 헛걸림 0). 같은 턴 두 번은 안 막는다.

걸리면 턴을 끝내지 않고(decision: block) 「http 주소로 다시」 를 돌려준다. 같은 턴에 두 번 막지 않는다
(`stop_hook_active`). `KJC_LINK_HOOK=block|look|off` — 기본은 알리기만.
"""
import json
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook_guard  # noqa: E402 — 엄격 스위치 · 파일 다시 읽기(훅 고장 감싸개)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
try:
    import hook_retry as _retry          # 막는 글 끝 한 줄(12-01 · 「재권님께 여쭙는 글은 읽기 쉽게」 6번)
except Exception:
    _retry = None

MODE = os.environ.get("KJC_LINK_HOOK", "look")
# 본문 맨 주소 갈래만 따로 — 기본 막기(2026-12-09 재권님 「고친뒤에 나가게」 · qa 재생 헛걸림 0) · off 면 알리기만
BARE_MODE = os.environ.get("KJC_LINK_BARE", "block")
CONFIRM = re.compile(r"^\s*(?:[-*>]\s*)?(?:\*\*)?▶")    # 확인란 줄 — 목록 · 인용 · 굵게 꼴도
# 앞이 글자 · 콜론 · 슬래시 · 점이면 주소 안의 경로다(http://localhost:8771/temp/x.png 의 /temp/x.png) — 안 센다
PATH = re.compile(r"(?<![\w:/.])(?:file://)?(?:~|/)[^\s`'\"()<>]*?\.(?:png|jpe?g|gif|webp|svg|html?)\b", re.I)


def find(text):
    hits = []
    for line in (text or "").splitlines():
        if CONFIRM.match(line):
            hits += PATH.findall(line)
    return hits


def last_text(path):
    """입력에 마지막 답이 없을 때만 기록 파일 끝에서 찾는다."""
    hook_guard.need_file(path)
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (1 << 20)))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        t = [b.get("text", "") for b in (r.get("message") or {}).get("content") or []
             if isinstance(b, dict) and b.get("type") == "text"]
        if any(x.strip() for x in t):
            return "\n".join(t)
    return ""


# 찍은 그림 원본 — 확인란 ▶ 줄에 temp/….png 주소가 있고, 그 그림 옆에 같은 이름의 -보기.html 이 디스크에 있으면 알린다
# (2026-10-14 「찍은 그림은 창에 맞춰 한눈에 보이게 드린다」). 보기 페이지가 없는 그림(shot 밖)은 안 센다. 「확대해서」 줄은 안 센다
TEMP_PNG = re.compile(r"/temp/([^\s`'\"()<>?#]+?\.png)", re.I)
TEMP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "temp")


def raw_pngs(text):
    from urllib.parse import unquote
    out = []
    for l in (text or "").splitlines():
        if not CONFIRM.match(l) or "확대해서" in l:
            continue
        for m in TEMP_PNG.findall(l):
            name = unquote(m)
            stem = os.path.splitext(os.path.basename(name))[0]
            if os.path.exists(os.path.join(TEMP_DIR, os.path.dirname(name), stem + "-보기.html")):
                out.append(name)
    return out


TEMP_VIEW = re.compile(r"/temp/([^\s`'\"()<>?#]+?-%EB%B3%B4%EA%B8%B0\.html|[^\s`'\"()<>?#]+?-보기\.html)", re.I)
SHOT_URL = re.compile(r'<meta name="kjc-shot-url" content="([^"]*)"')


def stock_views(text):
    """확인란 줄의 보기 페이지 중 종목 화면(holdings/stock.html)을 찍은 것 — shot.py 가 남긴 kjc-shot-url 로 가른다 (2026-11-06)."""
    from urllib.parse import unquote
    out = []
    for l in (text or "").splitlines():
        if not CONFIRM.match(l):
            continue
        for m in TEMP_VIEW.findall(l):
            name = unquote(m)
            try:
                head = open(os.path.join(TEMP_DIR, name), encoding="utf-8").read(2000)
            except Exception:
                continue
            u = SHOT_URL.search(head)
            if u and "holdings/stock.html" in u.group(1):
                out.append(name)
    return out


GLUED = re.compile(r"`(https?://[^`\s]+)`(?=[^\s])")
# 확인란 줄은 닫는 백틱 뒤에 무엇이든 붙으면 막는다 — 괄호 · 마침표 · 쉼표도(11-06 재권님 「나 처럼 링크주면 에러난다고 몇번을 말하지?」 ·
# 열리는지 꼴마다 가리지 않는다 · 한 칸 띄우면 끝이라 싸다)
TICK_URL = re.compile(r"`(https?://[^`\s]+)`")
GLUE_HANGUL = 20                # 주소 안 한글이 이만큼 넘으면 줄이 꺾여 앞부분만 눌릴 수 있다(10-14 「긴 한글 주소는 403」)


BARE = re.compile(r"(?<![`\w/])https?://[^\s`<>」)]+")


def bare(text):
    """본문 줄에서 백틱 없이 놓인 http 주소 — 코드블록 · 「 」 인용 · ▶ 줄은 뺀다 · 마크다운 링크 [..](..) 도 센다(여기서는 안 파랗다 · 09-22 견줌)."""
    out, fence = [], False
    for l in (text or "").splitlines():
        if l.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence or CONFIRM.match(l) or l.startswith("    ") or l.startswith("\t"):
            continue                    # 네 칸 들여쓴 줄은 코드 덩어리라 원래 안 눌린다(한국어 훅과 같은 셈 · qa 재생 12-09)
        line = re.sub(r"「[^」]*」", "", l)
        line = re.sub(r"`[^`]*`", "", line)
        out += BARE.findall(line)
    return out


PIC_URL = re.compile(r"https?://[^\s`]*/temp/[^\s`]+?(?:-보기\.html|-%EB%B3%B4%EA%B8%B0\.html|\.png)", re.I)


BOTH_PAGE = re.compile(r"-두폭\.html|-%EB%91%90%ED%8F%AD\.html", re.I)   # 옛 두 폭 한 페이지 꼴 — 12-10 15:2x 부터 한 페이지에 안 넣음(주소 둘)
MOBILE_TAG = "-모바일"   # 모바일 그림 이름 꼬리 — 찍기 도구 MOBILE_TAG 와 같은 기준(데스크탑 짝은 이 꼬리를 뗀 이름)
BOTH_MODE = os.environ.get("KJC_BOTH_MODE", "block")   # block 막음 · notify 알림만 — 재권님 「응」 (가) qa 재생 헛걸림 0 이면 처음부터 막기(12-10)


TEMP_HTML = re.compile(r"https?://[^\s`]*/temp/([^\s`/]+?\.html)", re.I)


def _doc_stems():
    """세션 폴더(같은 저장소의 작업 트리) 전부의 temp/*.md 이름 — 문서 뽑기 도구가 md 에서 html 을 뽑으므로 같은 이름 md 가 있는 html 은 문서다 · 못 읽으면 None."""
    import subprocess
    try:
        out = subprocess.run(["git", "worktree", "list", "--porcelain"], capture_output=True, text=True, timeout=3,
                             cwd=os.path.dirname(os.path.abspath(__file__))).stdout
    except Exception:
        if hook_guard.STRICT:
            raise
        return None
    stems = set()
    for l in out.splitlines():
        if l.startswith("worktree "):
            d = os.path.join(l[9:], "temp")
            try:
                stems |= {f[:-3] for f in os.listdir(d) if f.endswith(".md")}
            except OSError:
                pass
    return stems


def pic_urls(t):
    """그림 주소 — 보기 페이지 · png + 손으로 만든 temp html 그림 페이지(같은 이름 md 가 없는 것 · qa 재생 12-10 개발3 그림 페이지 19 를 놓침)."""
    from urllib.parse import unquote
    pics = PIC_URL.findall(t)
    stems = None
    for m in TEMP_HTML.finditer(t):
        u = m.group(0)
        if u in pics or BOTH_PAGE.search(u):
            continue
        if stems is None:
            stems = _doc_stems()
            if stems is None:
                return pics          # 못 읽으면 넓히지 않는다(헛막음보다 빠짐 — 알림은 그대로)
        name = unquote(m.group(1))[:-5]
        if name not in stems:
            pics.append(u)
    return pics


def one_width(text):
    """그림 주소(보기 페이지 · png · 손으로 만든 그림 페이지) 가운데 모바일 · 데스크탑 짝이 없는 것 — 코드블록 · 「 」 인용 안은 뺀다.
    짝은 이름 꼬리로 — 「X-모바일-보기.html」 ↔ 「X-보기.html」 · 「X-모바일.png」 ↔ 「X.png」. 옛 두 폭 한 페이지(-두폭.html)는 그 자체로 걸림(한 페이지에 안 넣음)."""
    from urllib.parse import unquote
    t = re.sub(r"```.*?```", "", text or "", flags=re.S)
    t = re.sub(r"「[^」]*」", "", t)
    urls = pic_urls(t) + [u for u in re.findall(r"https?://\S+", t) if BOTH_PAGE.search(u)]
    def key(u):
        name = unquote(u.split("?")[0].rstrip("`"))
        for tail in ("-보기.html", ".png", ".html"):
            if name.endswith(tail):
                name = name[:-len(tail)]
                break
        mob = name.endswith(MOBILE_TAG)
        return (name[:-len(MOBILE_TAG)] if mob else name), mob
    have = {}
    for u in urls:
        if BOTH_PAGE.search(u):
            continue
        k, mob = key(u)
        have.setdefault(k, set()).add(mob)
    lone = [u for u in urls if BOTH_PAGE.search(u) or len(have.get(key(u)[0], ())) < 2]
    return list(dict.fromkeys(lone))


def no_answer_cell(text):
    """그림(보기 페이지 · temp png) 주소를 드린 글에 「답 칸」 이 없으면 그 주소들 — 「그림으로 답할 때는 띄운 세션이 물음 칸을 대 본다」 1번(알리기만).
    화면을 고친 그림도 걸린다 — 그쪽은 이 줄을 지나가면 된다(헛걸림은 qa 재생으로 잰다)."""
    t = text or ""
    if "답 칸" in t:
        return []
    # 룰 문안 보기 · qa 검수 · 보드 그림은 물음에 답하는 그림이 아니다(qa 재생 12-09 — 사흘 51 → 33 · 남은 헛걸림이 개념정의- · 개발3- 이름) — 이름으로 뺀다
    return [u for u in PIC_URL.findall(t) if not re.search(r"문안|%EB%AC%B8%EC%95%88|/temp/(?:qa|개념정의|개발3|%EA%B0%9C%EB%85%90%EC%A0%95%EC%9D%98|%EA%B0%9C%EB%B0%9C3)-", u)]


def glued(text):
    """(확인란 줄 붙은 주소, 본문 줄 붙은 주소, 긴 한글 주소) — 코드블록 · 「 」 안은 뺀다."""
    from urllib.parse import unquote
    box, body, long_ = [], [], []
    fence = False
    for l in (text or "").splitlines():
        if l.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        line = re.sub(r"「[^」]*」", "", l)
        for m in GLUED.finditer(line):
            nxt = line[m.end():m.end() + 1]
            (box if CONFIRM.match(l) else body).append(m.group(1))
        for u in TICK_URL.findall(line):
            if sum(1 for ch in unquote(u) if "\uac00" <= ch <= "\ud7a3") > GLUE_HANGUL:
                long_.append(u)
    return box, body, long_


HANDWORK_CMD = re.compile(r"`!\s*([^`]+)`")
HANDWORK_WHY = re.compile(r"권한|허용|막혀|막힘|막혔|설치(?!했|됐|되었|돼)")   # 「허락」 · 「설치했습니다」 는 뺌(qa 시뮬 헛걸림 둘)
HANDWORK_OK = re.compile(r"비밀번호|로그인|인증|토큰|메일")   # 재권님만 하실 수 있는 일 — 「시킨 방식이 안 되면 바꾸지 말고 말한다」 손일 줄


def handwork(text):
    """권한에 막힌 설치 · 명령을 재권님께 `! …` 로 쳐 달라 청한 답이면 그 명령들 — 「총칙 — 보고」 원칙 2 · 착수 손일 줄(알리기만 · 하루 센 뒤 막기 여쭘)."""
    ls = (text or "").splitlines()
    cmds = []
    for i, l in enumerate(ls):                    # 명령 줄과 그 앞 글 두 줄(빈 줄 건너뜀) 안에서만 본다 — 글 다른 데 「토큰 · 메일」 로 빠지지 않게(qa 시뮬 헛통과 둘)
        found = HANDWORK_CMD.findall(l)
        prev = [x for x in ls[max(0, i - 4):i] if x.strip()][-2:]   # 빈 줄은 건너뛰고 앞 글 두 줄 — 명령을 빈 줄 다음에 따로 두는 실제 꼴(qa 재생 12 중 3 → 셈)
        win = " ".join(prev) + " " + l
        near = " ".join(prev[-1:]) + " " + l       # 빼는 낱말(재권님만 하실 일)은 바로 앞 글 한 줄까지만 — 두 줄 위 딴 말로 빠지지 않게(qa 시뮬 헛통과)
        if found and HANDWORK_WHY.search(win) and not HANDWORK_OK.search(near):
            cmds += found
    if not cmds:
        return []
    try:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        os.makedirs(os.path.join(root, "logs"), exist_ok=True)
        import time
        with open(os.path.join(root, "logs", "handwork-ask.log"), "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M"), os.path.basename(os.getcwd()), " · ".join(c.strip() for c in cmds[:3])))
    except Exception as e:
        sys.stderr.write("손일 기록 못 씀: %s\n" % type(e).__name__)
    return cmds


LOCAL_URL = re.compile(r"https?://(?:localhost|127\.0\.0\.1):\d+[^\s`<>」)\]]*")
OPEN_MAX = 5                    # 한 답에서 재 볼 주소 수 — 훅 시간 한도(5초) 안에 끝나게
OPEN_TIMEOUT_S = 0.8            # 주소 하나에 기다리는 초
OPEN_BUDGET_S = 2.0             # 한 답에서 주소를 여는 데 쓰는 초 전부 — 넘으면 남은 주소는 「못 잼」
REFRESH = re.compile(r"http-equiv=[\"']?refresh|location\.replace\(", re.I)   # 옛 주소가 다른 자리로 넘기는 껍데기


def _url_key(u):
    """주소를 견줄 열쇠 — 127.0.0.1 은 localhost 로 · 쿼리 · # 뒤 · 끝 / 는 뗌 · 한글은 풀어서."""
    from urllib.parse import unquote
    u = unquote(u).replace("127.0.0.1", "localhost")
    u = re.sub(r"^https?://", "", u)
    return re.split(r"[?#]", u)[0].rstrip("/")


def _hay(xs):
    """도구 글을 이어 견줄 바탕 — 풀기와 127.0.0.1 → localhost 만 · 자르기는 주소 쪽에만(이은 글을 자르면 뒤 도구가 사라짐)."""
    from urllib.parse import unquote
    return unquote(" ".join(xs).replace("\\/", "/")).replace("127.0.0.1", "localhost")


NOT_OPEN_TOOLS = ("SendMessage", "Agent", "Task")   # 주소를 적기만 하는 도구 — 연 것으로 안 침


def _tool_inputs(path):
    """기록 끝에서 도구 호출 입력 글 — (이 턴 것, 그 앞 것) · 이 턴 = 마지막 말씀 뒤 · 못 읽으면 None."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (2 << 20)))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return None
    turn, before = [], []
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("isSidechain"):
            continue
        content = (r.get("message") or {}).get("content")
        if r.get("type") == "user":
            said = isinstance(content, str) or any(isinstance(b, dict) and b.get("type") == "text" for b in content or [])
            if said:
                before += turn
                turn = []
            continue
        if r.get("type") != "assistant":
            continue
        for b in content or []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") not in NOT_OPEN_TOOLS:
                turn.append(json.dumps(b.get("input"), ensure_ascii=False))
    return _hay(turn), _hay(before)


def _probe(u, wait=OPEN_TIMEOUT_S):
    """주소를 한 번 열어 (상태 번호, 넘김 껍데기인가) — 못 열면 (None, False) · wait 는 기다리는 초."""
    import urllib.request
    from urllib.parse import quote
    u = quote(u, safe=":/?#[]@!$&'()*+,;=%")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "kjc-link-check"}), timeout=wait) as r:
            head = r.read(4000).decode("utf-8", "ignore")
            return r.status, bool(REFRESH.search(head)) and len(head) < 2000
    except Exception as e:
        code = getattr(e, "code", None)
        if code is None and "timed out" in str(getattr(e, "reason", e)):
            return "시간 넘김", False             # 느리지만 열릴 수 있음 — 막을 근거가 아니라 「못 잼」
        return code, False


def unopened(text, transcript):
    """답에 든 localhost 주소 가운데 (이 턴에 안 열어 본 것, 앞 턴에만 연 것, 200 이 아니거나 옛 주소 껍데기인 것) — 알리기만.
    코드블록 · 「 」 인용 안은 뺀다 · temp/ 그림 · 보기 페이지는 찍기 도구가 만든 것이라 「안 열어 봄」 에서 뺀다(응답은 잰다)."""
    t = re.sub(r"```.*?```", "", text or "", flags=re.S)
    t = re.sub(r"「[^」]*」", "", t)
    urls = list(dict.fromkeys(u.rstrip(".,·") for u in LOCAL_URL.findall(t)))[:OPEN_MAX]
    if not urls:
        return [], [], [], []
    seen = _tool_inputs(transcript) if transcript else None
    not_seen, earlier, bad, skipped = [], [], [], []
    import time as _t
    t0 = _t.time()
    for u in urls:
        k = _url_key(u)
        if seen is not None and "/temp/" not in k and k not in seen[0]:
            (earlier if k in seen[1] else not_seen).append(u)
        left = OPEN_BUDGET_S - (_t.time() - t0)
        if left < 0.1:
            skipped.append(u)          # 시간 한도 — 못 잰 주소는 「못 잼」 으로 따로 낸다(조용히 지나가지 않게)
            continue
        wait = min(OPEN_TIMEOUT_S, left)
        code, shell = _probe(u, wait)
        if code == "시간 넘김" or (code is None and wait < OPEN_TIMEOUT_S):
            skipped.append(u)          # 시간 안에 못 열림 — 「안 열림」 이 아니라 「못 잼」(막지 않음)
            continue
        if code != 200 or shell:
            bad.append("%s — %s" % (u, "옛 주소(다른 자리로 넘김)" if shell else ("응답 %s" % code if code else "안 열림")))
    try:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        os.makedirs(os.path.join(root, "logs"), exist_ok=True)
        import time
        with open(os.path.join(root, "logs", "link-open.log"), "a", encoding="utf-8") as f:
            f.write("%s\t%s\t주소 %d · 안 열어 봄 %d · 앞 턴에만 %d · 안 좋음 %d · 못 잼 %d%s\t%s\n" % (
                time.strftime("%Y-%m-%d %H:%M"), os.path.basename(os.getcwd()), len(urls), len(not_seen), len(earlier), len(bad), len(skipped),
                "" if seen is not None else " · 기록 못 읽음", " · ".join(not_seen + bad)[:400]))
    except Exception as e:
        sys.stderr.write("주소 확인 기록 못 씀: %s\n" % type(e).__name__)
    return not_seen, earlier, bad, skipped


def open_note(text, transcript):
    """주소 확인 알림 한 줄 — 없으면 빈 글."""
    if OPEN_MODE == "off":
        return ""
    ns, early, bad, skipped = unopened(text, transcript)
    open_note.blocking = bool(ns or bad)       # 안 열어 봄 · 안 열림 · 옛 주소만 막을 근거 — 못 잼은 아님
    parts = []
    if ns:
        parts.append("이 턴에 열어 보지 않은 주소 — " + " · ".join(ns[:3]))
    if bad:
        parts.append("열리지 않거나 옛 주소 — " + " · ".join(bad[:3]))
    if skipped:
        parts.append("시간 한도로 못 잰 주소 %d — " % len(skipped) + " · ".join(skipped[:3]))
    if not parts:
        return ""
    return ("드린 주소를 재 보지 않았거나 그 주소가 맞지 않습니다: " + " / ".join(parts) +
            ". 드리기 전에 그 주소를 열어(curl · 찍기 도구 · 브라우저) 보신 화면이 맞는지 보고, 옛 주소면 지금 자리 주소로 고치십시오"
            "(CLAUDE.md 「작업 확인 규칙」 · 2026-12-10 재권님 「그세션이 훅으로 확인이 되야 할 사항」 · 앞 턴에만 연 주소는 안 셈).")


PAIR_BEFORE = re.compile(r"전후|고치기\s*전|바꾸기\s*전|지금\s*[/·→—(]|\(지금\)|지금\s*모습|전\s*그림")   # 전 쪽 낱말 — 「지금 답하실」 같은 끝줄은 안 셈
PAIR_AFTER = re.compile(r"전후|고친\s*뒤|바꾼\s*뒤|후\s*그림")                      # 후 쪽 낱말 — 둘 다 있어야 짝(「고친 뒤」 만은 짝 아님)
PAIR_NEAR = 3                                  # 그림 주소 줄 앞뒤 몇 줄 안에서만 낱말을 센다
PAIR_LINES = (re.compile(r"고친\s*것\**\s*[—:-]"), re.compile(r"저절로\s*바뀐\s*것\**\s*[—:-]"))   # 룰북 보여드리기 「전후 그림은 다른 곳을 먼저 재서 함께 드린다」 2번 두 줄
PAIR_MODE = os.environ.get("KJC_LINK_PAIR", "look")   # 전후 갈래 — look 알리기만(처음 · qa 재생 뒤 막기 여쭘) · off


def pair_note(pm):
    """전후 갈래 알림 글 한 줄."""
    return ("전후 그림을 드렸는데 「" + " · ".join(pm) + " —」 줄이 없습니다 — 드리기 전에 두 그림의 다른 곳을 재서"
            "(`python3 tools/check-layout.py --diff --against <전 포트> --port <후 포트>` · 덧그린 그림은 눈으로 견주고 「눈으로 견줌」 이라 밝힘) "
            "「고친 것 — …」 · 「저절로 바뀐 것 — …(없으면 「없음」)」 두 줄을 그림 주소 위에 적으십시오(룰북 보여드리기 「전후 그림은 다른 곳을 먼저 재서 함께 드린다」).")


def pair_missing(text):
    """전후 짝 그림을 드리는 답(그림 주소 둘 이상 + 전후 낱말)에 「고친 것 —」 · 「저절로 바뀐 것 —」 두 줄 가운데 빠진 것 — 없으면 빈 목록.
    코드블록 · 「 」 인용 안은 뺀다."""
    if PAIR_MODE == "off":
        return []
    t = re.sub(r"```.*?```", "", text or "", flags=re.S)
    t = re.sub(r"「[^」]*」", "", t)
    if len(set(pic_urls(t))) < 2:
        return []
    ls = t.splitlines()
    near = [i for i, l in enumerate(ls) if pic_urls(l)]
    win = "\n".join(ls[j] for j in sorted({j for i in near for j in range(max(0, i - PAIR_NEAR), min(len(ls), i + PAIR_NEAR + 1))}))
    win = re.sub(r"https?://\S+", "", win)           # 주소 안 파일 이름(「…-고친뒤-…」)은 낱말로 안 셈
    if not (PAIR_BEFORE.search(win) and PAIR_AFTER.search(win)):
        return []
    return [name for name, rx in zip(("고친 것", "저절로 바뀐 것"), PAIR_LINES) if not rx.search(t)]


OPEN_MODE = os.environ.get("KJC_LINK_OPEN", "block")  # 주소 확인 갈래 — block 막음(qa 재생 헛 0 뒤 재권님 「응」) · look 알리기만 · off · 「못 잼」 만이면 알리기만


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off":
        return 0
    text = data.get("last_assistant_message") or last_text(data.get("transcript_path") or "")
    if data.get("stop_hook_active"):               # 다시 낸 답 — 막지 않고 전후 갈래만 알린다(앞 막음에 가려 놓치지 않게)
        pm = pair_missing(text)
        if pm:
            print(json.dumps({"systemMessage": pair_note(pm)}, ensure_ascii=False))
        return 0
    nb0 = bare(text)
    if nb0 and BARE_MODE == "block":
        reason = ("본문에 백틱 없는 주소가 있습니다 — 재권님 창에서 파랗게(누르는 주소로) 안 보입니다. 그 주소만 백틱으로 감싸고 닫는 백틱 뒤를 한 칸 띄워 "
                  "걸린 줄만 다시 내 주십시오(CLAUDE.md 「재권님이 확인하실 것은 맨 아래에 둔다」 의 「주소는 백틱으로 감싼다」).\n"
                  + "\n".join("  · " + u for u in nb0[:5]))
        print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
        return 0
    gbox, gbody, glong = glued(text)
    if gbox and MODE == "block":
        reason = ("확인란 주소 바로 뒤에 글자가 붙어 있습니다 — 누르면 그 글자까지 주소로 잡혀 안 열립니다. 닫는 백틱 뒤를 한 칸 띄우거나 "
                  "주소를 줄 끝에 두고 그 ▶ 줄만 고쳐 주십시오(CLAUDE.md 「주소는 백틱으로 감싼다」 아래 「주소 바로 뒤에 글자를 붙이지 않는다」).\n"
                  + "\n".join("  · " + u for u in gbox[:5]))
        print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
        return 0
    hw = handwork(text)
    hw_note = ("권한에 막힌 설치 · 명령을 재권님께 쳐 달라고 청했습니다 — " + " · ".join("`! " + c.strip() + "`" for c in hw[:2]) +
               ". 세션이 할 수 있는데 막힌 일은 청하지 않고 「무엇이 · 왜 · 무엇이 멈췄나 · 다음」 으로 알리고 카드에 「막힘 — 까닭」"
               "(CLAUDE.md 「총칙 — 보고」 원칙 2 · 착수 「시킨 방식이 안 되면 바꾸지 말고 말한다」 · 재권님만 하실 일이면 지나가도 됩니다).") if hw else ""
    hits = find(text)
    if not hits:
        notes = [hw_note] if hw_note else []
        # 홀딩스 종목 화면 링크 — 알리기만 (2026-10-07 지시 · CLAUDE.md 「홀딩스 작업은 홈 첫 화면으로 보여 드린다」).
        # 종목 화면 자체를 고친 때는 맞는 링크라 막지 않는다
        if any(CONFIRM.match(l) and "holdings/stock.html" in l for l in (text or "").splitlines()):
            notes.append("확인란에 종목 화면(holdings/stock.html) 링크가 있습니다 — 홀딩스 일은 홈 첫 화면(/holdings/)으로 보여 드립니다. "
                         "모달이면 /holdings/?code=<종목>. 종목 화면 자체를 고쳤으면 지나가도 됩니다 "
                         "(CLAUDE.md 「홀딩스 작업은 홈 첫 화면으로 보여 드린다」).")
        if gbox or gbody:
            notes.append("주소 바로 뒤에 글자가 붙어 있습니다 — " + " · ".join((gbox + gbody)[:3]) + ". 한 칸 띄우거나 주소를 줄 끝에 두십시오.")
        one = one_width(text)
        pm = pair_missing(text)
        if one and BOTH_MODE == "block":
            reason = (("\n" + pair_note(pm) + "\n") if pm else "") + ("그림 주소의 모바일 · 데스크탑 짝이 없습니다 — 재권님께 드리는 그림은 설명 그림도 늘 둘 다 · 주소는 따로 둘(모바일 먼저)이고 한 페이지에 넣지 않습니다"
                      "(룰북 보여드리기 「시안은 모바일부터 두 폭으로 드린다 — 모바일 주소와 데스크탑 주소를 따로」 5번 · 2026-12-10). "
                      "`python3 tools/shot.py <주소> <png> --both` 가 내는 두 주소(「-모바일-보기.html」 · 「-보기.html」)로 그 줄만 고쳐 주십시오.\n"
                      + "\n".join("  · " + u for u in one[:3]))
            print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
            return 0
        if one:
            notes.append("그림 주소의 모바일 · 데스크탑 짝이 없습니다 — 주소 둘(`shot.py --both` 의 「-모바일-보기.html」 · 「-보기.html」)로 따로 드립니다: " + " · ".join(one[:2]))
        pic = no_answer_cell(text)
        if pic:
            notes.append("그림 주소를 드렸는데 「물음 · 답 칸 · 보이나」 세 줄이 없습니다 — 물음에 그림으로 답했으면 세 줄을 적으십시오(화면 고친 그림이면 지나가도 됩니다 · "
                         "업무 보여드리기 「그림으로 답할 때는 띄운 세션이 물음 칸을 대 본다」): " + " · ".join(pic[:2]))
        nb = bare(text)
        if nb:
            notes.append("본문에 백틱 없는 주소가 있습니다 — 재권님 창에서 파랗게(누르는 주소로) 안 보입니다. 백틱으로 감싸고 닫는 백틱 뒤를 한 칸 띄우십시오: "
                         + " · ".join(nb[:3]) + " (CLAUDE.md 「재권님이 확인하실 것은 맨 아래에 둔다」 의 「주소는 백틱으로 감싼다」).")
        if glong:
            notes.append("한글이 긴 주소가 있습니다 — 줄이 꺾여 앞부분만 눌릴 수 있습니다(403). 파일 이름을 짧게 해 주십시오: " + " · ".join(glong[:2]))
        sv = stock_views(text)
        if sv:
            notes.append("확인란 그림이 종목 화면(holdings/stock.html)을 찍은 것입니다 — " + " · ".join(sv[:3]) + ". 홀딩스 일은 "
                         "홈 큰 차트(/holdings/) + 모달(/holdings/?code=<종목>) 그림으로 다시 드려 주십시오 · 종목 화면은 check-layout 값과 줄 꺾임을 글로. "
                         "종목 화면 자체를 고쳤으면 지나가도 됩니다(CLAUDE.md 「홀딩스 작업은 홈 첫 화면으로 보여 드린다」).")
        raw = raw_pngs(text)
        if raw:
            notes.append("확인란에 찍은 그림 원본 주소가 있습니다 — 그대로 열면 배율만큼 화면보다 크게 보입니다. 옆에 있는 보기 페이지 주소로 "
                         "드려 주십시오: " + " · ".join(raw[:3]) + " (CLAUDE.md 「찍은 그림은 창에 맞춰 한눈에 보이게 드린다」 · "
                         "크게 보셔야 하는 그림이면 「확대해서 보시려면」 줄로 덧붙인 것은 안 셉니다).")
        on = open_note(text, data.get("transcript_path"))
        if on:
            notes.append(on)
        if pm:
            notes.append(pair_note(pm))
        if notes and on and OPEN_MODE == "block" and getattr(open_note, "blocking", False):
            reason = "\n".join(notes)
            print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
            return 0
        if notes:
            print(json.dumps({"systemMessage": "\n".join(notes)}, ensure_ascii=False))
        return 0
    reason = ("확인란에 파일 경로가 있습니다 — Herdr 는 파일 경로를 자기 뷰어로 열고 크롬으로 안 넘깁니다. "
              "CLAUDE.md 「그림 · 화면은 http 주소로 드린다」. 파일을 저장소 temp/ 에 두고 "
              "`http://localhost:<포트>/temp/<세션이름>-<무엇>.png` 꼴로 백틱에 감싸 그 ▶ 줄만 고쳐 주십시오 "
              "(개발 폴더 세션은 8765 · 외부접속이면 파일을 보내고 그 말은 본문에).\n"
              + "\n".join("  · " + h for h in hits[:5]))
    if hw_note:
        reason += "\n" + hw_note
    on = open_note(text, data.get("transcript_path"))
    if on:
        reason += "\n" + on
    if MODE == "block":
        print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "주소 꼴 훅"))
