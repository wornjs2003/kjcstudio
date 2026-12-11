# -*- coding: utf-8 -*-
# 어디서: 개발 폴더 판 — 세션이 tools/ 로 불러도 도구 전 훅이 개발 폴더 판으로 부름(tools/tool_main.py)
"""보드 카드 — 「일은 보드에서 시작한다」(2026-10-01 지시) 의 손발.

    python3 tools/board-card.py "<카드 제목 일부>" "<붙일 줄>" [--sub "<하위>"] [--done "<하위 일부>"]
    python3 tools/board-card.py --new "[갈래] 무엇" "<첫 줄>" [--todo]     담당 라벨은 자동
    python3 tools/board-card.py "<카드 제목 일부>" --today                         오늘 우선 표 달기(작업우선순위만 · 옛 표는 거둠 · 12-10)
    python3 tools/board-card.py --allow <세션> "재권님 허락: 「…」(시각)"         하위 작업자 허락 줄을 한 곳에(작업우선순위 · 줄 선 일 셋 이상인 동안 삶)
    python3 tools/board-card.py --load-pass <세션> "<일 · 까닭>"                  부하 넘음에도 지나갈 세션을 그날 하루 적음(작업우선순위 · 오늘 우선 일 · 재권님이 기다리시는 일)
    python3 tools/board-card.py --take "<카드>"                                    팀 몫 카드(담당 「<팀>의 쉬는 세션」)를 쉬는 내가 가져감 · 서버 일 카드는 거름
    python3 tools/board-card.py --piles                                             세션별 줄 선 일 수 · 셋 이상이면 하위 작업자 켤 후보(작업우선순위 상시 체크)
    python3 tools/board-card.py --today-off | --today-table ["<카드>"]              오늘 우선 표 거두기 · 진행사항 표 뽑기(상태 넷 · 하위 항목에서 · 카드를 주면 그 카드)
    python3 tools/board-card.py "<카드>" --sub-who "<하위 일부>" "<작업>/<검증>"     오늘 우선 하위 담당(작업우선순위) — 작업 담당 --done 은 「작업 끝」 만
    python3 tools/board-card.py "<카드>" --verified "<하위 일부>" "<근거>"         검증 끝(작업 담당 아닌 세션 · 「재권님 「…」」 근거면 재권님 확인) — 두 칸 차면 하위 끝
    python3 tools/board-card.py --say "<말씀>" | --pair <번호> "<짝>" | --ledger      말씀 장부(12-10) — 넣기 · 짝 달기 · 짝 없는 줄
    python3 tools/board-card.py "<카드 제목 일부>" --show                          카드 한 장 읽기 — 담당 · 열 · 업무 · 하위 · 메모(12-09)
                                         --work <업무> 가 있어야 만든다(없으면 업무 목록을 보이고 멈춤 · 못 고르면 --work 없음 · [미배분] 은 알리기만) — 12-09
                                         --assign 으로 [미배분] 밖 담당을 줄 때도 업무 칸이 없으면 같게 멈춤 · 작업우선순위가 남의 카드를 만들면 메모에 「배분(작업우선순위) — 재권님 「…」」
    python3 tools/board-card.py --mine                                     내 doing 카드 (0 있음 · 1 없음 · 2 못 봄)
    python3 tools/board-card.py --gate edit|commit                         훅용 — 없으면 1, 못 봤으면 0
    python3 tools/board-card.py --commit [--dry]                           post-commit 용 — HEAD 를 카드에 적는다
    python3 tools/board-card.py "<카드 제목 일부>" [--todo|--doing|--review|--done]   열 옮기기 (메모 줄과 함께 써도 된다)
    python3 tools/board-card.py "<카드 제목 일부>" --assign [<담당>]              제목의 담당 라벨을 바꾼다 — [미배분] 을 받을 때.
                                                                           값을 비우면 내 세션. 메모에 「담당 … → …」 한 줄
    python3 tools/board-card.py --merged [--dry]                            post-merge 용 — ORIG_HEAD..HEAD 의 해시가 적힌 review 카드를 done 으로
    python3 tools/board-card.py --sweep [--dry]                             검수 칸 쓸기 — 머지 없이도(직행 커밋): 제 커밋이 다 개발 서버에 · 마지막 판정 통과 · 서비스 파일은 메인에도 → done(매일 점검이 부름)
                                                                           + 쓸기: 적힌 커밋이 다 main 에 든 review 카드도 done 으로
    python3 tools/board-card.py "<카드 제목 일부>" --title "<새 제목>"                 제목 뒤쪽(무엇)만 바꾼다 — [갈래] [담당] 은 그대로.
                                                                           메모에 「제목 … → …」 한 줄
    python3 tools/board-card.py "<카드 제목 일부>" --ask "<물음>" | --answer "<답>"     재권님께 물은 것 · 받은 답 (2026-10-14)
                                                                           「HH:MM 묻는 중: …」 · 「HH:MM 답: …」 줄을 만든다 — 현황판은
                                                                           줄 앞의 그 표기만 센다. 열린 물음이 없으면 --answer 는 막는다
    python3 tools/board-card.py "<카드 제목 일부>" --after "<무엇>"                 이 할 일이 기다리는 것 — 「HH:MM 뒤에 진행: …」 줄.
                                                                           현황판이 쉬는 세션을 「진행 예정 — <무엇> 뒤」 로 보인다
    python3 tools/board-card.py "<카드 제목 일부>" --measuring "<포트> ~<끝 시각>"      재는 중 — 「HH:MM 측정 중: 8765 · 8764 ~15:20」 (2026-11-23)
    python3 tools/board-card.py "<카드 제목 일부>" --done-when "<세 문장>"           끝의 정의 — 「HH:MM 끝의 정의: …」 (「일은 셋으로 가른다」 3번 · 2026-12-08)
    python3 tools/board-card.py "<카드 제목 일부>" --done-check "전체 <수> 중 <수> 채움 · 못 잼 <수> · <남은 몫>"   끝의 정의 대조 — 「HH:MM 끝의 정의 대조 — …」 (「지시받은 일은 끝의 정의를 다 채우고 다 잰 뒤에 끝난다」 1번 · 2026-12-09)
    python3 tools/board-card.py "<카드 제목 일부>" --kind 가|나|다                   일 갈래 칸(kind) — 묻지 않음 · 하고 보인다 · 먼저 묻는다
    python3 tools/board-card.py "<카드 제목 일부>" --way 1|2|3                       업무 종류 칸 — 1 그림 듦 · 2 그림 없음 · 3 되풀이 중(룰북 일하는방식 「업무 종류 셋 — 갈림길 셋 표 한 장」) · 진행 때 「[이 카드]」 줄(종류 · 쓸 스킬 · 바라보는 기둥 · 먼저 열 파일)이 찍힌다 · 없으면 알림만 · 늘 하는 업무 카드는 안 찍음 (2026-12-10)
    python3 tools/board-card.py "<카드 제목 일부>" --work <업무>                     업무 칸 — .claude/work/<업무>.md · 진행으로 두면 훅이 그 업무 룰을 넣는다
    python3 tools/board-card.py "<카드 제목 일부>" --ask "<물음>" --check "<명령>"   손일 물음에 「됐나 재는 명령」(읽기만 · 됐으면 종료 0)
    python3 tools/board-card.py --check-run                                         이 세션 손일 물음마다 그 명령을 돌려 종료 0 이면 「답: 됨」 으로 닫는다
    python3 tools/board-card.py "<카드 제목 일부>" --fix "<빠진 것 | 재권님 「…」>"        수정 길 줄 — 「HH:MM 수정: …」(룰북 디자인일흐름 「디자인 일 흐름 — 4~13번」 4번 · 옮기기 문턱이 셀 줄머리)
    python3 tools/board-card.py "<카드 제목 일부>" --design                         이 카드가 디자인 일인가(메모 첫 줄이 「디자인」 업무 그림 카드를 가리킴) · 맞으면 종료 0 · 아니면 1
    python3 tools/board-card.py "<카드 제목 일부>" --revert "<재권님 말씀>"          되돌려 — 「HH:MM 되돌려: …」 · 되돌림 커밋은 카드 주인 세션 · 메인에서 깨진 것의 되돌림만 창구(룰북 디자인일흐름 「메인 되돌림 길」 ②)
    모르는 인자(--로 시작)는 막는다 — 전에는 말없이 버렸다(2026-12-07 --done-when 이 그렇게 사라짐)
    python3 tools/board-card.py "<카드 제목 일부>" --measured                       재기 끝 — 「HH:MM 측정 끝」
    python3 tools/board-card.py --measuring-list [<포트> …]                         열린 측정 (0 없음 · 1 있음 · 2 못 봄) — 8765 · 8764 재시작 전에 센다
                                                                           (룰 「재시작은 둘만 묻는다」)
    어느 명령이든 --label <담당>                                            세션 이름을 못 얻을 때 손으로 (= KJC_BOARD_LABEL)

**메모 줄은 홑따옴표로 넘긴다.** 큰따옴표 안의 백틱(`…`)은 셸이 명령으로 실행해 **그 부분이 조용히 사라진다**
(2026-10-01 · 작업우선순위 · 개발3 각각 한 번). 백틱이 꼭 들어가야 하면 홑따옴표로 감싼다.

**열은 검수 흐름을 따른다(2026-10-01).** 커밋 뒤 훅은 **하위 항목이 없거나 전부 끝난 카드만** review 로
옮긴다(가지가 main 이어도 review — 끝남은 검수 칸 쓸기 --sweep 이 통과 줄을 보고). 남은 항목이 있으면 doing 에 두고 「커밋 … · 남은 항목 N」 만 적는다.
main 에 합쳐지면 post-merge 훅이 해시로 카드를 찾아 done — 못 찾으면 review 에 둔다. 돌려보내는 --doing 은 손.
**(추정) 으로 고른 카드는 메모만 적고 열을 안 옮긴다** — 낱말은 부분 문자열로 센다(조사 때문).

**쓰는 곳은 하나다** — `KJC_BOARD_URL`(기본 8765). 세션 폴더 서버에 쓰면 넘기기가 안 켜진
서버는 자기 폴더로 가므로 기본값을 그대로 둔다.

**담당 라벨 = 세션 이름에서 『주식페이지_』 를 뗀 것.** 표를 두지 않는다 —
`projects/data/config.js` 가 담당 목록을 일부러 안 두는 것과 같은 이유다(복제).
세션 이름은 Herdr 목록에서 얻는다 — 1순위 `agent_session.value` ↔ `CLAUDE_CODE_SESSION_ID`(안 낡는다) ·
2순위 `HERDR_PANE_ID`(창을 옮기면 낡는다) · 3순위 cwd(그 폴더에 하나일 때만) · 끝으로 기록의 `/rename`
(`/clear` 뒤엔 없다). 못 얻으면 **막는다** — 보드 사정이 아니라 도구 결함이라서. `--label` 로 넘긴다.

**못 봤다 와 카드 0개 를 가른다.** 연결 거부 · 타임아웃 · 503 · 5xx · JSON 아님은 전부
「못 봤다」(종료 2)이고 훅은 그때 막지 않는다 — 보드가 단일 장애점이 됐기 때문이다.
"""
import glob
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BOARD = (os.environ.get("KJC_BOARD_URL") or "http://127.0.0.1:8765").rstrip("/")
DOC = BOARD + "/api/board/doc/projects"
TIMEOUT = 1.5           # 훅이 편집마다 돈다 — 보드 읽기 실측 8.6ms 라 넉넉하다


SEAT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "자리.json")   # 담당 파일 — 자리 → 세션


def seat_rows():
    """담당 파일의 자리 목록 — 못 읽으면 빈 목록."""
    try:
        with open(SEAT_FILE, encoding="utf-8") as f:
            rows = json.load(f).get("자리") or []
    except (OSError, ValueError, AttributeError):
        return []
    out = []
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict):
            continue
        ss = r.get("세션")
        if ss is not None and not (isinstance(ss, list) and all(isinstance(x, str) for x in ss)):
            r = dict(r, 세션=[])            # 세션 칸이 목록이 아니면 빈 목록 — 글자로 쪼개지 않음(qa 시뮬 eeff650 덧 5)
        out.append(r)
    return out


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


class Unseen(Exception):
    """보드를 못 봤다 — 카드 0개와 다르다."""


# ── 세션 이름 → 담당 라벨 ───────────────────────────────────
GENERIC_NAMES = {"claude code", "claude"}   # 창 제목이 세션 이름 대신 내는 두루 이름 — 이름으로 쓰면 엉뚱한 라벨 카드가 생긴다


def session_name():
    """세션 이름 — 두루 이름(GENERIC_NAMES)은 못 얻음(빈 글)으로 본다 · 그러면 부르는 쪽이 멈추고 --label 을 청한다."""
    name = _session_name_raw()
    return "" if name.strip().lower() in GENERIC_NAMES else name


def _session_name_raw():
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    pane = os.environ.get("HERDR_PANE_ID", "")
    if sid or pane:
        # **세션 UUID 로 먼저 맞춘다.** `HERDR_PANE_ID` 는 세션이 시작될 때 박힌 값이라
        # 창·탭을 재배치하면 낡는다 — 2026-10-01 에 주식페이지_개발3 이 `w5:p1` 을 들고 있었는데
        # 목록에는 `w2:p5` 였다. `agent_session.value` 는 `CLAUDE_CODE_SESSION_ID` 와 1:1 이라 안 낡는다.
        # **창 이름(label)이 먼저다 — 터미널 제목이 아니다 (2026-10-02).** 재시작 뒤 `agent list` 에는 label 이 없고
        # 제목은 Claude 가 대화 주제로 바꿔 쓴다. 창 이름을 읽는 길은 `tools/session-addr.py` 의 labels() 한 곳이다 —
        # 세션 간 주소 도구와 같은 원천을 쓴다(「같은 값은 한 곳에만 둔다」 · 창구 검토).
        try:
            spec = importlib.util.spec_from_file_location(
                "session_addr", os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-addr.py"))
            sa = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sa)
            lb = sa.labels() or {}
            if sid and sid in lb and not lb[sid][0].startswith("?"):
                return lb[sid][0]
        except Exception:
            pass
        try:
            out = subprocess.run(["herdr", "agent", "list"], capture_output=True,
                                 text=True, timeout=TIMEOUT).stdout
            agents = json.loads(out)["result"]["agents"]
            title = lambda a: (a.get("terminal_title_stripped") or a.get("name") or "").strip()
            for a in agents:
                if sid and (a.get("agent_session") or {}).get("value") == sid:
                    return title(a)
            # 창 번호 · 폴더로 찾을 때는 그 자리에 다른 세션이 앉아 있으면 안 믿는다 — 창 번호는 다시 쓰여
            # 이름 없는 창이 옆 세션 이름(작업우선순위)을 얻었다
            mine = lambda a: not sid or (a.get("agent_session") or {}).get("value") in (None, "", sid)
            for a in agents:
                if pane and a.get("pane_id") == pane and mine(a):
                    return title(a)
            # 3순위 cwd — 같은 폴더에 둘이 앉으면(개발 폴더) 못 가르므로 하나일 때만
            here = os.path.realpath(os.getcwd())
            same = [a for a in agents if os.path.realpath(a.get("cwd") or "") == here and mine(a)]
            if len(same) == 1:
                return title(same[0])
        except Exception:
            pass
    if not sid:
        return ""
    pat = re.compile(r"Session renamed to: ([가-힣A-Za-z0-9_\-. ]{1,30})")
    name = ""
    for path in glob.glob(os.path.expanduser("~/.claude/projects/*/%s.jsonl" % sid)):
        try:
            with io.open(path, encoding="utf-8", errors="ignore") as fp:
                for line in fp:
                    if "Session renamed to:" not in line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("type") != "system":
                        continue
                    m = pat.search(str(row.get("content", "")))
                    if m:
                        name = m.group(1).strip()
        except OSError:
            pass
    return name


FORCED_LABEL = ""   # --label 로 준 것. 환경변수 KJC_BOARD_LABEL 과 같다 — 위가 다 막혔을 때 손으로
FORCE = False       # --force — 안 끝난 하위 항목이 있어도 열을 옮긴다


def label_of(name):
    forced = FORCED_LABEL or os.environ.get("KJC_BOARD_LABEL", "").strip()
    return own_label(forced or name)     # 강제 라벨도 같은 규칙 — 긴 꼴로 주면 담당 칸(짧은 꼴로 읽음)과 갈린다


def own_label(name):
    """세션 자기 라벨 — 강제 라벨(--label · KJC_BOARD_LABEL)을 안 거친다(배분 줄 셈이 「남의 카드인가」 를 가를 때 · qa 시뮬 12-09)."""
    return (name or "").replace("주식페이지_", "").strip()


def is_taskpriority():
    return session_name() == seat_names.seat_who("총관리", ("작업우선순위",))   # 담당 파일 못 읽으면 옛 이름


# ── 보드 읽기 · 쓰기 ─────────────────────────────────────────
def read():
    try:
        with urllib.request.urlopen(DOC, timeout=TIMEOUT) as r:
            if r.status != 200:
                raise Unseen("HTTP %d" % r.status)
            body = json.load(r)
    except urllib.error.HTTPError as e:
        raise Unseen("HTTP %d" % e.code)
    except Unseen:
        raise
    except Exception as e:                  # 연결 거부 · 타임아웃 · JSON 아님
        raise Unseen(type(e).__name__)
    if not isinstance(body, dict) or "data" not in body:
        raise Unseen("응답 모양이 다르다")
    return body["data"], body.get("updatedAt")


WORK_PROJECT = os.environ.get("KJC_BOARD_PROJECT", "KJC 작업")


def tasks(doc):
    """세션 카드가 사는 프로젝트의 카드 목록.

    **`activeId` 를 보지 않는다** (2026-10-06) — 그것은 화면에서 지금 **보고 있는** 프로젝트이지 세션이 **쓰는** 곳이
    아니다. 재권님이 「종목분석」 프로젝트를 만들어 화면이 그쪽으로 가자, 도구가 카드 226장을 못 찾아 모든 세션의
    게이트 · 메모 · 해시 적기가 「0개 걸림」 이 됐다(개발3 이 찾음). 이름(`KJC_BOARD_PROJECT` · 기본 「KJC 작업」)으로
    고르고, 그 이름이 없으면 카드가 가장 많은 프로젝트로 간다."""
    pj = doc.get("projects") or []
    for p in pj:
        if (p.get("name") or "").strip() == WORK_PROJECT:
            return p.setdefault("tasks", [])
    if not pj:
        return []
    return max(pj, key=lambda p: len(p.get("tasks") or [])).setdefault("tasks", [])


def write(doc, at):
    req = urllib.request.Request(DOC, data=json.dumps({"data": doc, "updatedAt": at}).encode(),
                                 headers={"Content-Type": "application/json"}, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status
    except urllib.error.HTTPError as e:
        if e.code == 409:
            return 409
        raise Unseen("HTTP %d" % e.code)
    except Exception as e:
        raise Unseen(type(e).__name__)


def apply(change):
    """읽고 → 고치고 → 쓰기. 409 면 한 번 다시 읽어 다시 고친다."""
    for _ in range(2):
        doc, at = read()
        before = json.dumps(doc, sort_keys=True)
        change(doc)
        if json.dumps(doc, sort_keys=True) == before:
            return                              # 바뀐 것이 없으면 안 쓴다 — 409 를 덜 낸다(qa 재검)
        if write(doc, at) != 409:
            return
    raise Unseen("409 두 번 — 남이 계속 쓰고 있다")


LABELS = re.compile(r"^\s*\[([^\]]+)\]\s*\[([^\]]+)\]")

# ── 갈래 · 담당 · 순번을 칸(필드)으로 (2026-10-03 지시 — 「둘 다 만들어 줘」) ─────────────
# 전에는 제목의 대괄호 「[갈래] [담당]」 만 있어서 갈래가 26가지로 흩어졌다(정한 것은 다섯 · 2026-10-03 실측).
# 이제 카드에 `tag`(갈래) · `who`(담당) · `rank`(재권님이 정한 차례 번호) 칸을 둔다. **옮기는 동안은 제목 대괄호도
# 함께 적는다** — 화면(개발1)이 칸을 읽게 바뀐 뒤 169장을 한 번에 옮기고 대괄호를 뺀다.
# 갈래 목록은 화면 설정 `projects/data/config.js` 의 WORK_TAGS 하나다 — 여기 다시 적지 않는다(같은 값은 한 곳에만).
TAG_MODE = os.environ.get("KJC_BOARD_TAGS", "block")  # block | look — 2026-10-03 옛 카드를 여섯 갈래로 옮긴 뒤 block (재권님 「응 그렇게 해줘」)


def work_tags():
    """config.js 의 WORK_TAGS id 들. 못 읽으면 None — 「없다」 가 아니라 「못 쟀다」 다."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", "data", "config.js")
    try:
        src = open(path, encoding="utf-8").read()
    except OSError:
        return None
    m = re.search(r"const\s+WORK_TAGS\s*=\s*\[(.*?)\];", src, re.S)
    if not m:
        return None
    return re.findall(r'id\s*:\s*"([^"]+)"', m.group(1)) or None


# 옛 갈래 이름 → 정한 갈래 — 2026-10-03 옛 카드 211장을 옮길 때 재권님이 승인하신 묶음표(「응 그렇게 해줘」) 그대로.
# 옛 이름으로 만들면 막지 않고 바꿔 넣는다 — qa 재생에서 막힐 42건 중 21건이 이 이름들이었다.
ALIAS = {"측정": "도구", "훅": "도구", "환경": "도구", "launchd": "도구", "룰·도구": "도구", "스킬": "도구",
         "검수": "도구", "조사": "도구", "Insight": "화면", "루트 화면": "화면", "연구": "화면",
         "서버": "백엔드", "문서": "룰·문서", "룰": "룰·문서", "문서·검사": "룰·문서", "계획": "룰·문서",
         "차트": "차트·모달", "개발": "차트·모달"}


def check_tag(tag):
    """정한 갈래면 그대로 · 옛 이름이면 바꿔 넣고 알림 · 그 밖은 block 에서 막고 look 에서 알린다.
    목록을 못 읽으면 막지 않는다(못 쟀다). 돌려주는 값이 넣을 갈래다."""
    tags = work_tags()
    if tags is None:
        print("  (갈래 목록 projects/data/config.js 의 WORK_TAGS 를 못 읽었다 — 갈래 검사를 건너뛴다)")
        return tag
    if tag in tags:
        return tag
    if ALIAS.get(tag) in tags:
        print("  갈래 [%s] 는 [%s] 로 넣었다 (옛 이름 · 2026-10-03 묶음표)" % (tag, ALIAS[tag]))
        return ALIAS[tag]
    msg = "갈래 [%s] 는 정한 목록 밖이다 — %s 중에서 고른다 (projects/data/config.js 의 WORK_TAGS)" % (tag, " · ".join(tags))
    if TAG_MODE == "block":
        sys.exit("✗ " + msg)
    print("  ⚠ " + msg)
    return tag


def who_of(t):
    """카드 담당 — 칸이 먼저, 없으면 제목 대괄호."""
    w = own_label(t.get("who") or "")          # 긴 꼴(주식페이지_개발1)과 짧은 꼴(개발1)을 한 라벨로 — 라벨 규칙 한 곳(own_label)
    m = LABELS.match(t.get("text", ""))
    if w:
        if m and own_label(m.group(2)) != w:
            # 보드 화면에서 제목을 손으로 고치면 칸이 낡는다 — 옮기는 동안 「담당이 두 곳」 (qa 2026-10-03)
            print("  ⚠ 담당이 칸 [%s] 과 제목 [%s] 으로 갈렸다 — 칸으로 셉니다. 맞추려면 --assign: %s"
                  % (w, m.group(2).strip(), t.get("text", "")[:50]), file=sys.stderr)
        return w
    return own_label(m.group(2)) if m else ""


def mine(doc, label):
    out = []
    for t in tasks(doc):
        if t.get("column") != "doing":
            continue
        if who_of(t) == label:
            out.append(t)
    return out


def now():
    return time.strftime("%H:%M")


def touch(t):
    """카드를 고쳤다는 시각 — 화면의 「지난 완료 접기」 가 이것으로 센다. 도구가 안 찍으면 만든 날로 세어져
    8일 전에 만든 카드가 오늘 끝나자마자 접혔다(개발3 2026-10-03 · 카드 199장 중 셋만 있었다)."""
    t["updatedAt"] = int(time.time() * 1000)


# ── 명령들 ───────────────────────────────────────────────────
LOOP_LINE = re.compile(r"끝의 정의 대조 — \s*(전체\s*)?(\d+)\s*중\s*(\d+)(\s*채움)?(?:\s*·\s*못 잼\s*(\d+))?")
LOOP_PART = re.compile(r"(전체\s*)?(\d+)\s*중\s*(\d+)(\s*채움)?")   # 꼴은 「전체 <수> 중 <수> 채움」(우리말 차례) · 「전체」 · 「채움」 낱말이 없으면 옛 꼴(<채운 수> 중 <전체 수>)로 읽음


def loop_numbers(m):
    """대조 토막 → (채운 수, 전체 수) — 「전체 … 채움」 이면 앞이 전체 · 없으면 옛 꼴(앞이 채운)."""
    a, b = int(m.group(2)), int(m.group(3))
    return (b, a) if (m.group(1) or m.group(4)) else (a, b)
LOOP_MAX = 3                                     # 다시 돌기 문턱 — 「지시받은 일은 끝의 정의를 다 채우고 다 잰 뒤에 끝난다」 2번
UNTIL = re.compile(r"해결될 때까지")


def loop_state(memo):
    """끝의 정의 대조 줄로 본 상태 — None(줄 없음 · 다 참) · ("덜", 덜 찬 줄 수) · ("막힘", 덜 찬 줄 수 — 세 번 넘음 · 「해결될 때까지」 아님)."""
    rows = [m for m in (LOOP_LINE.search(l) for l in (memo or "").splitlines()) if m]
    if not rows:
        return None
    def short(m):
        got, total = loop_numbers(m)
        return got < total or int(m.group(5) or 0) > 0
    if not short(rows[-1]):
        return None
    n = sum(1 for m in rows if short(m))
    if n > LOOP_MAX and not UNTIL.search(memo):
        return ("막힘", n)
    return ("덜", n)

COLUMNS = ("todo", "doing", "review", "done")


ASK_HEAD = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?(묻는 중|답):\s*(.*)$")


MEAS_HEAD = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?(측정 중|측정 끝)\s*:?\s*(.*)$")


def open_measure(memo):
    """끝 줄이 안 붙은 마지막 「측정 중:」 글 — 없으면 None. 꼴은 --measuring 이 만든 「측정 중: <포트> ~<끝 시각>」."""
    left = None
    for ln in memo.split("\n"):
        m = MEAS_HEAD.match(ln)
        if m:
            left = m.group(2).strip() if m.group(1) == "측정 중" else None
    return left


def measures(doc, ports=None):
    """열린 측정 [(재는 세션 — 줄에 없으면 카드 담당, 카드 제목, 포트들, 끝 시각 | None)] — done 열 · 오늘 안 고친 카드 · 끝 시각이 지난 것은 뺀다
    (끝 줄을 잊은 카드가 영영 걸리지 않게 · 메모 줄 시각에 날짜가 없어 카드 updatedAt 의 날로 오늘 것만 센다)."""
    today = time.strftime("%Y-%m-%d")
    hm = time.strftime("%H:%M")
    out = []
    for t in tasks(doc):
        if t.get("column") == "done":
            continue
        txt = open_measure(t.get("memo") or "")
        if txt is None:
            continue
        up = t.get("updatedAt") or t.get("createdAt") or 0
        if time.strftime("%Y-%m-%d", time.localtime(up / 1000)) != today:
            continue
        ps = re.findall(r"\b(8\d{3})\b", txt)
        if ports and not set(ps) & set(ports):
            continue
        m = re.search(r"~\s*(\d{1,2}):(\d{2})", txt)
        end = "%02d:%s" % (int(m.group(1)), m.group(2)) if m else None
        if end and end <= hm:
            continue
        w = re.search(r"재는 세션 (\S+)", txt)
        out.append((w.group(1) if w else (t.get("who") or "?"), t.get("text") or "", ps, end))
    return out


def cmd_measuring_list(ports):
    try:
        doc, _ = read()
    except Unseen as e:
        print("보드를 못 봤다(%s) — 열린 측정 못 셈" % e)
        return 2
    got = measures(doc, ports)
    if not got:
        print("열린 측정 없음%s" % ((" — 포트 " + " · ".join(ports)) if ports else ""))
        return 0
    for who, text, ps, end in got:
        print("  측정 중 · %s · 포트 %s · 끝 %s · %s" % (who, " · ".join(ps) or "모름", end or "모름", text[:60]))
    return 1


def open_question(memo):
    """답이 안 붙은 마지막 「묻는 중:」 — tools/현황판.py 의 묻는중() 과 같은 셈(줄 앞만 · 시각은 건너뜀)."""
    left = None
    for ln in memo.split("\n"):
        m = ASK_HEAD.match(ln)
        if m:
            left = m.group(2).strip() if m.group(1) == "묻는 중" else None
    return left


def cmd_note(key, line, sub, done, column=None, assign=None, title=None, rank=None, tag=None, kind=None, work=None):
    """assign — 제목의 [담당] 을 바꾼다 (2026-10-02 · 개발2 가 가름). 전에는 [미배분] 카드를 받아 일해도 제목 라벨을 바꿀 길이
    없어 메모에만 담당을 적었고, 그래서 ① post-commit 이 해시를 엉뚱한 카드에 (추정)으로 적고 ② 그 세션에 다른 doing 카드가
    없으면 배정받고도 커밋 게이트에 막혔다. mine() 은 제목만 본다 — 메모의 담당 줄까지 보면 「누구 것인가」 가 두 곳이 된다."""
    moved = {}

    def change(doc):
        hits = [t for t in tasks(doc) if card_hit(t, key)]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), key))
        t = hits[0]
        before_t = json.dumps(t, sort_keys=True)
        if column in ("review", "done") and not FORCE:
            left = [x for x in (t.get("subs") or []) if not x.get("done")]
            if left:
                # 값 없는 --done 은 열 옮기기다 — 하위를 닫으려다 값을 빼먹으면 카드가 통째로 done 이 된다
                # (주식페이지_개발 지적). 안 끝난 하위가 있으면 되묻는다.
                sys.exit("하위 항목 %d개가 안 끝났는데 열을 %s 으로? 하위 닫기는 --done \"<하위 일부>\" · 정말 옮기려면 --force"
                         % (len(left), column))
        if column == "doing" and t.get("column") != "doing":
            branch_two(t)                       # 갈림 ② — 만드는 카드 첫 줄에 그림 「응」 시각
        if assign is not None and (assign.strip() or "") not in ("", "미배분") and not t.get("way") and not WAY_GIVEN:
            branch_note("갈림 ① — 배분하는 카드에 종류 칸이 없습니다 · `--way 1|2`(그림 듦 · 그림 없음)를 함께 주십시오", soft=True)
        if column == "doing" and t.get("column") != "doing" and not t.get("work") and not work \
                and NO_WORK_LINE not in (t.get("memo") or ""):
            need_work(None, "진행으로 옮기는 카드(--doing)")   # 업무 칸이 비면 그 업무 룰이 안 실린다(판 30-4 6장 · qa 12-09 진행 여덟 중 하나)
        if assign is not None:
            new_label = assign.strip() or label_of(session_name())
            if not new_label:
                sys.exit("담당을 못 정한다 — `--assign <담당>` 으로 주십시오")
            # 담당은 칸(who)이다 — 2026-10-03 에 옛 카드 제목의 대괄호를 뺐다. 대괄호가 남은 카드는 그것도 함께 고친다
            m = LABELS.match(t.get("text", ""))
            old_label = who_of(t)
            if new_label != "미배분" and not t.get("work") and NO_WORK_LINE not in (t.get("memo") or ""):
                need_work(work, "배분(--assign)")
            if is_taskpriority() and new_label not in ("미배분", own_label(session_name())) \
                    and not assigned_ok(line, t.get("memo") or ""):
                sys.exit(ASSIGN_HOW + " — `--assign <담당> \"%s — 재권님 「…」\"`" % ASSIGNED_MARK)
            if old_label != new_label:
                if m:
                    t["text"] = "[%s] [%s] %s" % (m.group(1), new_label, t["text"][m.end():].strip())
                    t.setdefault("tag", m.group(1).strip())
                t["who"] = new_label
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 담당 [%s] → [%s]" % (now(), old_label, new_label)
                moved["assign"] = (old_label, new_label)
                if t.get("column") == "todo" and not column:
                    moved["hint"] = "열은 todo 그대로 — 지금 시작하면 `--doing` 을 함께(게이트는 doing 만 본다)"
            elif not (line or sub or done or column):
                sys.exit("담당이 이미 [%s] 라 바꿀 것이 없다 — 보드에 쓰지 않는다" % new_label)
        if title:
            # 제목 바꾸기 — 「[갈래] [담당]」 은 그대로 두고 뒤쪽 「무엇」 만 바꾼다. 제목은 게이트·현황판이 담당을 읽는 자리라
            # 라벨까지 손으로 바꾸게 두지 않는다(라벨은 --assign). 2026-10-02 개발1 「5분봉 5일치 → 10일」 에서 길이 없었다
            m = LABELS.match(t.get("text", ""))
            head = "[%s] [%s] " % (m.group(1), m.group(2).strip()) if m else ""   # 대괄호가 남은 옛 카드만
            if m:                               # 옛모양 카드면 칸도 채운다(qa)
                t.setdefault("tag", m.group(1).strip())
                t.setdefault("who", m.group(2).strip())
            rest = LABELS.sub("", title.strip()) if LABELS.match(title.strip()) else title.strip()
            old_t = t.get("text", "")
            t["text"] = head + rest
            if t["text"] != old_t:
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 제목 「%s」 → 「%s」" % (now(), old_t[len(head):][:60], rest[:60])
                moved["title"] = rest
        if tag:
            # 갈래 바꾸기 — 칸과 제목 대괄호를 함께. 26가지를 정한 갈래로 묶을 때 쓴다
            nt = check_tag(tag)
            m = LABELS.match(t.get("text", ""))
            old_tag = t.get("tag") or (m.group(1).strip() if m else "")
            if m:
                t["text"] = "[%s] [%s] %s" % (nt, m.group(2).strip(), t["text"][m.end():].strip())
                t.setdefault("who", m.group(2).strip())
            t["tag"] = nt
            if old_tag != nt:
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 갈래 [%s] → [%s]" % (now(), old_tag, nt)
                moved["tag"] = (old_tag, nt)
        if kind:
            # 일 갈래 칸 — 훅 · 현황판 · 지시 대조가 같은 값을 읽는다(「일은 셋으로 가른다」 1번 · 12-08)
            old_k = t.get("kind")
            if old_k != kind:
                t["kind"] = kind
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 갈래 칸 %s → (%s)" % (now(), "(%s)" % old_k if old_k else "없음", kind)
                moved["kind"] = kind
        if work == NO_WORK:
            if NO_WORK_LINE not in (t.get("memo") or ""):
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s %s" % (now(), NO_WORK_LINE)
        elif work:
            # 업무 칸 — 이 카드를 할 때 넣을 업무 룰(.claude/work/<업무>.md · 「업무 룰」 · 12-08)
            old_w = t.get("work")
            if old_w != work:
                t["work"] = work
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 업무 칸 %s → %s" % (now(), old_w or "없음", work)
                moved["work"] = work
        if rank is not None:
            # 재권님이 정한 차례 번호 — 높음·보통·낮음(priority)과 따로 둔다. 「-」 면 지운다
            old_r = t.get("rank") or None
            if old_r != (rank or None):
                t["rank"] = rank or None
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 순번 %s → %s" % (now(), old_r if old_r else "없음", rank if rank else "없음")
                moved["rank"] = rank
        # 끝난 카드에 물음을 적으면 doing 으로 되돌린다 (2026-12-08) — 현황판은 done 카드의 물음을 안 본다.
        # 그날 커밋 훅이 카드를 done 으로 옮긴 바로 뒤 --ask 를 적어 재권님께 물음이 안 보였다(13:41 → 14:2x 재권님이 찾으심)
        to_col = column
        if to_col == "done" and (open_question(t.get("memo") or "") or (line or "").startswith("묻는 중:")):
            print("알림: 답 없는 물음을 든 채 카드를 done 으로 옮깁니다 — 현황판은 끝난 카드의 물음을 안 봅니다. 답을 먼저 --answer 로 적거나 열을 두십시오",
                  file=sys.stderr)          # 알리기만(qa 12-08 덧)
        if not to_col and line and line.startswith("묻는 중:") and t.get("column") == "done":
            to_col = "doing"
            if not t.get("work") and NO_WORK_LINE not in (t.get("memo") or ""):
                # 물음은 막지 않는다(막으면 물음이 안 적힘) — 업무 칸 빈 채 진행으로 되살아남만 알린다(qa 시뮬 12-10)
                print("알림: 업무 칸이 빈 카드가 물음으로 진행에 되살아납니다 — `--work <업무>` 를 따로 적어 주십시오", file=sys.stderr)
        if to_col and t.get("column") != to_col:
            moved["from"], moved["to"] = t.get("column"), to_col
            t["column"] = to_col
            t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 열 %s → %s" % (now(), moved["from"], to_col)
        moved["card"] = (t.get("text") or "", who_of(t), t.get("column"), t.get("work"), t.get("way"), t.get("tag"), t.get("memo") or "")
        if line and line.startswith(("묻는 중:", "답:", "뒤에 진행:")):
            # 물음 · 답은 그 카드 담당 세션이 적는다 — 남의 카드에 물음을 걸면 그 세션 줄이 「답 기다림」 이 된다(qa 2026-10-14)
            mine_label = label_of(session_name())
            design_ask = is_taskpriority() and t.get("work") == "디자인"   # 그림 물음 · 「응」 은 작업우선순위가 그림 카드에 적는다(룰북 디자인일흐름 「디자인 일 흐름 — 4~13번」 7번)
            if who_of(t) and mine_label and who_of(t) != mine_label and not design_ask:
                sys.exit("남의 카드(담당 %s)입니다 — 물음 · 답 · 뒤에 진행은 담당 세션이 적습니다. 그 세션에 알리십시오" % who_of(t))
            opened = open_question(t.get("memo") or "")
            if line.startswith("답:") and not opened:
                sys.exit("열린 「묻는 중:」 줄이 없습니다 — 물은 것이 없는 답은 적지 않습니다(--ask 로 먼저 물음을 적으십시오)")
            if line.startswith("묻는 중:") and opened:
                # 판은 마지막 물음 하나만 본다 — 둘째를 걸면 앞 물음이 답 없이 판에서 빠진다(qa 2026-10-14)
                sys.exit("이 카드에 답 안 받은 물음이 있습니다 — 「%s」. 답을 먼저 --answer 로 적거나, 물음을 하나로 합쳐 주십시오" % opened[:60])
        if line:
            t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s %s" % (now(), line)
            if line.startswith("묻는 중:"):
                t[ASKED_KEY] = time.strftime("%Y-%m-%d %H:%M")   # 메모 줄엔 시각만 — 날을 가르는 칸(현황판이 오늘 우선 표 단 때와 견줌)
            elif line.startswith("답:"):
                t.pop(ASKED_KEY, None)
                # 열린 물음이 하나면 답 글과 맞는지 안 보고 닫는다 — 닫는 물음을 되비춰 다른 물음의 답이면 그 자리에서 보이게
                print("닫는 물음: 「%s」\n  ← %s\n  다른 물음의 답이면 바로 정정 줄을 적고 --ask 로 그 물음을 다시 여십시오" % (opened[:120], line[:80]))
            for g in last_commit_blocks(t.get("memo") or "", line):
                t["memo"] = t["memo"].rstrip() + "\n  %s %s" % (now(), g)
                print("알림: 「마지막 커밋」 해시의 통과 줄이 덜 차 걸림으로 적었습니다 — %s" % g)
        if sub:
            t.setdefault("subs", []).append({"id": "s%d" % int(time.time() * 1000), "done": False, "text": sub})
        if done:
            for s in t.get("subs", []):
                if done in s["text"] and t.get(TODAY_KEY):
                    cmd_sub_work_done(s, own_label(session_name()))   # 오늘 우선 하위는 작업 끝만 — 끝은 검증 칸이 차야 · 강제 라벨 안 거침(qa 시뮬 12-10)
                elif done in s["text"]:
                    s["done"] = True
                    if not s["text"].startswith("[됨]"):
                        s["text"] = "[됨] " + s["text"]
        if json.dumps(t, sort_keys=True) != before_t:
            touch(t)
    apply(change)
    print("보드 저장됨", now(), ("· 열 %s → %s" % (moved["from"], moved["to"])) if "from" in moved else "",
          ("· 담당 [%s] → [%s]" % moved["assign"]) if "assign" in moved else "",
          ("· 갈래 [%s] → [%s]" % moved["tag"]) if "tag" in moved else "",
          ("· 순번 %s" % (moved["rank"] or "지움")) if "rank" in moved else "")
    if "hint" in moved:
        print("  " + moved["hint"])
    return moved.get("card")


LAST_COMMIT = re.compile(r"마지막 커밋 ([0-9a-f]{7,40})")
PASS_LINE = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)*검수 통과\((?P<who>qa|개념정의)\)\s*(?P<head>[^—]*)—(?P<rest>.*)$", re.M)
PASS_HEX = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])")   # 「—」 앞 해시 전부(묶음 a+b · 괄호 · 뒤 시각) — 옮기기 문턱 셈과 같은 자리
FULLNESS = re.compile(r"전체 (\d+) 중 (\d+) 채움")
FULLNESS_OLD = re.compile(r"끝의 정의 (\d+) 중 (\d+)")   # 「전체」 낱말 없는 옛 줄은 「채운 중 전체」(루프 룰 1번)
NOT_MEASURED = re.compile(r"못 잼 ([1-9]\d*)")


def last_commit_blocks(memo, line):
    """「마지막 커밋 <해시>」 줄이 있는 해시의 통과 줄이 덜 찼으면(전체 N 중 M 채움 · M<N 또는 못 잼 1 이상) 걸림 줄을 낸다.
    새 줄이 통과 줄이면 그 줄만 · 새 줄이 「마지막 커밋」 줄이면 그 해시의 앞 통과 줄을 다시 센다(룰북 디자인일흐름 「검수 보완」 7번).
    중간 커밋(마지막 커밋 줄 없음)은 덜 참만으로 걸지 않는다. 이미 같은 해시 걸림 줄이 그 뒤에 있으면 다시 안 적는다."""
    lasts = set(LAST_COMMIT.findall(memo + "\n" + line))   # 새 줄이 「마지막 커밋」 줄이어도 센다
    if not lasts:
        return []
    same = lambda a, b: a.startswith(b) or b.startswith(a)
    cands = []                                   # (통과 줄 맞춤, 그 줄 해시 하나)
    m = PASS_LINE.search(line)
    if m:
        cands = [(m, x) for x in PASS_HEX.findall(m.group("head"))]
    elif LAST_COMMIT.search(line):
        h = LAST_COMMIT.search(line).group(1)
        cands = [(x, y) for x in PASS_LINE.finditer(memo) for y in PASS_HEX.findall(x.group("head")) if same(y, h)]
    out = []
    for c, h in cands:
        if not any(same(h, l) for l in lasts):
            continue
        f = FULLNESS.search(c.group("rest"))
        if f:
            short = int(f.group(2)) < int(f.group(1))
        else:
            fo = FULLNESS_OLD.search(c.group("rest"))
            short = bool(fo) and int(fo.group(1)) < int(fo.group(2))
            f = fo
        nm = NOT_MEASURED.search(c.group("rest"))
        if not (short or nm):
            continue
        if re.search(r"검수 걸림\([^)]+\) %s — 「검수 보완」 7번" % re.escape(h), memo.split(c.group(0).strip())[-1]):
            continue
        why = (f.group(0) if short else "") + (" · " if short and nm else "") + (nm.group(0) if nm else "")
        # 걸림 줄은 통과 줄을 낸 검수자 이름으로 — 누가 다시 통과 줄을 적어야 하나가 보이게(옮기기 문턱은 이 꼴과 「(막음)」 꼴을 다 센다)
        out.append("검수 걸림(%s) %s — 「검수 보완」 7번 마지막 커밋인데 끝의 정의 덜 참(%s · 그 통과 줄을 도구가 걸림으로)" % (c.group("who"), h, why))
    return out


NO_WORK = "없음"            # 업무를 못 고르는 카드(메모 · 홀딩 · 운영) — 칸에 안 넣고 메모에 「업무 없음」 한 줄
NO_WORK_LINE = "업무 없음(메모 · 홀딩 · 운영)"
ASSIGNED_MARK = "배분(작업우선순위)"   # 이어 가기 훅(hook-keep-going ASSIGNED)이 다음 카드를 이 줄로 센다
# 배분 줄 꼴 한 곳 — 이어 가기 훅도 이것을 쓴다(두 벌 안 둠) · 줄머리 + 재권님 말씀 토막 | 지시 줄 없음 출처(구멍 3 · 문안 temp/개념정의-배분줄토막.md)
ASSIGNED_LINE = re.compile(r"^\s*(?:\d\d:\d\d\s+)*배분\(작업우선순위\)\s*—\s*재권님[^\n]*「[^」\n]", re.M)   # 빈 따옴표 「」 는 토막 아님(qa 덧)
ASSIGNED_NOORDER = re.compile(r"^\s*(?:\d\d:\d\d\s+)*배분\(작업우선순위\)\s*—\s*지시 줄 없음:\s*\S", re.M)
ORDER_QUOTE = re.compile(r"재권님[^「\n]{0,40}「")    # 카드 메모의 재권님 원문 줄(「재권님 「…」」 · 「재권님(창) 「…」」)
ASSIGN_HOW = ("배분 줄에 재권님 말씀 토막이 없습니다 — 「%s — 재권님 「<원문>」(시각 · 창)」 꼴로 적으십시오(장부 줄에서 옮김) · "
              "말씀 없이 나누는 카드면 「%s — 지시 줄 없음: <어디서>」" % (ASSIGNED_MARK, ASSIGNED_MARK))


def assigned_ok(line, memo=""):
    """배분 줄이 꼴에 맞나 — 줄이 재권님 말씀 토막 · 지시 줄 없음 출처 꼴이거나, 카드 메모에 이미 재권님 원문 줄이 있으면 참."""
    line = line or ""
    return bool(ASSIGNED_LINE.search(line) or ASSIGNED_NOORDER.search(line) or (memo and ORDER_QUOTE.search(memo)))


def work_names():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import work_rules
    return work_rules.names()


def need_work(work, where):
    """업무 칸 값 확인 — 없으면 업무 목록을 보이고 멈춘다(2026-12-09 재권님 「업무칸 적을때 훅이나 스킬로 정의되어야 해. 그래야 안까먹지 않을까?」).
    NO_WORK 는 받는다 · 목록 밖 이름은 막는다."""
    names = work_names()
    if work is None:
        sys.exit("%s 에는 업무 칸이 있어야 합니다 — `--work <업무>` · 고를 것: %s · 못 고르면 `--work %s`(메모 · 홀딩 · 운영)"
                 % (where, " · ".join(names), NO_WORK))
    if work != NO_WORK and work not in names:
        sys.exit("--work 는 업무 이름 하나 — %s · 또는 %s (.claude/work/<업무>.md)" % (" · ".join(names), NO_WORK))


def cmd_new(text, line, todo, work=None):
    label = label_of(session_name())
    if not label:
        sys.exit("세션 이름을 못 얻어 담당 라벨을 못 붙인다 — 보드 문제가 아니다. `--label <담당>` 으로 주십시오")
    m = re.match(r"^\s*(\[[^\]]+\])\s*(.*)$", text)
    if not m:
        sys.exit("카드 제목은 「[갈래] 무엇」 모양이어야 한다")
    tag = check_tag(m.group(1)[1:-1].strip())
    rest = m.group(2).strip()
    m2 = re.match(r"^\[([^\]]+)\]\s*(.*)$", rest)
    if m2:                                  # 「[갈래] [담당] 무엇」 으로 줬으면 그 담당을 쓴다 — 담당이 두 번 들어갔다(qa)
        label, rest = m2.group(1).strip(), m2.group(2).strip()
    full = "[%s] [%s] %s" % (tag, label, rest)   # 알리는 글에만 — 카드 제목에는 대괄호를 안 넣는다(2026-10-03)
    if label != label_of(session_name()):
        todo = True                         # 남의 담당 · [미배분] 으로 만든 카드는 todo — doing 이면 그 세션 게이트를 대신 연다(qa)
    if label == "미배분" and work is None:
        print("알림 — [미배분] 카드에 업무 칸이 없습니다 · 배분할 때(--assign) 채웁니다")
    else:
        need_work(work, "카드 만들기")
    if is_taskpriority() and label != own_label(session_name()) and label != "미배분" and not assigned_ok(line):
        sys.exit("작업우선순위가 남의 카드를 만들 때 — " + ASSIGN_HOW + "(이어 가기 훅이 그 줄로 다음 카드를 셉니다)")
    if work == NO_WORK:
        line = (line + " · " if line else "") + NO_WORK_LINE

    if label != own_label(session_name()) and label != "미배분" and not WAY_GIVEN:
        branch_note("갈림 ① — 새로 배분하는 카드에 종류 칸이 없습니다 · `--way 1|2`(그림 듦 · 그림 없음)를 함께 주십시오")
    if not todo:
        branch_two({"memo": line or ""})        # 새 카드를 곧장 진행으로 만들 때도 갈림 ②(qa 시뮬 — --new 길이 셈을 안 탔음)

    def change(doc):
        same = [t for t in tasks(doc) if t.get("text") == rest and t.get("column") != "done"]
        if same and not FORCE:         # 제목이 글자까지 같은 열린 카드가 있으면 안 만든다 — 두 장이면 제목으로 못 고름(구멍 26)
            sys.exit("같은 제목의 열린 카드가 있습니다 — 그 카드를 쓰십시오: %s(번호 %s · %s · %s) · 정말 따로면 제목을 바꾸거나 --force"
                     % (rest, same[0].get("id"), same[0].get("who"), same[0].get("column")))
        ms = int(time.time() * 1000)
        tasks(doc).append({"id": "t%dr" % ms, "text": rest, "column": "todo" if todo else "doing",
                           "subs": [], "links": [], "due": "", "priority": "normal", "createdAt": ms,
                           "tag": tag, "who": label, "updatedAt": ms,
                           "memo": "  %s %s" % (now(), line) if line else ""})
        if work and work != NO_WORK:
            tasks(doc)[-1]["work"] = work
    apply(change)
    print("카드 만듦:", full)


TODO_SHOW = 15     # 내 카드 보기에 보일 할 일 카드 수(나중에 만든 것부터) — 넘치면 보드 화면에서


def commit_gate_reread(err):
    """커밋 문턱이 보드를 못 봤을 때 — 한 번 다시 읽고 · 재시작 표시가 서 있으면 보드가 돌아올 때까지 기다려 다시 읽는다.
    그래도 못 읽으면 엄격(hook_guard.STRICT)일 때 막음 글 · 훅 고장 기록 한 줄 → None · 엄격이 꺼져 있으면 옛 꼴(지나감) → False.
    루트 「총칙 — 일하는 절차」 막는 훅 고장 줄 — git 훅도 같은 꼴."""
    time.sleep(0.3)
    try:
        return read()[0]
    except Unseen:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        spec = importlib.util.spec_from_file_location("restart_window_g", os.path.join(here, "restart-window.py"))
        rw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rw)
        w = rw.active()
    except Exception:          # 표시를 못 읽으면 표시 없음으로 본다
        rw, w = None, None
    if w and rw is not None and 8765 in (w.get("ports") or []):   # 보드 자리(8765) 재시작 표시만 기다림 — 감싸개 BOARD_PORT 와 같은 셈
        print("재시작 중 — 보드가 돌아올 때까지 기다립니다(고장 아님)")
        if rw.wait_board() == 0:
            try:
                return read()[0]
            except Unseen:
                pass
    try:
        sys.path.insert(0, here)
        import hook_guard
        strict = hook_guard.STRICT
    except Exception:          # 감싸개를 못 읽으면 엄격으로 본다(룰 — 못 읽으면 멈춤)
        hook_guard, strict = None, True
    if not strict:
        print("보드를 못 봤다(%s) — 엄격이 꺼져 있어 막지 않는다" % err)
        return False
    try:
        root = hook_guard.log_root() if hook_guard else os.path.dirname(here)   # 세션 폴더에서 멈춰도 개발 폴더 logs 한 곳에 — 작업우선순위 읽기 훅이 그곳을 봄
        with open(os.path.join(root, "logs", "hook-dead.log"), "a", encoding="utf-8") as f:
            f.write("%s %s 훅 고장 — 커밋 전 카드 문턱 · 보드 못 읽음 · 이벤트 git pre-commit\n" % (time.strftime("%Y-%m-%d %H:%M"), label_of(session_name()) or "?"))
    except OSError:
        pass
    print("✗ 보드를 못 읽어 커밋을 멈춥니다(%s) — 8765 가 떠 있는지 보십시오 · 작업우선순위에 알림이 갑니다" % err)
    print("   급히 넘겨야 하면 `git commit --no-verify` — 넘긴 까닭을 카드에 한 줄")
    return None


def cmd_mine(gate=None):
    label = label_of(session_name())
    if not label:
        # 「보드가 안 답한다」(밖의 사정 → 통과) 와 「이름을 못 얻었다」(우리 도구의 결함) 를 가른다
        # (2026-10-01 · 홈페이지_정리 지적). 뒤쪽까지 통과시키면 고장이 영영 안 드러난다.
        # 세션 밖(사람이 터미널에서)은 세션 id 자체가 없으므로 통과한다.
        if not os.environ.get("CLAUDE_CODE_SESSION_ID") and not os.environ.get("HERDR_PANE_ID"):
            print("세션 밖(사람 손)이라 카드 검사를 건너뛴다")
            return 0 if gate else 2
        print("✗ 세션 이름을 못 얻었다 — **보드 문제가 아니라 도구 쪽 결함이다.** 카드가 안 생기는 세션이 되므로 막는다.")
        print("   `herdr agent list` 의 agent_session.value 와 `echo $CLAUDE_CODE_SESSION_ID` 를 대보십시오.")
        print("   넘기려면 `--label <담당>` 또는 KJC_BOARD_LABEL=<담당> — 그리고 개념정의에 알린다")
        return 1 if gate else 2
    try:
        doc, _ = read()
    except Unseen as e:
        if gate != "commit":
            print("보드를 못 봤다(%s) — 막지 않는다. 카드는 보드가 돌아오면 적는다" % e)
            return 0 if gate else 2
        doc = commit_gate_reread(e)
        if doc is None:
            return 1
        if doc is False:
            return 0                    # 엄격이 꺼져 옛 꼴 — 보드를 못 보면 지나감
    cards = mine(doc, label)
    if gate and not cards and today_work(doc, label):
        return 0                        # 오늘 우선 하위를 작업으로 받은 세션 — 그 하위가 이 세션의 진행 일(구멍 14)
    todo = [] if gate else [t for t in tasks(doc) if who_of(t) == label and t.get("column") == "todo"]
    if todo:
        # 배분받은 할 일 카드도 보인다 — 「카드 받은 거 해」 에 세션이 찾을 길(qa 재생 12-09 · 안 하던 세션이 todo 를 못 찾고 멈춤)
        print("[%s] 할 일(todo) %d장 — 시작하면 `python3 tools/board-card.py \"<제목 일부>\" --doing`(업무 칸이 있으면 그 업무 룰이 실린다):" % (label, len(todo)))
        for t in todo[-TODO_SHOW:]:
            print("  ○ %s%s" % (t.get("text", ""), " · 업무 " + t["work"] if t.get("work") else ""))
    if not cards:
        print("[%s] 의 doing 카드가 보드에 없다 — 카드 먼저:" % label)
        print("    python3 tools/board-card.py --new \"[갈래] 무엇\" \"무엇을 왜\" --work <업무>")
        return 1
    print("[%s] 진행(doing):" % label if todo else "", end="\n" if todo else "")
    for t in cards:
        print("  ·", t["text"])
    return 0


def cmd_commit(dry):
    label = label_of(session_name())
    g = lambda *a: subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout.strip()
    h, subject, branch = g("rev-parse", "--short", "HEAD"), g("log", "-1", "--format=%s"), g("rev-parse", "--abbrev-ref", "HEAD")
    if not label:
        print("  보드: 세션 이름을 못 얻어 카드에 못 적었다 (%s)" % h)
        return 0
    words = lambda s: {w for w in re.split(r"[\s·—\-:,.()「」『』\[\]/]+", s) if len(w) >= 2}
    sw = words(subject)
    # **커밋 메시지에 「카드: <제목 일부>」 줄이 있으면 그 카드다** (2026-10-03) — 낱말 겹침은 짐작이라
    # 가운뎃점 제목(「주·월·년봉」 → 한 글자가 빠져 「년봉」 하나만 남는다)에서 엉뚱한 카드를 골랐다.
    body = g("log", "-1", "--format=%B")
    if re.search(r"(?m)^\(cherry picked from commit [0-9a-f]{7,40}\)\s*$", body):   # git 이 붙이는 줄 꼴만 — 메시지 본문에 그 글자를 인용한 커밋은 안 거름
        # 짝 꼬리 커밋(창구가 메인 쪽 가지로 옮긴 사본)은 적지 않는다 — 원래 해시가 이미 그 카드에 있고, 낱말이 겹치면
        # 창구 진행 카드에 적혀 개발 서버 가지라 그 카드를 끝으로 옮길 수 있었다(판 30-4 4-2 · 창구 검토)
        print("  보드: 짝 꼬리 커밋이라 카드에 안 적음 (%s)" % h)
        return 0
    named = ""
    for ln in body.splitlines():
        mm = re.match(r"^\s*카드\s*[:：]\s*(\S.*)$", ln)
        if mm:
            named = mm.group(1).strip()

    picked = {}

    def change(doc):
        cards = mine(doc, label)
        if named:
            hit = [t for t in tasks(doc) if named in t.get("text", "") and t.get("column") != "done"]
            if len(hit) == 1:
                cards, forced = hit, True
            else:
                picked["skip"] = (("「카드: %s」 에 열린 카드가 %d개 걸렸다 — 더 좁혀 적거나 손으로 적으십시오" % (named, len(hit))) if hit
                                  else ("「카드: %s」 에 열린 카드가 없다(완료 카드에만 걸리거나 제목이 다르다) — 손으로 적으십시오" % named))
                return
        else:
            forced = False
        if not cards:
            raise Unseen("[%s] 의 doing 카드가 없다" % label)
        best, score, tie = None, 0, False
        for t in cards:
            body = LABELS.sub("", t["text"])
            # **부분 문자열로 센다 — 조사 때문에 「카드」↔「카드를」·「훅」↔「훅이」 가 다른 낱말로
            # 세어져 거의 늘 (추정) 이 됐다** (2026-10-01 · 주식페이지_개발1 이 찾음. 자동 기록 다섯 중
            # 셋이 추정, 둘은 엉뚱한 카드). 카드 낱말이 제목 안에, 제목 낱말이 카드 안에 들어 있으면 겹친 것.
            n = len({w for w in words(body) if w in subject} | {w for w in sw if w in body})
            if n > score:
                best, score, tie = t, n, False
            elif n == score and n:
                tie = True
        guess = ""
        if forced:
            best = cards[0]
        elif score < 2 or tie:
            # **카드가 여럿이면 짐작하지 않는다** (2026-10-03) — 「가장 최근 카드」 로 짐작해 하루 네 번 엉뚱한 카드에
            # 적었다(개발3). 엉뚱한 카드에 해시가 남으면 post-merge 가 그 카드를 done 으로 옮길 수 있다.
            # 하나뿐일 때만 (추정) 으로 적는다 — 열은 안 옮긴다.
            if len(cards) > 1:
                picked["skip"] = ("진행중 카드가 %d장이라 어느 카드인지 못 골랐다 — 커밋 메시지에 「카드: <제목 일부>」 줄을 넣거나 손으로:\n"
                                  "        python3 tools/board-card.py \"<카드 제목 일부>\" \"커밋 %s %s\"" % (len(cards), h, subject[:40]))
                return
            best = cards[0]
            guess = "(추정) "
        picked["text"] = best["text"]
        picked["guess"] = guess
        subs = best.get("subs") or []
        left = [x for x in subs if not x.get("done")]
        # 열 — **낱말이 겹쳤을 때만** 옮긴다. (추정) 이면 메모만 적고 열은 안 옮긴다 (2026-10-01 15:2x 지시).
        # 전에는 「그 세션 카드가 하나뿐」 도 확신으로 쳤는데, 그 하나가 다른 일의 카드일 수 있다.
        sure = not guess
        if forced and who_of(best) != label:
            sure = False                        # 「카드:」 로 남의 카드를 가리켰으면 메모만 — 남의 열은 안 옮긴다(qa)
            guess = "(%s 의 커밋) " % label
            picked["guess"] = guess
        tail = ""
        if left:
            tail = " · 남은 항목 %d" % len(left)
        elif sure and best.get("column") == "doing" and open_question(best.get("memo") or ""):
            tail = " · 열린 물음이 있어 열 그대로"      # done 으로 가면 현황판 「재권님이 하실 것」 에서 숨는다(12-08 되풀이 막기 카드 12:11 물음)
        elif sure and best.get("column") == "doing" and loop_state(best.get("memo") or ""):
            tail = " · 끝의 정의 덜 참 — 열 그대로"   # 「지시받은 일은 끝의 정의를 다 채우고 다 잰 뒤에 끝난다」
        elif sure and best.get("column") == "doing":
            to = "review"                       # 개발 서버 직행도 검수 칸 — 룰 · 도구는 qa 시뮬 통과 뒤 --sweep 이 done(「검수해」 정의 표 셋째 줄 · 구멍 8)
            best["column"] = to
            tail = " · 열 doing → %s" % to
            picked["moved"] = to
        best["memo"] = (best.get("memo") or "").rstrip() + "\n  %s %s커밋 %s %s · %s%s" % (now(), guess, h, subject, branch, tail)
        touch(best)

    if dry:
        try:
            doc, _ = read()
            change(doc)
            if "skip" in picked:
                print("  (시험) 카드에 안 적는다 — " + picked["skip"])
            else:
                print("  (시험) 적을 카드:", picked["guess"] + picked["text"], ("→ " + picked["moved"]) if picked.get("moved") else "")
        except Unseen as e:
            print("  (시험) 보드에 못 적는다:", e)
        return 0
    try:
        apply(change)
        if "skip" in picked:
            print("  보드: 카드에 안 적었다 — " + picked["skip"])
        else:
            print("  보드: %s%s ← %s%s" % (picked["guess"], picked["text"], h, (" · 열 → " + picked["moved"]) if picked.get("moved") else ""))
    except Unseen as e:
        print("  보드에 못 적었다(%s) — 돌아오면 손으로: python3 tools/board-card.py \"<카드>\" \"커밋 %s %s · %s\"" % (e, h, subject, branch))
    return 0


# 마지막 「커밋 …」 줄 뒤에 이 꼴이 아닌 메모(「남은 것: …」)가 붙었으면 일이 이어지는 카드다 — 쓸지 않는다
# (qa 12-03 시뮬 — 쓸기 148 중 넷이 그 꼴 · board-stale (ㄷ) 과 같은 거르기) · qa 시뮬 맞음 줄은 룰 · 도구 직행 카드의 검수 줄(「검수해」 정의 표 셋째 줄)
REVIEW_TAIL = re.compile(r"검수 (통과|걸림)|확인\(작업우선순위\)|열 \w+ → \w+|^\s*(\d{1,2}:\d{2}\s+)?답:|qa (다시 )?시뮬[^\n]*맞음")
SWEEP_PASS = re.compile(r"검수 통과|qa (다시 )?시뮬[^\n]*맞음")
SWEEP_FAIL = re.compile(r"검수 걸림")


def unfinished(t):
    """카드가 아직 안 끝났나 — 남은 하위 항목 · 끝의 정의 덜 참(loop_state) · 마지막 커밋 줄 뒤 「더 옴」 · 「남은 항목」 이면 True(끝남으로 옮기는 세 자리가 같이 씀)."""
    memo = t.get("memo") or ""
    if any(not x.get("done") for x in (t.get("subs") or [])):
        return True
    if loop_state(memo):
        return True
    last = [x for x in memo.splitlines() if re.search(r"커밋 [0-9a-f]{7,40}\b", x)
            and "(추정)" not in x and "의 커밋)" not in x and not SWEEP_PASS.search(x) and not SWEEP_FAIL.search(x)
            and "확인(작업우선순위)" not in x]          # 만든 쪽 커밋 줄만 — 창구 짝 줄 · 검수 · 대조 줄이 「더 옴」 을 덮지 않게(qa 8b54ce0 걸림)
    return bool(last) and bool(re.search(r"남은 항목 [1-9]|더 옴", last[-1]))


def own_commits(memo):
    """카드가 든 제 커밋 해시 — 「(추정) 커밋 X」 · 「(누구 의 커밋) 커밋 X」 줄은 뺀다(엉뚱한 카드에 적힌 남의 커밋일 수 있어 · qa 시뮬 10-03)."""
    return sorted({h for ln in (memo or "").splitlines() if "(추정)" not in ln and "의 커밋)" not in ln
                   for h in re.findall(r"커밋 ([0-9a-f]{7,40})\b", ln)})


def after_last_commit(memo):
    """마지막 「커밋 …」 줄 뒤의 메모 줄들 — 커밋 줄이 없으면 None."""
    ls = [x for x in (memo or "").splitlines() if x.strip()]
    last = max((i for i, x in enumerate(ls) if re.search(r"커밋 [0-9a-f]{7,40}\b", x)), default=None)
    return None if last is None else ls[last + 1:]


def _touches_served(h):
    """그 커밋이 서비스에 닿는 파일을 담았나 — 셈은 옮기기 문턱(tools/deploy-gate.py served) 한 곳 · 못 읽으면 True(닿는 쪽으로 봐 메인 옮김을 기다림)."""
    try:
        spec = importlib.util.spec_from_file_location("deploy_gate", os.path.join(os.path.dirname(os.path.abspath(__file__)), "deploy-gate.py"))
        dg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dg)
        names = subprocess.run(["git", "show", "--name-only", "--format=", h], capture_output=True, text=True).stdout.split()
        return any(dg.served(n) for n in names)
    except Exception:
        return True


def cmd_sweep(dry):
    """검수 칸 쓸기(구멍 8) — 머지가 없어도 돈다: 적힌 제 커밋이 다 개발 서버(main)에 있고 · 마지막 커밋 뒤 줄이 검수 · 열 줄뿐이고 ·
    그 가운데 마지막 판정이 통과(검수 통과 · qa 시뮬 맞음)이고 · 서비스에 닿는 커밋은 메인(service)에도 들었고 · 열린 물음이 없으면 done.
    룰팀 직행 커밋은 main 에 합치는 머지가 없어 --merged 쓸기가 안 돌았다(12-11 qa 잼 · 검수 칸 27 중 4)."""
    g = lambda *a: subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout
    CP = re.compile(r"\(cherry picked from commit ([0-9a-f]{7,40})\)")
    picked = {b: {m[:7] for m in CP.findall(g("log", "-n", "3000", "--format=%B", b))} for b in ("main", MAIN_BRANCH)}

    def has(h, b):
        return h[:7] in picked[b] or subprocess.run(["git", "merge-base", "--is-ancestor", h, b], capture_output=True).returncode == 0

    swept = []

    def change(doc):
        swept.clear()
        for t in tasks(doc):
            memo = t.get("memo") or ""
            own, tail = own_commits(memo), after_last_commit(memo)
            if t.get("column") != "review" or not own or tail is None or open_question(memo) or unfinished(t):
                continue
            if not all(REVIEW_TAIL.search(x) for x in tail):
                continue
            verdict = [x for x in tail if SWEEP_PASS.search(x) or SWEEP_FAIL.search(x)]
            if not verdict or not SWEEP_PASS.search(verdict[-1]):
                continue
            if not all(has(h, "main") for h in own):
                continue
            if any(_touches_served(h) and not has(h, MAIN_BRANCH) for h in own):
                continue
            t["column"] = "done"
            t["memo"] = memo.rstrip() + "\n  %s 적힌 커밋이 다 개발 서버에 있고 마지막 판정 통과(%s) · 쓸기 · 열 review → done" % (now(), ",".join(own))
            touch(t)
            swept.append(t["text"])
    try:
        if dry:
            doc, _ = read()
            change(doc)
        else:
            apply(change)
        print("  보드: %s검수 칸 쓸기 %d" % ("(시험) " if dry else "", len(swept)))
        for m in swept:
            print("     ·", m)
    except Unseen as e:
        print("  보드에 못 적었다(%s) — 돌아오면: python3 tools/board-card.py --sweep" % e)
    return 0


def cmd_merged(dry):
    """main 에 합쳐진 커밋들의 해시가 적힌 review 카드를 done 으로. fast-forward 도 ORIG_HEAD..HEAD 로 잡힌다."""
    g = lambda *a: subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout.strip()
    if g("rev-parse", "--abbrev-ref", "HEAD") != "main":
        return 0
    base = "HEAD@{1}" if g("rev-parse", "-q", "--verify", "HEAD@{1}") else "ORIG_HEAD"   # 머지 직전 자리 — ORIG_HEAD 는 낡아 지난 커밋까지 듦(crosscheck 541 줄 · qa 시뮬 12-10)
    hashes = [x for x in g("log", "--format=%h", base + "..HEAD").split() if x]
    # 옮겨 심은 커밋(cherry-pick -x)은 해시가 바뀌어 세션이 카드에 적은 해시로는 못 찾았다 — 끝났는데 안 닫힌 카드 72(12-03 작업우선순위 잼).
    # 원래 해시도 함께 찾는다 · 쓸기도 「main 에 옮겨 심어진 원래 해시」 를 든 것으로 센다(재권님 「응 해」 12-03 룰 기초 바닥 셋)
    CP = re.compile(r"\(cherry picked from commit ([0-9a-f]{7,40})\)")
    hashes += [m[:7] for m in CP.findall(g("log", "--format=%B", base + "..HEAD"))]
    picked = {m[:7] for m in CP.findall(g("log", "-n", "3000", "--format=%B", "main"))}
    moved, seen, swept = [], set(), []
    inmain = {}

    def in_main(h):
        if h[:7] in picked:
            return True
        # **쓸기(2026-10-13 · 전수 검수 안 1)** — 이번 머지 범위 밖이어도, review 카드에 적힌 커밋이 **전부** main 에
        # 들어 있으면 그 카드는 옮기는 것을 잊은 것이다(「해시 자동」 이전 · 다른 폴더에서 합침 · 머지 때 보드가 죽어 있음).
        # 모르는 해시(지운 가지 · 오타)는 「안 들었다」 로 센다 — 틀리게 done 으로 옮기는 것보다 review 에 두는 게 낫다.
        if h not in inmain:
            inmain[h] = subprocess.run(["git", "merge-base", "--is-ancestor", h, "main"],
                                       capture_output=True).returncode == 0
        return inmain[h]

    def change(doc):
        moved.clear(); seen.clear(); swept.clear()
        for t in tasks(doc):
            memo = t.get("memo") or ""
            hit = [h for h in hashes if h in memo]
            if hit:
                seen.update(hit)
                if t.get("column") == "review" and open_question(memo):
                    continue                    # 열린 물음이 있으면 done 으로 안 옮긴다 — 현황판에서 숨는다(12-08)
                if t.get("column") == "review" and unfinished(t):
                    continue                    # 남은 하위 항목 · 끝의 정의 덜 참 · 「더 옴」 이면 안 닫음(작업우선순위 셈 12-11 — 오늘 손 되돌림 여덟)
                if t.get("column") == "review":
                    t["column"] = "done"
                    t["memo"] = memo.rstrip() + "\n  %s main 에 합쳐짐(%s) · 열 review → done" % (now(), ",".join(hit))
                    touch(t)                    # 머지로 done 이 될 때도 — 안 찍으면 오래된 카드가 바로 접힌다(qa)
                    moved.append(t["text"])
                continue
            if t.get("column") != "review":
                continue
            own = own_commits(memo)
            tail = after_last_commit(memo)
            if tail is not None and not all(REVIEW_TAIL.search(x) for x in tail):
                continue
            if own and all(in_main(h) for h in own) and not open_question(memo) and not unfinished(t):
                t["column"] = "done"
                t["memo"] = memo.rstrip() + "\n  %s 적힌 커밋이 다 main 에 있음(%s) · 쓸기 · 열 review → done" % (now(), ",".join(own))
                touch(t)
                swept.append(t["text"])
    try:
        if dry:
            doc, _ = read()
            change(doc)
        else:
            apply(change)
        tag = "(시험) " if dry else ""
        print("  보드: %s합쳐진 커밋 %d · 카드에 적힌 것 %d · review → done %d · 쓸기 %d" % (tag, len(hashes), len(seen), len(moved), len(swept)))
        for m in moved + swept:
            print("     ·", m)
        miss = [h for h in hashes if h not in seen]
        if miss:
            print("     해시가 어느 카드에도 없는 커밋 %d (해시 자동 이전 것이거나 머지 커밋): %s" % (len(miss), " ".join(miss[:6])))
    except Unseen as e:
        print("  보드에 못 적었다(%s) — 돌아오면: python3 tools/board-card.py --merged" % e)
    return 0


def _rule_titles():
    """룰 문서 절 제목 모음(루트 · .claude 아래 · 플레이북) — 막음 걸림 줄의 「…」 가 정말 룰 절을 가리키나 셀 때."""
    out = []
    top = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 — 작업 폴더가 어디든 같은 범위(qa 시뮬 12-10 · tools/ 에서 부르면 78 · 맨 위면 656)
    for p in [os.path.join(top, "CLAUDE.md"), os.path.join(top, "docs/플레이북.md")] + glob.glob(os.path.join(top, ".claude/**/*.md"), recursive=True):
        try:
            for ln in io.open(p, encoding="utf-8"):
                if ln.startswith("#"):
                    out.append(ln.lstrip("#").strip())
        except OSError:
            pass
    return out


def pointed(line):
    """막음 걸림 줄이 가리킴을 가졌나 — 끝의 정의 토막(전체 N 중 M 채움 · 끝의 정의 N번) · 〔바퀴-번호〕 · 룰 절 제목에 든 「…」.
    아무 「…」 나 세면 화면 글(「저장」 단추)도 가리킴이 된다(qa 시뮬 12-10)."""
    if re.search(r"전체 \d+ 중 \d+ 채움|끝의 정의 \d+\s*번|〔", line):
        return True
    names = re.findall(r"「([^」]{4,})」", line)
    if not names:
        return False
    titles = _rule_titles()
    return any(any(n in t for t in titles) for n in names)



def card_hit(t, key):
    """카드 고르기 셈 한 곳 — 카드 번호(t…r)와 같거나 제목에 key 가 들면 맞음(제목이 글자까지 같은 카드 둘을 번호로 가름 · 구멍 26)."""
    return key == t.get("id") or key in t.get("text", "")

def design_parent(doc, t):
    """디자인 일(만드는 카드)이면 그 카드가 가리키는 그림 카드를, 아니면 None.
    디자인 일 = 메모 첫 줄이 「그림 카드」 낱말과 업무 칸 「디자인」 인 끝나지 않은 다른 카드의 제목(담당 대괄호 뺀 앞 20자 · 6자 이상)을 담은 카드 — 업무 칸으로 가르지 않는다
    (만드는 카드의 업무 칸은 화면고침 등 · 룰북 디자인일흐름 「검수 보완」 2번)."""
    lines = [x.strip() for x in (t.get("memo") or "").split("\n") if x.strip()]
    if not lines:
        return None
    first = lines[0]
    if "그림 카드" not in first:
        return None                    # 첫 줄이 「그림 카드 「<제목>」 …」 꼴일 때만(낱말만 겹친 첫 줄이 맞던 것 — qa 시뮬 12-10)
    done = None
    for o in tasks(doc):
        if o is t or o.get("work") != "디자인":
            continue
        key = re.sub(r"^(\[[^\]]+\]\s*)+", "", o.get("text") or "")[:20]
        if len(key) >= 6 and key in first:
            if o.get("column") != "done":
                return o               # 열린 그림 카드가 먼저(같은 앞 글자의 옛 그림이 맞던 것 — qa 시뮬 12-10)
            done = done or o           # 「응」 뒤 닫힌 그림 카드도 가리킴으로 셈(작업우선순위 12-11 — 단추 값 카드가 「디자인 일 아님」 으로 나옴)
    return done


KNOWN_FLAGS = {"--force", "--label", "--help", "--mine", "--gate", "--measuring-list", "--commit", "--merged", "--sweep", "--dry", "--new",
               "--todo", "--measured", "--ask", "--answer", "--after", "--measuring", "--sub", "--rank", "--tag", "--title",
               "--assign", "--done", "--doing", "--review", "--done-when", "--done-check", "--kind", "--way", "--revert", "--check", "--check-run", "--work", "--show", "--design", "--fix", "--today", "--today-off", "--today-table", "--piles", "--allow", "--load-pass", "--take", "--sub-who", "--verified", "--ledger", "--say", "--pair"}
KINDS = ("가", "나", "다")   # 「일은 셋으로 가른다」 — 묻지 않음 · 하고 보인다 · 먼저 묻는다


def main(argv):
    global FORCED_LABEL, FORCE, WAY_GIVEN
    WAY_GIVEN = "--way" in argv                 # 갈림 ① — 이번 부름에 종류 칸을 함께 줬나(--new 길에서도 · qa 시뮬)
    if "--force" in argv:
        FORCE = True
        argv = [a for a in argv if a != "--force"]
    if "--label" in argv:
        i = argv.index("--label")
        FORCED_LABEL = argv[i + 1].strip() if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    # 모르는 인자는 막는다 — 전에는 말없이 버려 「--done-when 을 적었다」 가 거짓이 됐다(2026-12-07 개념정의 · 칸 셋 카드)
    bad = [x for x in argv if re.fullmatch(r"--[A-Za-z][\w-]*", x) and x not in KNOWN_FLAGS]
    if bad:
        sys.exit("모르는 인자 %s — 아는 것: %s" % (" ".join(bad), " ".join(sorted(KNOWN_FLAGS))))
    if not argv or argv[0] in ("--help", "-h"):
        print(__doc__)
        return 0
    if argv[0] == "--mine":
        return cmd_mine()
    if argv[0] == "--gate":
        return cmd_mine(gate=argv[1] if len(argv) > 1 else "edit")
    if argv[0] == "--measuring-list":
        return cmd_measuring_list([p for p in argv[1:] if p.isdigit()])
    if argv[0] == "--commit":
        return cmd_commit("--dry" in argv)
    if argv[0] == "--merged":
        return cmd_merged("--dry" in argv)
    if argv[0] == "--sweep":
        return cmd_sweep("--dry" in argv)
    if argv[0] == "--check-run":
        return cmd_check_run()
    if argv[0] == "--ledger":
        return cmd_ledger()
    if argv[0] == "--say":
        if len(argv) < 2 or not argv[1].strip():
            sys.exit("--say \"<재권님 말씀 글 그대로>\" — 다른 창에서 받은 말씀을 장부에 넣는다")
        r = cmd_say(argv[1], session_name() or "?")
        print("장부 말씀 %d" % r["n"] + (" · 새 장부(넘김 %d)" % r["new"] if "new" in r else ""))
        return 0
    if argv[0] == "--pair":
        if len(argv) < 3 or not argv[1].isdigit():
            sys.exit("--pair <번호> \"<짝>\"")
        return cmd_pair(int(argv[1]), argv[2])
    if argv[0] == "--today-off":
        return cmd_today_off()
    if argv[0] == "--allow":
        if len(argv) < 3:
            sys.exit("--allow <세션> \"재권님 허락: 「말씀」(시각 · 창 · 장부 번호)\"")
        return cmd_allow(argv[1], argv[2])
    if argv[0] == "--load-pass":
        if len(argv) < 3:
            sys.exit("--load-pass <세션> \"<일 · 까닭>\" — 부하 넘음에도 지나갈 세션(그날 하루)")
        return cmd_load_pass(argv[1], argv[2])
    if argv[0] == "--piles":
        return cmd_piles()
    if argv[0] == "--take":
        if len(argv) < 2:
            sys.exit("--take \"<카드 제목 일부>\" — 담당이 「<팀>의 쉬는 세션」 인 카드를 내 담당으로")
        return cmd_take(argv[1])
    if argv[0] == "--today-table":
        doc, _ = read()
        if len(argv) >= 2:                          # 카드 이름을 주면 그 카드 하위에서(다른 세션이 자기 일 진행을 드릴 때)
            hits = [t for t in tasks(doc) if argv[1] in (t.get("text") or "")]
            if len(hits) != 1:
                sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), argv[1]))
            t = hits[0]
        else:
            t = today_of(tasks(doc))
        if t is None:
            print("오늘 우선 표가 달린 카드 없음 — `--today-table \"<카드 제목 일부>\"` 로 그 카드에서 뽑습니다")
            return 1
        print(today_table(t, doc))
        return 0
    if len(argv) >= 2 and argv[1] == "--today":
        return cmd_today(argv[0])
    if len(argv) >= 4 and argv[1] == "--sub-who":
        return cmd_sub_who(argv[0], argv[2], argv[3])
    if len(argv) >= 4 and argv[1] == "--verified":
        return cmd_verify(argv[0], argv[2], argv[3])
    if len(argv) >= 2 and argv[1] in ("--sub-who", "--verified"):
        sys.exit("\"<카드>\" %s \"<하위 일부>\" \"%s\"" % (argv[1], "<작업>/<검증>" if argv[1] == "--sub-who" else "<근거 한 줄>"))
    if len(argv) >= 2 and argv[1] == "--show":
        # 카드 한 장 읽기 — 제목 · 담당 · 열 · 업무 칸 · 메모 · 하위(qa 재생 12-09 · 안 하던 세션이 카드 메모를 읽을 길이 없어 멈춤)
        doc, _ = read()
        hits = [t for t in tasks(doc) if card_hit(t, argv[0])]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), argv[0]))
        t = hits[0]
        print("%s · [%s] · %s%s" % (t.get("text", ""), who_of(t), t.get("column"), " · 업무 " + t["work"] if t.get("work") else ""))
        for x in t.get("subs") or []:
            print("  %s %s" % ("✓" if x.get("done") else "○", x.get("text", "")))
        print((t.get("memo") or "").rstrip())
        return 0
    if len(argv) >= 2 and argv[1] == "--design":
        # 이 카드가 디자인 일인가 — 셈 한 곳(룰북 디자인일흐름 「검수 보완」 2번 · 창구 기계 검사도 이것을 부른다)
        doc, _ = read()
        hits = [t for t in tasks(doc) if card_hit(t, argv[0])]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), argv[0]))
        pic = design_parent(doc, hits[0])
        if pic is None:
            print("디자인 일 아님 — 메모 첫 줄이 업무 칸 「디자인」 인 그림 카드를 가리키지 않음")
            return 1
        print("디자인 일 — 그림 카드 「%s」" % pic.get("text", ""))
        return 0
    if argv[0] == "--new":
        text = argv[1] if len(argv) > 1 else ""
        nw = None
        if "--work" in argv:
            i = argv.index("--work")
            nw = (argv[i + 1] if i + 1 < len(argv) else "").strip()
            argv = argv[:i] + argv[i + 2:]
        if "--assign" in argv:
            # 만들며 담당을 주면 「[갈래] [담당] 무엇」 꼴로 바꿔 넘긴다 — 전에는 말없이 버리고 그 이름이 메모 줄로 들어갔다(qa · 작업우선순위 12-10)
            i = argv.index("--assign")
            who = own_label(argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else "")   # 적을 때도 라벨 꼴 하나로
            if not who:
                sys.exit("--new 와 함께 쓰는 --assign 에는 담당을 주십시오 — `--assign <담당>`")
            argv = argv[:i] + argv[i + 2:]
            m = re.match(r"^\s*(\[[^\]]+\])\s*(?:\[[^\]]+\]\s*)?(.*)$", text)
            if m:
                text = "%s [%s] %s" % (m.group(1), who, m.group(2))
        nway = None
        if "--way" in argv:
            i = argv.index("--way")
            nway = (argv[i + 1] if i + 1 < len(argv) else "").strip()
            if nway not in WAYS:
                sys.exit("--way 는 1 · 2 · 3 중 하나 — 업무 종류(룰북 일하는방식 「업무 종류 셋 — 갈림길 셋 표 한 장」)")
            argv = argv[:i] + argv[i + 2:]
        odd = [a for a in argv[2:] if a.startswith("--") and a not in ("--todo", "--label")]
        if odd:
            sys.exit("--new 에서 모르는 인자 %s — 아는 것: --work · --assign · --way · --todo" % " ".join(odd))
        rest = [a for a in argv[2:] if not a.startswith("--")]
        rc = cmd_new(text, rest[0] if rest else "", "--todo" in argv, nw) or 0
        if nway:
            m = re.match(r"^\s*\[[^\]]+\]\s*(?:\[[^\]]+\]\s*)?(.*)$", text)
            cmd_way((m.group(1) if m else text).strip(), nway)
        return rc
    check = None
    if "--check" in argv:
        i = argv.index("--check")
        check = (argv[i + 1] if i + 1 < len(argv) else "").strip()
        if not check or check.startswith("--"):
            sys.exit("--check 에 재는 명령을 주십시오(읽기만 · 됐으면 종료 0)")
        argv = argv[:i] + argv[i + 2:]
        if "--ask" not in argv:
            sys.exit("--check 는 --ask 와 함께 씁니다 — 재권님 손일 물음에 「됐나 재는 명령」 을 붙이는 자리")
    key = argv[0]
    line = argv[1] if len(argv) > 1 and not argv[1].startswith("--") else ""
    sub = done = column = assign = title = rank = tag = kind = work = None
    if "--measured" in argv:
        i = argv.index("--measured")
        if i + 1 < len(argv) and not argv[i + 1].startswith("--"):   # 뒤에 글을 주면 말없이 버려지던 자리 — 그 글은 메모 줄로 따로
            sys.exit("--measured 는 「측정 끝」 표시만 합니다 — 뒤의 글은 버려집니다. 메모 줄은 `board-card.py \"<카드>\" \"<줄>\"` 로 따로 적으십시오")
        argv = [a for a in argv if a != "--measured"]
        if line:
            sys.exit("--measured 는 메모 줄과 따로 적으십시오")
        line = "측정 끝"
    for flag, head in (("--ask", "묻는 중: "), ("--answer", "답: "), ("--after", "뒤에 진행: "), ("--measuring", "측정 중: "),
                       ("--done-when", "끝의 정의: "), ("--done-check", "끝의 정의 대조 — "), ("--revert", "되돌려: "), ("--fix", "수정: ")):
        if flag in argv:
            i = argv.index(flag)
            v = (argv[i + 1] if i + 1 < len(argv) else "").strip()
            if not v or v.startswith("--"):
                sys.exit("%s 에 글을 주십시오" % flag)
            argv = argv[:i] + argv[i + 2:]
            if line:
                sys.exit("--ask · --answer · --after · --measuring · --done-when · --revert · --fix 는 한 번에 하나만, 메모 줄과도 따로 적으십시오")
            line = head + v
            if flag == "--measuring":       # 재는 세션 이름을 줄에 — 남의 카드에 적어도 알릴 곳이 갈린다(qa 11-23)
                line += " · 재는 세션 %s" % (label_of(session_name()) or "모름")
    if line.startswith("끝의 정의 대조 — ") and not FORCE:
        sub_count_check(argv[0], line)           # 「전체 N 중 M」 을 손 셈 대신 하위 항목 수와 맞춤(말씀 장부 보완 셋째 · 12-10 「이대로 해」)
    if line and re.match(r"\s*(\d{1,2}:\d{2}\s+)?검수 걸림\((qa|개념정의)\)", line) and not pointed(line):
        # 화면 · 동작 걸림은 잰 사실을 적고 절 이름이 없는 일이 많다 — 멈추면 qa 일이 선다(qa 시뮬 12-10 · 142 중 18) · 알리기만
        print("알림: 걸림 줄에 가리킴(룰 절 「…」 · 끝의 정의 N번 · 〔〕)이 없습니다 — 막음이면 가리키고, 못 가리키면 「덧 — …」 (룰북 디자인일흐름 「검수 보완」 8번)",
              file=sys.stderr)
    if line and re.match(r"\s*(\d{1,2}:\d{2}\s+)?검수 걸림\((막음|qa\s*·\s*막음|개념정의\s*·\s*막음)\)", line) and not pointed(line):
        # 막음 걸림 줄은 끝의 정의 줄 번호나 룰 절 이름(「…」)을 가리킨다 — 못 가리키면 「덧」(룰북 디자인일흐름 「검수 보완」 8번)
        sys.exit("검수 걸림(막음) 줄에는 가리킴이 있어야 합니다 — 룰 절 이름 「…」 이나 「끝의 정의 N번」 · 못 가리키면 막음이 아니라 「덧 — …」 으로 적습니다")
    if line and re.search(r"(묻는 중|답):", line) and not ASK_HEAD.match(line):
        # 줄 가운데의 표기는 현황판이 못 본다(2026-10-14 셈: 줄 앞 7 · 가운데 35) — 막지 않고 알린다
        print("알림: 메모 줄 가운데의 「묻는 중:」 · 「답:」 은 현황판이 못 봅니다 — --ask \"<물음>\" · --answer \"<답>\" 로 따로 적으십시오",
              file=sys.stderr)
    for i, x in enumerate(argv):
        if x == "--sub":
            sub = argv[i + 1]
        if x == "--rank":
            v = argv[i + 1] if i + 1 < len(argv) else ""
            if v in ("-", "0", ""):
                rank = 0
            elif v.isdigit():
                rank = int(v)
            else:
                sys.exit("--rank 는 숫자(1 이 가장 먼저) · 지우려면 -")
        if x == "--tag":
            tag = (argv[i + 1] if i + 1 < len(argv) else "").strip()
            if not tag:
                sys.exit("--tag 에 갈래 이름을 주십시오")
        if x == "--kind":
            kind = (argv[i + 1] if i + 1 < len(argv) else "").strip().strip("()")
            if kind not in KINDS:
                sys.exit("--kind 는 가 · 나 · 다 중 하나(「일은 셋으로 가른다」)")
        if x == "--work":
            work = (argv[i + 1] if i + 1 < len(argv) else "").strip()
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import work_rules
            if work != NO_WORK and work not in work_rules.names():
                sys.exit("--work 는 업무 이름 하나 — %s (.claude/work/<업무>.md)" % " · ".join(work_rules.names()))
        if x == "--title":
            title = argv[i + 1] if i + 1 < len(argv) else ""
        if x == "--assign":
            assign = own_label(argv[i + 1]) if i + 1 < len(argv) and not argv[i + 1].startswith("--") else ""
        if x == "--todo":
            column = "todo"             # 받기만 하고 착수 전으로 내린다
        if x == "--done" and i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            done = argv[i + 1]          # --done "<하위>" 는 하위 항목 닫기
        elif x == "--done":
            column = "done"             # 값 없는 --done 은 열 옮기기
        if x in ("--doing", "--review"):
            column = x[2:]
    # `--assign <담당>` 의 값이 메모 줄로 읽히지 않게
    if assign and line == assign:
        line = ""
    if title and line == title:
        line = ""
    if (rank is not None and line == argv[argv.index("--rank") + 1]) or (tag and line == tag) or (kind and line.strip("()") == kind) or (work and line == work):
        line = ""
    way = None
    if "--way" in argv:
        i = argv.index("--way")
        way = (argv[i + 1] if i + 1 < len(argv) else "").strip()
        if way not in WAYS:
            sys.exit("--way 는 1 · 2 · 3 중 하나 — 업무 종류(룰북 일하는방식 「업무 종류 셋 — 갈림길 셋 표 한 장」)")
        if line == way:
            line = ""
    try:
        if way:
            cmd_way(key, way)
        card = cmd_note(key, line, sub, done, column, assign, title, rank, tag, kind, work)
        work_rules_out(card)
        if check:
            cmd_note(key, CHECK_HEAD + check, None, None)
    except Unseen as e:
        sys.exit("보드를 못 봤다: %s" % e)
    return 0


WAYS = {"1": "그림 듦 — 갈림 ① 예", "2": "그림 없음 — 갈림 ① 아니오", "3": "되풀이 중 — 갈림 ③ 아니오(칸 값보다 상태 · 옛 카드용)"}   # 룰북 일하는방식 「업무 종류 셋 — 갈림길 셋 표 한 장」 1번


def cmd_way(key, way):
    """업무 종류 칸(way) — 1 · 2 · 3 (2026-12-10 재권님 「만들어」 · 룰북 일하는방식 「업무 종류 셋」)."""
    def change(doc):
        hits = [t for t in tasks(doc) if card_hit(t, key)]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), key))
        t = hits[0]
        if t.get("way") != way:
            t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 종류 칸 %s → %s(%s)" % (now(), t.get("way") or "없음", way, WAYS[way])
            t["way"] = way
            touch(t)
    apply(change)


# ── 오늘 우선 표 (2026-12-10 재권님 「가로 해」 · 룰북 일하는 방식 「오늘 우선」) ──
ASKED_KEY = "askedAt"        # 열린 물음을 낸 날 · 시각(YYYY-MM-DD HH:MM) — 현황판 세움 셈이 읽는다
TODAY_KEY = "today"          # 카드 칸 이름 — 현황판 · 훅이 같은 칸을 읽는다(한 곳)


def today_of(ts):
    """오늘 우선 표가 달린 카드 — 없으면 None. 표는 하나라 여럿이면 가장 늦게 단 것."""
    on = [t for t in ts if t.get(TODAY_KEY) and t.get("column") != "done"]
    return max(on, key=lambda t: t[TODAY_KEY]) if on else None


def cmd_today(key):
    """그 카드에 오늘 우선 표를 단다 — 작업우선순위만 · 같은 때 둘은 없음(옛 표는 거두고 그 카드에 한 줄)."""
    if not is_taskpriority():
        sys.exit("오늘 우선 표는 작업우선순위가 답니다(룰북 일하는 방식 「오늘 우선」 1번)")
    gone = []

    def change(doc):
        ts = tasks(doc)
        hits = [t for t in ts if card_hit(t, key)]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), key))
        t = hits[0]
        stamp = time.strftime("%Y-%m-%d %H:%M")
        for o in ts:
            if o is not t and o.get(TODAY_KEY):
                o.pop(TODAY_KEY)
                o["memo"] = (o.get("memo") or "").rstrip() + "\n  %s 오늘 우선 거둠 — 새 표 「%s」" % (now(), t.get("text", "")[:40])
                touch(o)
                gone.append(o.get("text", "")[:50])
        if not t.get(TODAY_KEY):
            t[TODAY_KEY] = stamp
            t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 오늘 우선 표 닮" % now()
            touch(t)
    apply(change)
    print("오늘 우선 표 — 「%s」" % key)
    for g in gone:
        print("  옛 표 거둠 — %s" % g)


def stand_since(tt):
    """세움이 사는 표 단 때(「YYYY-MM-DD HH:MM」) — 표가 없거나 단 날이 오늘이 아니면 빈 글(세움 없음 · 구멍 목록 4번).
    현황판 세움 셈(기한안)과 같은 셈."""
    since = (tt or {}).get(TODAY_KEY) or ""
    return since if since[:10] == time.strftime("%Y-%m-%d") else ""


def is_stood(x, tt):
    """이 카드의 열린 물음이 지금 세워져 있나 — 오늘 우선 표를 단 그날 · 표 단 때 전에 낸 물음일 때만(현황판 · 시작 훅 · --take 가 이 한 곳을 씀)."""
    since = stand_since(tt)
    return bool(since) and x is not tt and bool(open_question(x.get("memo") or "")) and str(x.get(ASKED_KEY) or "") < since[:16]


def stood_questions(ts, tt):
    """표 단 때 전에 걸려 있던 열린 물음 [(담당, 카드 제목, 물음)] — 표를 거두면 다시 올라갈 것."""
    since = (tt or {}).get(TODAY_KEY) or ""
    if not since:
        return []
    return [(who_of(x), LABELS.sub("", x.get("text", "")).strip()[:40], open_question(x.get("memo") or ""))
            for x in ts if x is not tt and x.get("column") != "done" and open_question(x.get("memo") or "")
            and str(x.get(ASKED_KEY) or "") < since[:16]]


def cmd_today_off():
    """오늘 우선 표를 거둔다 — 끝의 정의가 다 찼거나 재권님이 거두실 때(5번). 거두며 다시 올라가는 세운 물음 목록을 낸다(구멍 목록 4번)."""
    if not is_taskpriority():
        sys.exit("오늘 우선 표는 작업우선순위가 거둡니다")
    gone = []
    doc0, _ = read()
    ts0 = tasks(doc0)
    up = stood_questions(ts0, today_of(ts0))

    def change(doc):
        for o in tasks(doc):
            if o.get(TODAY_KEY):
                o.pop(TODAY_KEY)
                o["memo"] = (o.get("memo") or "").rstrip() + "\n  %s 오늘 우선 거둠" % now()
                touch(o)
                gone.append(o.get("text", "")[:50])
    apply(change)
    print("거둠 — %s" % (" · ".join(gone) if gone else "달린 표 없음"))
    if gone:
        print("다시 올라가는 세운 물음 %d%s" % (len(up), " — 재권님께 다시 여쭐지 그 세션이 정함:" if up else ""))
        for who, title, q in up:
            print("  · %s · %s — %s" % (who or "담당 없음", title, q[:60]))


# 하위 항목의 두 칸 — 작업(만든 쪽 끝) · 검증(만든 쪽 아닌 세션이 다시 잰 끝). 표시는 하위 글 안 꼬리표라 보드 화면은 그대로 그린다.
SUB_WHO = re.compile(r"\[작업 ([^\]·]+?) · 검증 ([^\]]+?)\]")
WORK_DONE = "[작업 끝]"
VERIFY_DONE = re.compile(r"\[검증 끝 ([^\]]+)\]")
BY_JK = "재권님 확인"          # 재권님이 직접 보고 「응」 하신 것 — 검증 칸에 갈라 적는다
JK_WHY = re.compile(r"^재권님\s*「[^」]+」.*?\b\d{1,2}:\d{2}")   # 재권님 근거 꼴 — 말씀 인용 + 시각(qa 시뮬 12-10 「재권님」 머리만으로 지나감)
NO_CARD_SEATS = seat_names.seat_all("참모", ("토론",))      # 담당 파일 못 읽으면 옛 이름 · 카드를 안 만지는 자리 — 그 자리가 작업 담당이면 작업우선순위가 작업 끝을 대신 적는다
SUB_MARKS = re.compile(r"^\s*(?:\[됨\]|\[작업 끝\]|\[검증 끝 [^\]]+\])\s*")


def today_work(doc, label):
    """오늘 우선 카드 하위 가운데 이 라벨이 작업 담당이고 작업이 아직 안 끝난 것 — [하위 글] · 표가 없으면 빈 목록."""
    t = today_of(tasks(doc))
    if t is None:
        return []
    out = []
    for s in t.get("subs") or []:
        a, _ = sub_owner(s)
        if a and own_label(a) == own_label(label) and not s.get("done") and WORK_DONE not in (s.get("text") or ""):
            out.append(s.get("text") or "")
    return out


def sub_owner(s):
    """(작업 담당, 검증 담당) — 꼬리표가 없으면 (None, None)."""
    m = SUB_WHO.search(s.get("text") or "")
    return (m.group(1).strip(), m.group(2).strip()) if m else (None, None)


def sub_body(s):
    """하위 글에서 끝 표시 · 담당 꼬리표를 뗀 본문."""
    t = s.get("text") or ""
    while SUB_MARKS.match(t):
        t = SUB_MARKS.sub("", t, count=1)
    return SUB_WHO.sub("", t).strip()


def _today_sub(key, part):
    """오늘 우선 카드에서 글 일부로 하위 하나 — 못 찾거나 여럿이면 멈춤."""
    doc, _ = read()
    t = today_of(tasks(doc))
    if t is None or key not in (t.get("text") or ""):
        sys.exit("오늘 우선 표가 달린 카드가 아니다 — 두 칸(작업 · 검증)은 오늘 우선 카드 하위에만")
    hits = [s for s in t.get("subs") or [] if part in (s.get("text") or "")]
    if len(hits) != 1:
        sys.exit("하위 %d개 걸림 — 더 좁혀서: %s" % (len(hits), part))
    return hits[0]["id"]


def cmd_sub_who(key, part, pair):
    """하위에 담당 꼬리표 「[작업 A · 검증 B]」 — 작업우선순위만 · 둘은 다른 자리(검증 B 는 세션 이름 또는 「재권님」)."""
    if not is_taskpriority():           # --force 로 안 열린다 — 담당 · 검증 칸은 강제 길이 없다(qa 시뮬 12-10)
        sys.exit("하위 담당은 작업우선순위가 답니다(배분 자리)")
    a, _, b = pair.partition("/")
    a, b = a.strip(), b.strip()
    if not a or not b or a == b:
        sys.exit("「<작업 담당>/<검증 담당>」 — 둘 다 적고 서로 달라야 합니다(만든 쪽이 스스로 검증하지 않는다)")
    sid = _today_sub(key, part)

    def change(doc):
        for t in tasks(doc):
            for s in t.get("subs") or []:
                if s.get("id") == sid:
                    marks = SUB_WHO.sub("", s["text"]).strip()
                    head = ""
                    while SUB_MARKS.match(marks):
                        m = SUB_MARKS.match(marks)
                        head += m.group(0)
                        marks = marks[m.end():]
                    s["text"] = "%s[작업 %s · 검증 %s] %s" % (head, a, b, marks)
                    touch(t)
    apply(change)
    print("하위 담당 — 작업 %s · 검증 %s" % (a, b))
    return 0


def cmd_sub_work_done(s, me):
    """오늘 우선 하위의 작업 끝 — 작업 담당만 · 하위는 아직 안 끝남(검증 칸이 차야 끝)."""
    a, _ = sub_owner(s)
    if not a:
        sys.exit("담당 꼬리표가 없는 하위 — 작업우선순위가 먼저 `--sub-who \"<하위>\" \"<작업>/<검증>\"` 로 답니다")
    if me != a and not (a in NO_CARD_SEATS and is_taskpriority()):
        sys.exit("이 하위의 작업 담당은 %s 입니다 — 작업 끝은 그 세션이 적습니다" % a)
    if WORK_DONE not in s["text"]:
        s["text"] = WORK_DONE + " " + s["text"]


def cmd_verify(key, part, why):
    """오늘 우선 하위의 검증 끝 — 작업 담당이 아닌 세션 · 작업 끝 뒤 · 근거 한 줄. 두 칸이 다 차면 하위 끝([됨])."""
    me = own_label(session_name())     # 강제 라벨(KJC_BOARD_LABEL · --label)로 남의 검증을 못 적게(qa 시뮬 12-10)
    if not why.strip():
        sys.exit("검증 근거 한 줄을 주십시오 — 무엇을 다시 쟀나(재권님 확인이면 「재권님 「…」(시각)」)")
    sid = _today_sub(key, part)
    said = {}

    def change(doc):
        for t in tasks(doc):
            for s in t.get("subs") or []:
                if s.get("id") != sid:
                    continue
                a, b = sub_owner(s)
                if not a:
                    sys.exit("담당 꼬리표가 없는 하위 — 작업우선순위가 먼저 `--sub-who` 로 답니다")
                if WORK_DONE not in s["text"] and not s.get("done"):   # 꼬리표 전에 닫힌 옛 「[됨]」 은 만든 쪽 끝이 적힌 것 — 작업 끝으로 본다
                    sys.exit("작업 끝이 아직 없습니다 — 작업 담당(%s)이 `--done \"<하위>\"` 를 먼저" % a)
                if me == a:
                    sys.exit("작업 담당(%s)은 자기 일을 검증하지 않습니다 — 검증은 %s" % (a, b))
                jk = why.strip().startswith("재권님")
                if jk and not JK_WHY.match(why.strip()):
                    sys.exit("재권님 확인 근거는 말씀 인용 · 시각을 함께 — 「재권님 「<말씀>」(HH:MM)」 꼴")
                if not jk and me != b:
                    sys.exit("이 하위의 검증 담당은 %s 입니다 — 재권님이 직접 보신 것이면 근거를 「재권님 「…」」 로 시작" % b)
                mark = "[검증 끝 %s]" % (BY_JK if jk else me)
                if not VERIFY_DONE.search(s["text"]):
                    s["text"] = mark + " " + s["text"]
                s["done"] = True
                if not s["text"].startswith("[됨]"):
                    s["text"] = "[됨] " + s["text"]
                t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 검증(%s) — %s — %s" % (now(), me, sub_body(s)[:40], why.strip())
                touch(t)
                said["m"] = mark
    apply(change)
    print("검증 끝 — %s" % said.get("m", ""))
    return 0


DOING_FRESH_H = 3          # 이만큼 안 고친 doing 카드는 「들고 있는 것」 으로 안 센다(시간) — 쉬는 창 알림 훅과 같은 값
STATE_MARK = (("완료", "✅ 완료"), ("진행", "🔵 진행"), ("검증", "🟡 검증"), ("예정", "⚪ 예정"))   # 상태 칸은 두 글자 — 표가 세로로 꺾이지 않게
ITEM_MAX = 22             # 항목 칸 글자 수 — 넘으면 자르고 「…」 · 풀이는 표 밖(업무 배분 진행사항 표 10번)
GROUP_SEP = " / "          # 하위 글 「<묶음> / <항목>」 — 앞이 묶음(완료를 묶음마다 한 줄로)


def seat_of(label, seats):
    """라벨 → (자리 짧은 이름, 그 자리 세션 라벨 목록) · 못 찾으면 (None, [])."""
    for r in seats:
        labs = [label_of(x) or x for x in (r.get("세션") or [])]
        if label in labs:
            return (r.get("자리") or "").split("· ")[-1].strip(), labs
    return None, []


def _self():
    """이 모듈 — 다른 도구가 다른 이름으로 불러 써도(sys.modules 에 없을 때) 이 파일의 이름들을 든 묶음."""
    import types
    return sys.modules.get(__name__) or types.SimpleNamespace(**globals())


def busy_labels(doc):
    """지금 들고 있는 일이 있는 라벨 — 최근에 고친 doing 카드(마지막 줄이 기다림 아님)의 담당 + 오늘 우선 하위 몫이 남은 담당.
    기다림 낱말과 오늘 우선 하위 몫은 이어 가기 훅(tools/hook-keep-going.py)의 셈을 그대로 쓴다."""
    try:
        spec = importlib.util.spec_from_file_location("keep_going_b", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook-keep-going.py"))
        kg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kg)
    except Exception:          # 이어 가기 훅을 못 읽으면 doing 카드만으로 셈(기다림 거름 없음)
        kg = None
    fresh = time.time() * 1000 - DOING_FRESH_H * 3600 * 1000
    cards = tasks(doc)
    busy = set()
    for t in cards:
        if t.get("column") != "doing" or (t.get("updatedAt") or 0) < fresh:
            continue
        last = ((t.get("memo") or "").strip().splitlines() or [""])[-1]
        if kg is None or not kg.WAIT.search(last):
            busy.add(who_of(t))
    if kg is not None:
        labs = {label_of(x) or x for r in seat_rows() for x in (r.get("세션") or [])}
        busy |= {lab for lab in labs if kg.today_subs(_self(), cards, lab)}
    return busy


def sub_state(x, busy):
    """하위 하나의 상태 — (상태 열쇠, 누가, 재권님 손인가)."""
    a, b = sub_owner(x)
    a = (label_of(a) or a) if a else a           # 짧은 세션 이름 — 표가 꺾이지 않게
    txt = x.get("text") or ""
    v = VERIFY_DONE.search(txt)
    if v and x.get("done"):
        return "완료", "%s → %s" % (a or "담당 없음", v.group(1)), False
    if not a and x.get("done"):
        return "완료", "담당 없음 → 검증 없음", False
    if WORK_DONE in txt or (a and x.get("done")):
        return "검증", b or "검증 담당 없음", (b or "").startswith("재권님")
    if a and a in busy:
        return "진행", a, False
    return "예정", a, False


ORDER_SEATS = ("총관리", "창구")   # 차례가 일인 자리 — 하위 작업자 기본 안 띄움(문턱 7번 · 업무 배분 · 합치기와옮기기에 까닭 한 번)
PILE_MIN = 3               # 하위 작업자 켤 후보 문턱 — 루트 「일이 여럿이면 하위 작업자에게 나눈다」 켜고 끄는 문턱 1번(재권님 16:03 「3개 이상」)


def piles(doc):
    """세션별 줄 선 일 — 진행 카드(마지막 줄이 기다림 · 홀딩이면 뺌) + 다음 차례로 배분된 할 일(묵은 할 일 뺌) + 오늘 우선 하위 그 세션 몫. 돌려줌: [(라벨, 수, 갈래별 수)] 많은 차례.
    기다림 낱말 · 오늘 우선 몫은 이어 가기 훅(tools/hook-keep-going.py)의 셈을 쓴다."""
    spec = importlib.util.spec_from_file_location("keep_going_p", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook-keep-going.py"))
    kg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kg)
    cards = tasks(doc)
    labs = [label_of(x) or x for r in seat_rows() for x in (r.get("세션") or [])]
    out = []
    for lab in dict.fromkeys(labs):
        part = {"doing": 0, "todo": 0}
        for t in cards:
            if (label_of(who_of(t)) or who_of(t)) != lab or t.get("column") != "doing" or is_ledger(t):
                continue
            last = ((t.get("memo") or "").strip().splitlines() or [""])[-1]
            if kg.WAIT.search(last) or open_question(t.get("memo") or ""):   # 답 기다리는 물음 카드는 다음 차례 갈래처럼 뺌
                continue
            part["doing"] += 1
        # 할 일은 다음 차례로 배분된 것만(이어 가기 훅 next_cards 의 todo) — 묵은 할 일은 안 셈(재권님 16:10 「응 그렇게 해」 · 장부 말씀 94)
        part["todo"] = sum(1 for col, _ in kg.next_cards(_self(), doc, lab, cards) if col == "todo")
        part["today"] = len(kg.today_subs(_self(), cards, lab))
        out.append((lab, sum(part.values()), part))
    return sorted(out, key=lambda x: -x[1])


def cmd_piles():
    """세션별 줄 선 일 수 — 셋 이상이면 「하위 작업자 켤 후보」 표시(작업우선순위가 재권님께 먼저 여쭘). 종료 0 후보 없음 · 1 있음 · 2 못 봄."""
    try:
        doc, _ = read()
    except Unseen as e:
        print("못 봄 — 보드(%s)" % e)
        return 2
    rows = piles(doc)
    order_seats = {lab for r in seat_rows() if (r.get("열쇠") or r.get("자리") or "").split("· ")[-1].strip() in ORDER_SEATS   # 열쇠 먼저 — 보이는 이름이 바뀌어도(qa 시뮬 f564ae3)
                   for lab in [label_of(x) or x for x in (r.get("세션") or [])]}
    hot = [r for r in rows if r[1] >= PILE_MIN and r[0] not in order_seats]
    for lab, n, part in rows:
        tag = ""
        if n >= PILE_MIN:
            tag = " — 차례가 일인 자리 · 기본 안 띄움(문턱 7번)" if lab in order_seats else " — 하위 작업자 켤 후보(작업우선순위가 재권님께 먼저 여쭘)"
        live = allow_load().get(lab)
        if live:
            tag += " · 하위 허락 " + ("살아 있음" if n >= PILE_MIN else "꺼짐(셋 아래)")
        print("%s %d(진행 %d · 다음 차례 %d · 오늘 우선 %d)%s" % (lab, n, part["doing"], part["todo"], part["today"], tag))
    return 1 if hot else 0


ALLOW_LOG = "subagent-allow.json"   # 살아 있는 하위 작업자 허락 줄 — 세션 라벨 → {줄 · 적은 때} · 비우기 · 압축 뒤에도 남게(기억에만 두지 않음)
ALLOW_HEAD = "재권님 허락:"


def allow_path():
    """개발 폴더 logs 한 곳 — 세션 폴더에서 불러도 같은 자리."""
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        sys.path.insert(0, here)
        import hook_main_copy
        root = hook_main_copy.main_root(here) or os.path.dirname(here)
    except Exception:          # 뿌리를 못 찾으면 이 폴더
        root = os.path.dirname(here)
    return os.path.join(root, "logs", ALLOW_LOG)


def allow_load():
    try:
        with open(allow_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def allow_save(d):
    p = allow_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def allow_live(label, doc=None):
    """그 세션의 살아 있는 허락 줄 — 줄 선 일이 셋 이상인 동안만(루트 문턱 6번 풀이) · 셋 아래면 거두고 None · 보드를 못 보면 줄 그대로(거두지 않음)."""
    d = allow_load()
    got = d.get(label)
    if not got:
        return None
    try:
        doc = doc if doc is not None else read()[0]
        n = next((x[1] for x in piles(doc) if x[0] == label), 0)
    except Exception:          # 보드 · 셈을 못 하면 거두지 않는다 — 못 잰 것을 「셋 아래」 로 읽지 않음
        return got.get("line")
    if n < PILE_MIN:
        d.pop(label, None)
        allow_save(d)
        return None
    return got.get("line")


def cmd_allow(label, line):
    """--allow <세션> "<허락 줄>" — 작업우선순위가 「실행해」 를 전할 때 그 줄을 한 곳에 적는다."""
    if not is_taskpriority():
        sys.exit("하위 허락 줄은 작업우선순위가 적습니다(재권님께 여쭙고 전하는 자리)")
    line = line.strip()
    if not re.match(r"^%s\s*「[^」]+」" % re.escape(ALLOW_HEAD), line):
        sys.exit("꼴 — 「%s 「말씀」(시각 · 창 · 장부 번호)」 · 말씀이 「 」 안에 있어야 함(하위 작업자 훅이 그 꼴만 받음)" % ALLOW_HEAD)
    lab = own_label(label)                  # 강제 라벨(--label · KJC_BOARD_LABEL)을 안 거침 — 엉뚱한 세션 열쇠에 적히지 않게(qa 시뮬 eeff650)
    known = {own_label(x) for r in seat_rows() for x in (r.get("세션") or []) if isinstance(x, str)}
    if known and lab not in known:
        sys.exit("담당 파일에 없는 세션 — %s(알려진 이름: %s)" % (lab, " · ".join(sorted(known))))
    d = allow_load()
    d[lab] = {"line": line, "at": time.strftime("%Y-%m-%d %H:%M")}
    allow_save(d)
    print("하위 허락 적음 — %s · 줄 선 일이 셋 이상인 동안 삶 · 시작 훅이 비우기 · 압축 뒤 다시 넣음" % lab)
    return 0


LOAD_PASS_LOG = "load-pass.json"   # 부하 넘음에도 지나갈 세션 — 세션 라벨 → {까닭 · 날} · 그날만 삶(룰북 자리와서버 「맥미니 부하 기준」 6번)


def cmd_load_pass(label, why):
    """--load-pass <세션> "<까닭>" — 작업우선순위가 오늘 우선 일 · 재권님이 기다리시는 일을 부하 넘음에도 지나가게 표시(그날 하루)."""
    if not is_taskpriority():
        sys.exit("부하 지나감 표시는 작업우선순위가 적습니다(세션이 스스로 「기다리시는 일」 이라 해서 지나가지 않음)")
    lab = own_label(label)
    known = {own_label(x) for r in seat_rows() for x in (r.get("세션") or []) if isinstance(x, str)}
    if known and lab not in known:
        sys.exit("담당 파일에 없는 세션 — %s" % lab)
    p = os.path.join(os.path.dirname(allow_path()), LOAD_PASS_LOG)
    try:
        d = json.load(open(p, encoding="utf-8"))
        d = d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        d = {}
    d[lab] = {"why": why.strip(), "day": time.strftime("%Y-%m-%d"), "at": time.strftime("%H:%M")}
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    print("부하 지나감 적음 — %s · 오늘 하루 · %s" % (lab, why.strip()))
    return 0


TEAM_IDLE = re.compile(r"^(.+?)의 쉬는 세션$")   # 팀 몫 카드 담당 꼴 — 루트 「쉬는 세션이 자기 팀 예정 일을 가져간다」
SERVER_WORK = "서버고침"                         # 서버팀 자리에 묶인 업무 — --take 가 거름(서버 코드는 서버팀 담당)
SERVER_PATH = re.compile(r"holdings/server|launchd/")


def my_teams(label, seats):
    """라벨이 든 자리 이름 전부 — 긴 이름(「총관리 직속 · 룰팀」)과 짧은 이름(「룰팀」) 둘 다 · 자리 둘을 겸하면 둘 다."""
    out = set()
    for r in seats:
        if label in [label_of(x) or x for x in (r.get("세션") or [])]:
            full = (r.get("자리") or "").strip()
            out |= {full, full.split("· ")[-1].strip()}
            if r.get("열쇠"):
                out |= {r["열쇠"], r["열쇠"].split("· ")[-1].strip()}   # 보이는 이름이 바뀌기 전 카드 담당도
    return out


def server_card(t):
    """서버팀 자리에 묶인 카드인가 — 업무 서버고침 · 제목이나 메모에 서버 파일 경로."""
    return t.get("work") == SERVER_WORK or bool(SERVER_PATH.search((t.get("text") or "") + "\n" + (t.get("memo") or "")))


def holding_now(cards, label, kg=None):
    """지금 하는 일이 있나 — 진행 카드 가운데 마지막 줄이 기다림 아닌 것 · 오늘 우선 하위 몫이 남음(시간 안 봄 · 이어 가기 훅 셈과 한 벌)."""
    if kg is not None and kg.today_subs(_self(), cards, label):
        return True
    for t in cards:
        if (label_of(who_of(t)) or who_of(t)) != label or t.get("column") != "doing":
            continue
        last = ((t.get("memo") or "").strip().splitlines() or [""])[-1]
        if kg is None or not kg.WAIT.search(last):
            return True
    return False


def cmd_take(key):
    """팀 몫 카드를 내 담당으로 — 담당이 「<팀>의 쉬는 세션」 · 내가 그 팀 · 내가 쉬는 중(진행 카드 없음 · 걸린 물음 없음) · 서버 일 카드 아님일 때만 · 한 번만."""
    me = own_label(session_name())
    if not me:
        sys.exit("세션 이름을 못 얻었다 — 가져가는 세션을 못 정한다")
    seats = seat_rows()
    teams = my_teams(me, seats)
    try:
        spec = importlib.util.spec_from_file_location("keep_going_t", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook-keep-going.py"))
        kg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kg)
    except Exception:          # 이어 가기 훅을 못 읽으면 기다림 거름 없이 진행 카드만 봄
        kg = None
    got = {}

    def change(doc):
        cards = tasks(doc)
        hits = [t for t in cards if key in (t.get("text") or "")]
        if len(hits) != 1:
            sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), key))
        t = hits[0]
        m = TEAM_IDLE.match(who_of(t).strip())
        if not m:
            sys.exit("담당이 「<팀>의 쉬는 세션」 인 카드만 가져갑니다 — 이 카드 담당 [%s](이미 가져갔거나 세션 몫)" % who_of(t))
        team = m.group(1).strip()
        if t.get("column") not in ("todo", "doing"):
            sys.exit("끝났거나 검수 중인 카드는 가져가지 않습니다 — 열 %s" % t.get("column"))
        if team not in teams:
            sys.exit("이 카드는 「%s」 몫 — 나(%s)는 「%s」" % (team, me, " · ".join(sorted(teams)) or "자리 못 찾음"))
        if server_card(t) and team != "서버팀":
            sys.exit("서버 일 카드는 서버팀 담당 몫 — `python3 tools/seat.py --who 서버팀`")
        if holding_now(cards, me, kg):
            sys.exit("나(%s)는 지금 하는 일이 있어 쉬는 세션이 아닙니다" % me)
        tt = today_of(cards) if "today_of" in globals() else None
        def live_q(x):                  # 세운 물음은 쉼을 안 막음 — 세움 셈 한 곳(is_stood)
            return bool(open_question(x.get("memo") or "")) and not is_stood(x, tt)
        if any(who_of(x) == me and x.get("column") != "done" and live_q(x) for x in cards):
            sys.exit("나(%s)에게 걸린 물음(재권님 답 기다림)이 있어 가져가지 않습니다" % me)
        t["who"] = me
        t["memo"] = (t.get("memo") or "").rstrip() + "\n  %s 가져감(%s) — 담당 [%s] → [%s]" % (now(), me, m.group(0), me)
        touch(t)
        got["t"] = t.get("text", "")[:60]
    apply(change)
    print("가져감 — %s · 시작하면 `--doing`" % got.get("t", ""))
    return 0


def short_item(text):
    """항목 칸 글 — 첫 「 — 」 · 괄호 앞 짧은 이름만 · ITEM_MAX 를 넘으면 자르고 「…」."""
    t = re.split(r" — |\(", text.replace("|", "/"), maxsplit=1)[0].strip()
    if len(t) <= ITEM_MAX:
        return t
    cut = t[:ITEM_MAX - 1]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > ITEM_MAX // 2 else cut).rstrip(" ·") + "…"   # 낱말 가운데서 안 끊게 띄어쓰기 자리에서


MAIN_BRANCH = "service"     # 메인 자리 가지 — 루트 「무엇이 어디에 있나」 표
PICKED_RE = re.compile(r"\(cherry picked from commit ([0-9a-f]{7,40})\)")


def main_moved(memo):
    """메인 옮김 한 줄 — 카드 메모의 「커밋 <해시>」 가 메인 가지에 들었나 · 개발 서버(main)에만 있는 커밋 수. 못 읽으면 「못 셈」."""
    import subprocess
    git = lambda *a: subprocess.run(["git"] + list(a), capture_output=True, text=True, timeout=5)
    try:
        if git("rev-parse", "--verify", "-q", MAIN_BRANCH).returncode:
            return "메인 옮김 못 셈 — 이 폴더에 %s 가지 없음" % MAIN_BRANCH
        hs = list(dict.fromkeys(re.findall(r"커밋 ([0-9a-f]{7,40})", memo or "")))
        # 메인은 창구가 옮겨 심어(cherry-pick -x) 해시가 바뀐다 — 조상 셈에 더해 메인 가지 본문의 원래 해시 줄로도 센다(cmd_merged 와 같은 셈 · qa 시뮬 7495a5b 걸림)
        picked = {m[:7] for m in PICKED_RE.findall(git("log", "-n", "3000", "--format=%B", MAIN_BRANCH).stdout)}
        gap = len([h for h in git("rev-list", "%s..main" % MAIN_BRANCH).stdout.split() if h[:7] not in picked])
        out = [h for h in hs if h[:7] not in picked and git("merge-base", "--is-ancestor", h, MAIN_BRANCH).returncode]
    except (OSError, subprocess.SubprocessError) as e:
        return "메인 옮김 못 셈 — %s" % type(e).__name__
    return ("메인 옮김 — 이 카드 커밋 %d 중 %d 메인에 듦%s · 개발 서버에만 있는 커밋 %s(하위 줄마다는 커밋이 안 적혀 못 셈)"
            % (len(hs), len(hs) - len(out), (" · 메인 밖: " + " ".join(out[:8]) + (" …" if len(out) > 8 else "")) if out else "", gap))


def today_table(t, doc=None):
    """진행사항 표 — 업무 배분 「진행사항은 상태 넷 한 표로 드린다」 꼴(첫 줄 수 · 한 표 · 쉬는 세션 · 재권님 손). 카드 하위 항목에서 뽑는다.
    메인 옮김은 하위 칸에 커밋이 없어 카드 메모 커밋으로 센다(main_moved)."""
    doc = doc if doc is not None else read()[0]
    subs = t.get("subs") or []
    seats = seat_rows()
    busy = busy_labels(doc)
    title = LABELS.sub("", t.get("text", "")).strip() or t.get("text", "")
    if not subs:
        return "%s — 하위 항목 없음 · 못 셈(`--sub` 로 나눠 주십시오)" % title
    rows = {k: [] for k, _ in STATE_MARK}
    groups, hands = {}, []
    for x in subs:
        key, who, hand = sub_state(x, busy)
        body = short_item(sub_body(x))
        if key == "완료":
            g, _, item = body.partition(GROUP_SEP)
            gk = (g if item else body, who)
            groups[gk] = groups.get(gk, 0) + 1
            continue
        if key == "예정":
            seat, labs = seat_of(who, seats) if who else (None, [])
            who = ("%s의 쉬는 세션" % seat) if seat and len(labs) > 1 else (seat or who or "담당 없음")
        if hand:
            hands.append(body[:40])
        rows[key].append("| %s | %s | %s | — |" % (dict(STATE_MARK)[key], body + (" ✋" if hand else ""), who))
    for (g, who), n in groups.items():
        rows["완료"].append("| ✅ 완료 | %s%s | %s | — |" % (g, (" %d" % n) if n > 1 else "", who))
    n = {k: (sum(groups.values()) if k == "완료" else len(rows[k])) for k, _ in STATE_MARK}
    out = ["**완료 %d, 진행 중 %d, 검증 중 %d, 예정 %d** — %s 카드 「%s」 하위에서 뽑음"
           % (n["완료"], n["진행"], n["검증"], n["예정"], now(), title[:40]),
           "", "| 상태 | 항목 | 누가 | 다음 / 기다리는 것 |", "|---|---|---|---|"]
    for k, _ in STATE_MARK:
        out += rows[k]
    idle = [lab for r in seats for lab in [label_of(x) or x for x in (r.get("세션") or [])] if lab not in busy]
    out += ["", "**쉬는 세션**: %s" % (" · ".join(idle) if seats else "못 셈 — 담당 파일을 못 읽음"),
            "**✋ 재권님 손**: %s" % (" · ".join(hands) if hands else "없음"),
            "**%s**" % main_moved(t.get("memo") or ""),
            "", "- 「다음 / 기다리는 것」 칸은 카드에서 못 뽑아 「—」 — 드리는 세션이 채움 · 완료는 검증 끝까지"]
    return "\n".join(out)


# ── 말씀 장부 (2026-12-10 재권님 「기억에 기대지 말고 기록에 기대는 방향으로 해」 → 저장 자리 「가 로 해」) ──
LEDGER_TITLE = "말씀 장부 %s"     # 날마다 카드 한 장 · 날짜는 YYYY-MM-DD
LEDGER_OWNER = seat_names.seat_who("총관리", ("작업우선순위",))   # 담당 파일 못 읽으면 옛 이름
SAY_CUT = 300                     # 한 줄에 넣는 글자 — 넘으면 앞만 두고 기록 자리를 붙인다
SAY_LINE = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?(?:넘김\([^)]*\)\s+)?(말씀|답) (\d+)\b")
PAIR_LINE = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?짝 (\d+):\s*(.*)$")
PAIR_KINDS = ("할 일", "답해 드림", "답", "홀딩", "몫 없음")


LEDGER_RE = re.compile(r"말씀 장부 \d{4}-\d{2}-\d{2}")


def is_ledger(t):
    """날짜 장부 카드인가 — 제목이 「말씀 장부 YYYY-MM-DD」 꼴 그대로일 때만(「말씀 장부 훅이 …」 같은 고침 카드는 장부가 아님)."""
    return bool(LEDGER_RE.fullmatch((t.get("text") or "").strip()))


def ledger_lines(memo):
    """(말씀 줄 {번호: 줄}, 짝 {번호: [짝 글]}) — 「답」 줄은 짝을 안 묻는다."""
    says, pairs = {}, {}
    for l in (memo or "").split("\n"):
        m = SAY_LINE.match(l)
        if m and m.group(1) == "말씀":
            says[int(m.group(2))] = l.strip()
        m = PAIR_LINE.match(l)
        if m:
            pairs.setdefault(int(m.group(1)), []).append(m.group(2).strip())
    return says, pairs


def ledger_open(memo):
    """짝 없는 말씀 줄 — [(번호, 줄)]."""
    says, pairs = ledger_lines(memo)
    return [(n, says[n]) for n in sorted(says) if n not in pairs]


def _ledger(ts, day):
    hits = [t for t in ts if t.get("text") == LEDGER_TITLE % day]
    return hits[0] if hits else None


def cmd_say(text, window, kind="말씀", note="", endq=""):
    """재권님 말씀 한 줄을 그날 장부 카드에 쌓는다 — 장부가 없으면 만들고, 어제 장부의 짝 없는 줄을 넘기고 닫는다.
    endq — 답이면 그 창 마지막 답 끝줄의 물음 글(짝을 그 물음 하나에만 단다 · 없으면 「짝 못 가림」)."""
    day = time.strftime("%Y-%m-%d")
    body = re.sub(r"\s+", " ", text or "").strip()
    if len(body) > SAY_CUT:
        body = body[:SAY_CUT] + " …" + ((" (기록 " + note + ")") if note else "")
    out = {}

    def change(doc):
        ts = tasks(doc)
        t = _ledger(ts, day)
        if t is None:
            ms = int(time.time() * 1000)
            t = {"id": "t%dl" % ms, "text": LEDGER_TITLE % day, "column": "doing", "subs": [], "links": [], "due": "",
                 "priority": "normal", "createdAt": ms, "updatedAt": ms, "tag": "룰·문서", "who": LEDGER_OWNER,
                 "work": "배분", "memo": "  %s 장부 — 훅이 말씀을 쌓고 작업우선순위가 줄마다 짝(--pair)을 단다" % now()}
            old = sorted([o for o in ts if is_ledger(o) and o.get("column") != "done"],
                         key=lambda o: o.get("text"))
            carried = 0
            for o in old:
                for n, l in ledger_open(o.get("memo")):
                    # 넘길 때 새 번호를 매긴다 — 옛 장부 여럿의 같은 번호가 겹쳐 하나로 셈되던 것(qa 시뮬 12-10) · 옛 날짜 · 번호는 괄호에
                    rest = re.sub(r"^\s*(?:\d{1,2}:\d{2}\s+)?(?:넘김\([^)]*\)\s+)?말씀 \d+\s*", "", l)   # body(오늘 말씀)와 이름이 겹치면 안 됨
                    carried += 1
                    t["memo"] += "\n  넘김(%s 말씀 %d) 말씀 %d %s" % (o["text"][-5:], n, carried, rest)
                o["column"] = "done"
                o["memo"] = (o.get("memo") or "").rstrip() + "\n  %s 장부 닫음 — 짝 없는 줄 %d 은 「%s」 로 넘김" % (now(), carried, t["text"])
                touch(o)
            ts.append(t)
            out["new"] = carried
        nums = [int(m.group(2)) for m in (SAY_LINE.match(l) for l in t["memo"].split("\n")) if m]
        n = max(nums) + 1 if nums else 1
        t["memo"] = t["memo"].rstrip() + "\n  %s %s %d %s: %s" % (now(), kind, n, window or "?", body)
        touch(t)
        out["n"] = n
        out["relay"] = relay_record(ts, window, kind, n, body, endq)
    apply(change)
    relay_write(out.get("relay"))
    return out


RELAY_LOG = "say-relay.log"        # 다른 창 답 · 말씀 한 줄씩 — 작업우선순위 · 창구 읽기 훅(tools/hook-idle-notify.py)이 넣는다
RELAY_DESK = seat_names.seat_who("총관리 직속 · 창구", ("홈페이지_정리",))        # 담당 파일 못 읽으면 옛 이름 · 창구 — 걸러 넣는 쪽(제 카드의 열린 물음 짝 · 메인 홀딩 카드 담당 창)
MAIN_HOLD = "메인 홀딩"


def _same_ask(q, endq):
    """카드 물음 글과 답 끝줄 물음 글이 같은 물음인가 — 띄어쓰기 · 꾸밈표를 빼고 한쪽 앞 스무 자가 다른 쪽에 드나."""
    norm = lambda x: re.sub(r"[\s▶─*`「」]+", "", re.sub(r"^\s*▶|^\s*답 기다림\([^)]*\)\s*—", "", x or ""))
    a, b = norm(q), norm(endq)
    return bool(a and b) and (a[:20] in b or b[:20] in a)


def relay_record(ts, window, kind, n, body, endq=""):
    """장부 한 줄의 넣기 기록 — 답이면 그 창 담당 카드의 열린 물음(없으면 창구 카드의 열린 물음) 가운데 그 창 마지막 답 끝줄 물음(endq)과
    같은 것 하나만 짝으로(구멍 15 — 짧은 답 하나가 열린 물음 둘에 붙음). 끝줄 물음을 못 받았거나 맞는 카드 물음이 없으면 빈 목록 + 「짝 못 가림」(지어내지 않음)."""
    lab = label_of(window or "") or (window or "")
    open_q = [(open_question(t.get("memo") or ""), (t.get("text") or "")[:30], label_of(who_of(t)) or who_of(t))
              for t in ts if t.get("column") != "done" and open_question(t.get("memo") or "")]
    if kind == "답":
        open_q = [q for q in open_q if endq and _same_ask(q[0], endq)]
    pairs = [q for q in open_q if q[2] == lab] if kind == "답" else []
    guess = False
    if kind == "답" and not pairs:
        pairs = [q for q in open_q if q[2] == RELAY_DESK]   # 제 창 물음이 없으면 창구 물음일 수 있음 — 짐작으로 표시
        guess = bool(pairs)
    held = any(MAIN_HOLD in (t.get("memo") or "") and (label_of(who_of(t)) or who_of(t)) == lab and t.get("column") != "done" for t in ts)
    return {"win": lab, "kind": kind, "n": n, "text": body[:120], "pairs": [{"q": q[:80], "card": c, "who": w} for q, c, w in pairs],
            "desk": held or any(w == RELAY_DESK for _, _, w in pairs), "guess": guess,
            "unpaired": ("짝 못 가림 — 끝줄 물음을 못 읽음" if not endq else "짝 못 가림 — 끝줄 물음과 맞는 카드 물음 없음") if kind == "답" and not pairs else ""}


def relay_write(rec):
    """넣기 기록 한 줄 — 「YYYY-MM-DD HH:MM<탭>json」 · 못 쓰면 조용히(장부 쓰기는 이미 끝남)."""
    if not rec or os.environ.get("KJC_SAY_RELAY", "on") != "on":
        return                          # 스위치가 꺼져 있으면 안 씀 — 켜는 날 쌓인 줄이 한꺼번에 들지 않게
    here = os.path.dirname(os.path.abspath(__file__))
    d = os.environ.get("KJC_IDLE_LOGDIR")
    if not d:
        try:                            # 세션 폴더 창도 개발 폴더 logs 한 곳에 — 읽기 훅이 그곳만 읽음
            sys.path.insert(0, here)
            import hook_main_copy
            d = os.path.join(hook_main_copy.main_root(here) or os.path.dirname(here), "logs")
        except Exception:               # 뿌리를 못 찾으면 이 폴더 logs
            d = os.path.join(os.path.dirname(here), "logs")
    try:
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, RELAY_LOG), "a", encoding="utf-8") as f:
            f.write("%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M"), json.dumps(rec, ensure_ascii=False)))
    except OSError:
        pass


def cmd_pair(n, pair):
    """장부 말씀 <번호> 에 짝 한 줄 — 할 일 <카드>[ / <하위>] · 답해 드림 HH:MM · 답 · 홀딩 <카드> · 몫 없음 — <까닭>. 여러 줄 된다."""
    pair = (pair or "").strip()
    if not pair.startswith(PAIR_KINDS):
        sys.exit("짝은 다섯 중 하나로 시작 — %s" % " · ".join(PAIR_KINDS))
    day = time.strftime("%Y-%m-%d")

    def change(doc):
        ts = tasks(doc)
        t = _ledger(ts, day)
        if t is None:
            sys.exit("오늘 장부가 없다 — 말씀이 아직 안 쌓였다")
        says, _ = ledger_lines(t.get("memo"))
        if n not in says:
            sys.exit("장부에 말씀 %d 이 없다(답 줄은 짝을 안 단다)" % n)
        if pair.startswith(("할 일 ", "홀딩 ")):
            ref = pair.split(" ", 2)[2] if pair.startswith("할 일 ") else pair.split(" ", 1)[1]
            card, _, sub = ref.partition(" / ")
            hits = [x for x in ts if card.strip() and card.strip() in x.get("text", "")]
            if len(hits) != 1:
                sys.exit("짝이 가리킨 카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), card))
            if sub.strip() and not any(sub.strip() in (x.get("text") or "") for x in hits[0].get("subs") or []):
                sys.exit("그 카드에 하위 항목 「%s」 이 없다 — 먼저 --sub 로 만드십시오" % sub.strip())
        t["memo"] = t["memo"].rstrip() + "\n  %s 짝 %d: %s" % (now(), n, pair)
        touch(t)
    apply(change)
    print("짝 %d — %s" % (n, pair))


def ledger_status(ts):
    """(짝 없는 줄 [(번호, 줄)], 안 끝난 할 일 [글]) — 오늘 장부(없으면 가장 늦은 장부) · 할 일은 어제 장부까지 본다(문안 5번)."""
    books = sorted([t for t in ts if is_ledger(t)], key=lambda t: t.get("text"))
    if not books:
        return [], []
    op = ledger_open(books[-1].get("memo"))
    left = []
    for b in books[-2:]:
        for n, prs in ledger_lines(b.get("memo"))[1].items():
            for pr in prs:
                if not pr.startswith("할 일 "):
                    continue
                ref = pr[len("할 일 "):]                # 앞 글자를 잘라 먹던 것(qa 시뮬 12-10 — 「할 일 」 은 넉 자)
                card, _, sub = ref.partition(" / ")
                hits = [x for x in ts if card.strip() and card.strip() in (x.get("text") or "")]
                if len(hits) != 1:
                    left.append("말씀 %d → %s (못 셈 — 카드 %d장 걸림)" % (n, ref[:60], len(hits)))   # 말없이 빠지지 않게
                    continue
                c = hits[0]
                if sub.strip():
                    done = any(sub.strip() in (x.get("text") or "") and x.get("done") for x in c.get("subs") or [])
                else:
                    done = c.get("column") == "done"
                if not done:
                    left.append("말씀 %d → %s" % (n, ref[:60]))
    return op, left


def cmd_ledger():
    """오늘 장부의 짝 없는 줄 — 없으면 종료 0 · 있으면 1 · 장부 없음 0."""
    doc, _ = read()
    t = _ledger(tasks(doc), time.strftime("%Y-%m-%d"))
    if t is None:
        print("오늘 장부 없음")
        return 0
    op = ledger_open(t.get("memo"))
    says, _ = ledger_lines(t.get("memo"))
    print("말씀 장부 — 말씀 %d · 짝 없음 %d" % (len(says), len(op)))
    for n, l in op:
        print("  " + l[:160])
    return 1 if op else 0


def sub_count_check(key, line):
    """끝의 정의 대조 줄의 「전체 N 중 M」 이 그 카드 하위 항목 수 · 끝난 수와 같은지 — 다르면 멈춤 · 하위가 없으면 지나감(못 셈).
    재권님 「기억에 기대지 말고 기록에 기대는 방향으로 해」 → 「이대로 해」(12-10 11:5x) — 「22 → 0」 을 고른 셈 하나로 닫은 일을 막는다."""
    m = LOOP_LINE.search(line)
    if not m:
        return
    try:
        doc, _ = read()
    except Unseen:
        return                                   # 못 보면 막지 않는다
    hits = [t for t in tasks(doc) if card_hit(t, key)]
    if len(hits) != 1 or not hits[0].get("subs"):
        return
    subs = hits[0]["subs"]
    got, total = loop_numbers(m)
    done = sum(1 for x in subs if x.get("done"))
    if (total, got) != (len(subs), done):
        sys.exit("끝의 정의 대조 수가 하위 항목과 다릅니다 — 적은 것 전체 %d 중 %d · 카드 하위 %d 중 끝 %d. "
                 "하위 항목을 맞추거나(--sub · --done \"<하위>\") 수를 카드대로 적으십시오 · 정말 다르게 셀 까닭이 있으면 --force"
                 % (total, got, len(subs), done))


# ── 갈림 ① ② 지킴 (2026-12-10 재권님 「응 좋아」 · 룰북 일하는방식 「업무 종류 셋 — 갈림길 셋 표 한 장」) ──
BRANCH_MODE = os.environ.get("KJC_BRANCH_MODE", "block")   # block 멈춤 · look 알리기만 — 재권님 여쭌 글 「멈추게」(12:0x) · qa 재생 ② 헛걸림 0 · ① 은 옛 카드 다시 배분만 알리기(아래)
WAY_GIVEN = False                                        # 이번 부름에 --way 를 함께 줬나(main 이 채움)
OK_TIME = re.compile(r"「응(?: [^」\n]{0,10})?」[^\n]{0,20}?\d{1,2}:\d[\dx]|응[」\s]*\(?\d{1,2}:\d[\dx]")   # 「응」 · 「응 만들어」 · 날짜 앞붙음 · 「11:2x」 꼴


def branch_note(msg, soft=False):
    """soft — 옛 카드(오늘 전 배분)에 걸린 것은 멈추지 않고 알리기만(qa 8765 재생 — 배분 줄 있는 옛 카드 15 다 종류 칸 없음)."""
    if BRANCH_MODE == "block" and not soft:
        sys.exit(msg + " (KJC_BRANCH_MODE=block)")
    print("알림 — " + msg, file=sys.stderr)


def branch_two(t):
    """만드는 카드(메모 첫 줄이 「그림 카드 …」)를 진행으로 둘 때 그 첫 줄에 「응」 시각이 없으면 알림 · 그림 카드가 아니면 지나감."""
    lines = [x.strip() for x in (t.get("memo") or "").split("\n") if x.strip()]
    if not lines or "그림 카드" not in lines[0]:
        return
    if not OK_TIME.search(lines[0]):
        branch_note("갈림 ② — 만드는 카드 첫 줄에 그림 「응」 시각이 없습니다 · 「그림 카드 「<제목>」 · 「응」 HH:MM · <보기 주소>」 꼴로(업무 디자인 「디자인 일 흐름」)")


def card_line(work, way, tag, memo):
    """진행 때 「이 카드」 한 줄 — 종류 · 쓸 스킬 · 바라보는 기둥 · 먼저 열 파일. 스킬은 그 업무 파일을 가리키는 스킬을 세어 찾는다(목록을 박지 않음)."""
    import glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skills = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(root, ".claude", "skills", "*", "SKILL.md"))
                    if (".claude/work/%s.md" % work) in open(f, encoding="utf-8").read())
    pillar = ""
    try:
        m = re.search(r"\*\*바라보는 기둥\*\* — (.+)", open(os.path.join(root, ".claude", "work", work + ".md"), encoding="utf-8").read())
        pillar = m.group(1).strip() if m else ""
    except Exception:
        pass
    first = "holdings/CLAUDE.md" if tag == "차트·모달" else ""
    bits = ["종류 %s(%s)" % (way, WAYS.get(way, "?")) if way else "종류 칸 없음 — `--way 1|2`(그림 듦 · 그림 없음 — 갈림 ①)"]
    bits.append("쓸 스킬 %s" % (" · ".join(skills) if skills else "없음"))
    if pillar:
        bits.append("바라보는 기둥 %s" % pillar)
    if first:
        bits.append("먼저 열 파일 %s(읽기 도구로)" % first)
    out = "[이 카드] " + " / ".join(bits)
    if not re.search(r"걸리는 줄", memo or ""):
        out += "\n  알림 — 첫 진행 줄에 「종류 <수> · 걸리는 줄 <업무 룰 절 이름 하나>」 를 적어 주십시오(검수가 그 줄로 대 봄 · 알리기만)"
    return out


OUT_BUDGET = 20000   # 카드 도구가 한 번에 찍는 업무 룰 글자 — 명령 출력이 잘리는 문턱(3만 자 근처 · qa) 안 · 넘는 업무는 파일 자리만


def work_rules_out(card):
    """카드를 담당 세션이 진행으로 둔 때 그 업무 룰 본문을 찍는다 — 도구 출력이 세션 문맥에 든다(「업무 룰」 · 12-08).
    남의 카드를 만질 때(작업우선순위 · 창구의 --assign · --doing)는 안 찍는다 · 한 문맥에 업무마다 한 번(시작 훅이 비움)."""
    if not card:
        return
    _text, who, col, work = card[:4]
    way, tag, memo = (card + (None, None, ""))[4:7]
    if FORCED_LABEL or os.environ.get("KJC_BOARD_LABEL", "").strip():
        return                     # --label · KJC_BOARD_LABEL 로 남의 이름을 빌려 쓴 호출(환경값 길은 qa 12-10 찾음) — 부른 세션의 업무가 아니다(작업우선순위 17:2x 짚음)
    me = session_name()
    if not work or col != "doing" or not me or who != label_of(me):
        return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import work_rules
    new = [w for w in work_rules.expand([work]) if w not in work_rules.seen(me)]
    pts = [w for w in work_rules.pointed() if w not in work_rules.seen(me) and "함께:" + w not in work_rules.seen(me)]   # 「함께 넣는 업무」 — 시작 글과 같게 자리만(qa 18:03 짚음) · 한 번 알린 것은 「함께:」 표시로(본문 넣기 표시와 따로)
    if work not in (work_rules.standing(me) or []):   # 늘 하는 업무 카드는 종류 셋에 안 맞아 한 줄을 안 찍는다(창구 검토)
        try:
            print(card_line(work, way, tag, memo))
        except Exception as e:
            print("[이 카드] 못 셈(%s)" % type(e).__name__)
    if pts:
        print("[업무 룰 · 함께] %s — 본문은 그 일을 할 때 읽기 도구(Read)로 연다"
              % " · ".join("%s(`.claude/work/%s.md`)" % (w, w) for w in pts))
    if not new:
        if pts:
            work_rules.mark(me, ["함께:" + w for w in pts])   # 본문 넣을 것이 없어도 「함께」 줄은 본 것으로
        return
    pages, used, rest = [], 0, []
    for w in new:
        body = "\n\n".join(work_rules.pages([w], budget=10 ** 9, expand_it=False))
        if used + len(body) > OUT_BUDGET and pages:
            rest.append(w)
            continue
        pages.append(body)
        used += len(body)
    print("\n\n".join(pages))
    if rest:
        print("[업무 룰 · 넘침] %s — 출력이 길어 본문은 안 찍음 · 읽기 도구(Read)로 연다" % " · ".join("`.claude/work/%s.md`" % w for w in rest))
    new = [w for w in new if w not in rest]
    work_rules.mark(me, new + ["함께:" + w for w in pts])   # 「함께」 줄도 한 번만 — 부를 때마다 찍던 것(qa 재생 12-10 · 작업우선순위 창 41 번) · 본문 표시와 따로라 뒤에 그 업무 카드면 본문이 실림
    work_rules.log("카드 도구 넣음 %s — %s" % (me, work))


CHECK_HEAD = "재는 명령: "
CHECK_TIMEOUT = 5            # 재는 명령 한 번의 한도(초) — 넘으면 「못 잼」 으로 두고 물음을 그대로 둔다


def open_check(memo):
    """답이 안 붙은 마지막 「묻는 중:」 뒤의 「재는 명령:」 — 없으면 None."""
    cmd = None
    for ln in memo.split("\n"):
        m = ASK_HEAD.match(ln)
        if m:
            cmd = None                       # 새 물음 · 답이 오면 앞 명령은 버린다
            continue
        t = re.sub(r"^\s*(\d{1,2}:\d{2}\s+)?", "", ln)
        if t.startswith(CHECK_HEAD):
            cmd = t[len(CHECK_HEAD):].strip()
    return cmd if open_question(memo) else None


def cmd_check_run():
    """이 세션의 열린 손일 물음마다 「재는 명령」 을 돌려 종료 0 이면 「답: 됨(HH:MM 잼)」 으로 닫는다 (2026-12-08 재권님 「응」 ·
    「재권님께 보고하기 전에 확인을 정확히」 · 「이부분도 항상 공유가 바로 되도록」). 명령은 묻는 세션이 적은 읽기 명령이다.
    닫은 수를 찍고 종료 0 · 못 보면 2."""
    import subprocess
    label = label_of(session_name())
    if not label:
        print("세션 이름을 못 얻었다 — --label <담당>")
        return 2
    try:
        doc, _ = read()
    except Unseen as e:
        print("보드를 못 봤다(%s)" % e)
        return 2
    closed = []
    for t in tasks(doc):
        if who_of(t) != label or (t.get("column") or "todo") == "done":
            continue
        cmd = open_check(t.get("memo") or "")
        if not cmd:
            continue
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, timeout=CHECK_TIMEOUT)
        except Exception:
            continue                         # 못 잼 — 물음은 그대로
        if r.returncode == 0:
            try:
                cmd_note(t.get("text") or "", "답: 됨(%s 잼 — 재는 명령)" % time.strftime("%H:%M"), None, None)
                closed.append((t.get("text") or "")[:50])
            except (SystemExit, Unseen):
                pass
    for c in closed:
        print("  닫음(재는 명령 종료 0) — %s" % c)
    return 0


if __name__ == "__main__":
    try:                                    # 세션 폴더 판이 낡아도 개발 폴더 판으로 돈다 — 작업 폴더(cwd)는 그대로라 git 셈은 그 폴더 것
        import hook_main_copy
        hook_main_copy.run_main_copy(__file__)
    except Exception:                       # 바꿔 돌기를 못 하면 이 판으로 돈다(하던 대로)
        pass
    sys.exit(main(sys.argv[1:]))
