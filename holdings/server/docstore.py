# -*- coding: utf-8 -*-
"""파일을 **안전하게** 쓴다.

2026-09-22 지시 — 키 파일을 바로 덮어쓰는 세 곳을 고치라고 하셨다.

두 켜다.

    write_json_atomic   파일 하나를 안전하게 쓴다. 키 파일·토큰 캐시도 이것을 쓴다
    read_doc/write_doc  그 위에 얹은 **문서 층**. 이름으로 읽고 쓴다


■ 이 층이 아는 것과 모르는 것

    층이 안다        문서 하나를 안전하게 읽고 쓰기 · 이름 규칙 · 경로 · 직전 것 보관
    쓰는 쪽이 안다    **무엇을 목록으로 둘지 · 커서를 어디 둘지 · 며칠을 남길지**

`index.json` 도 **그냥 문서 하나**다. 부르는 쪽이 `write_doc("ai-analysis-index", …)`
로 쓰면 되고 이 층은 그것이 목록인지 모른다. 그래야 **안 쓰는 쪽이 안 쓰는 것을
지고 가지 않는다** — 데일리분석은 열 개뿐이라 목록도 커서도 안 쓴다.


■ 왜 다섯이 같은 것을 쓰는가

프로젝트 · AI 작업 · 검수 보드 셋에 AI 분석과 데일리분석이 더해져 **다섯**이다.
`CLAUDE.md` 「저장은 이 PC 안에만 둔다」 가 **이미 「세 번째라 걸린다」** 고 적어
두었고, 여기서 각자 만들면 복제가 다섯이 된다.

    한 곳에 모을 것   persistLocal · loadFromServer · syncToServer · serverAlive · 경로

**그중 아래 켜(서버 쪽)가 이 파일이다.** 위 켜(화면의 localStorage 동기화)는
보드 셋만 쓰므로 그쪽에 둔다 — 화면은 파일을 못 쓰고 서버는 localStorage 가 없다.


■ 왜 필요한가

저장소를 훑어 보니 **`os.replace` 와 `os.rename` 을 쓰는 곳이 하나도
없었다**(2026-09-22 실측). `open(path, "w")` 는 **여는 순간 파일을 비운다.**
거기서 프로그램이 죽거나 디스크가 차면 **원본도 새것도 없다.**

    holdings/server/setup_dart.py   secrets.json 을 바로 덮어씀
    holdings/server/setup_kis.py    〃
    holdings/server/kis_proxy.py    토큰 캐시를 바로 덮어씀

토큰 캐시는 깨져도 다시 받으면 된다. **`secrets.json` 은 깨지면 KIS·DART
키가 날아간다** — gitignore 라 저장소에도 없고 되살릴 곳이 없다.


■ 어떻게 막나

    ①  같은 폴더의 임시 파일에 다 쓴다
    ②  os.replace 로 제자리에 옮긴다     ← **원자적이다. 중간 상태가 없다**

**같은 폴더**여야 한다. 다른 드라이브로 `os.replace` 하면 원자성이 깨진다.

①에서 죽으면 원본은 손도 안 댄 상태다. ②는 쪼개지지 않으므로 읽는 쪽은
**옛 내용이나 새 내용 중 하나**를 본다 — 반쪽짜리를 보는 일이 없다.


■ 키를 다루므로

**값을 예외 메시지에 싣지 않는다.** 실패하면 경로만 말한다.
9월 14일에 OpenDART 키가 오류 메시지로 샌 적이 있다.
"""

import io
import json
import os
import subprocess
import tempfile
import threading
from datetime import datetime
import time


def _replace_with_retry(tmp, path, tries=12):
    """`os.replace` 를 다시 해 본다. **윈도우라서 필요하다.**

    2026-09-22 실측 — 읽는 쪽 넷이 계속 열었다 닫는 동안 쓰기를 20번 했더니
    **`PermissionError: [WinError 5]` 로 죽었다.**

    윈도우는 **그 파일을 열어 둔 프로세스가 있으면 rename 을 막는다.**
    POSIX 는 막지 않아서, 리눅스에서만 재 봤으면 못 봤을 자리다.

    읽기는 아주 짧으므로 잠깐 기다렸다 다시 하면 된다. 12번(총 0.78초)
    안에 안 되면 올려보낸다 — 조용히 넘기면 **안 써졌는데 썼다고 믿는다.**

    이것은 원자성을 깨지 않는다. `os.replace` 자체는 여전히 쪼개지지 않고,
    **되냐 안 되냐만** 다시 묻는 것이다.
    """
    for i in range(tries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.01 * (i + 1))


def write_json_atomic(path, data, indent=2):
    """`data` 를 `path` 에 JSON 으로 **안전하게** 쓴다.

    쓰다가 죽어도 `path` 는 **옛 내용 그대로** 남는다.

    비어 있는 것(None · {} · [])은 **쓰지 않고** False 를 돌려준다.
    빈 값으로 덮는 것이 가장 흔한 사고인데, 그때는 파일이 멀쩡해 보여서
    눈치채기 어렵다 — 「없다」 와 「빈 값이 들어왔다」 를 여기서 가른다.

    Returns:
        True  썼다
        False 비어 있어서 안 썼다
    """
    if data is None or (isinstance(data, (dict, list, str)) and len(data) == 0):
        return False

    path = os.path.abspath(path)
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)

    body = json.dumps(data, ensure_ascii=False, indent=indent) + "\n"

    # 같은 폴더에 만든다 — 다른 드라이브로 옮기면 원자성이 깨진다
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".json")
    try:
        with io.open(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
            f.flush()
            # 디스크까지 내려보낸다. 여기까지 와야 ② 가 의미가 있다 —
            # 캐시에만 있으면 전원이 끊길 때 빈 파일이 남을 수 있다
            os.fsync(f.fileno())
        _replace_with_retry(tmp, path)
        return True
    except Exception:
        # 임시 파일을 남기지 않는다. 지우기에 실패해도 원본은 멀쩡하다
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        # **값을 싣지 않는다.** 경로만 올려보낸다
        raise IOError("파일을 쓰지 못했습니다: %s" % path)


def read_json(path, default=None):
    """읽는다. 없거나 깨졌으면 `default` 를 돌려준다.

    깨진 파일을 예외로 올리면 부르는 쪽마다 try 를 쓰게 된다.
    여기서 한 번만 가른다.
    """
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# ── 문서 층 ───────────────────────────────────────────────────
#
# 이름 규칙과 응답 모양은 **옛 배포본 워커(`board-api.js` · 2026-10-06 에 지움 —
# 내용은 `git log -- projects/worker` 로 본다)를 그대로 흉내** 낸다. `CLAUDE.md` 가 그렇게 정해 뒀다 —
#
#     맥미니 서버가 나중에 같은 모양으로 응답하면 **화면은 한 줄도 안 고치고**
#     주소만 바꾸면 된다. 모양이 같아야 아래 공용 모듈에 분기가 안 생긴다.
#
# 그래서 새로 설계하지 않는다.

import re

# 옛 워커(`board-api.js`)의 정규식과 **같은 규칙**이다. 한글은 못 쓴다.
NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

# 경로는 **여기 한 곳**에서 정한다. 맥미니 서버가 생기면 이 줄만 고친다.
DOC_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "data", "docs")
HISTORY_DIRNAME = "history"

# ── 저장본을 git 으로 남긴다 (2026-10-01 지시) ──────────────────
#
# 재권님 지시 — 「동시에 저장할 때 덮어쓰이는 것을 git 으로 막는다」.
#
# ⚠️ **git 의 값은 「막는 것」 이 아니라 「되살리는 것」 이다** (2026-10-01 실측).
# 막는 일은 `if_updated_at`(409)이 이미 한다 — 깨봐서 확인했다(낡은 값으로
# 쓰면 409 가 나고 **값이 안 바뀐다**). git 으로 **합치는 것**은 재보니 값이
# 작았다 — `git merge-file` 로 3-way merge 를 재니
#
#     메모만 서로 다른 카드에서 고침   →  **자동 병합** (양쪽이 다 산다)
#     같은 카드를 둘이 고침            →  충돌
#     **둘이 각각 새 카드를 만듦**      →  **충돌** ← 가장 흔하다
#
# 새 카드는 배열 끝에 붙어 **둘이 같은 줄을 고친다.** 그래서 합치기(C)는
# 미뤘고, 여기서는 **되살리기**만 한다.
#
# **원격은 두지 않는다** — 「저장은 이 PC 안에만」. 맥미니에 백업서버가
# 생기면 그때 정한다.
#
# **`history/` 는 담지 않는다.** git 이 그 일을 대신하므로 둘 다 담을 이유가
# 없고, 2026-10-01 에 **177개 12MB** 라 첫 커밋이 통째로 커진다.
# **지우는 것은 따로다** — git 이 도는 것을 확인하기 전에 지우면 **둘 다
# 없는 순간**이 생긴다 (창구 판단 · 재권님께 여쭌 뒤).
#
# ⚠️ **`git add -A` 를 쓰지 않는다.** 저장소가 따로라 섞일 것이 없어도
# **그 형태를 손에 익히지 않는다** — 「절대 쓰지 않는 명령」 그대로다.
# 담을 파일을 **이름으로** 적는다. 의도도 그쪽이 정확하다.
#
# **실패해도 저장을 막지 않는다.** git 은 덤이고, 여기서 멈추면
# **백업 실패가 저장 실패가 된다** — `history/` 복사가 이미 그 모양이다.
GIT_ON = (os.environ.get("KJC_DOCS_GIT") or "1").strip().lower() not in (
    "0", "false", "no", "off")
GIT_TIMEOUT = 5
_git_stat = {"commits": 0, "fails": 0, "lastError": None, "ready": None}


def _git(args):
    """`DOC_ROOT` 에서 git 을 부른다. 되면 True — **예외를 밖으로 안 낸다.**"""
    try:
        r = subprocess.run(["git"] + args, cwd=DOC_ROOT,
                           capture_output=True, timeout=GIT_TIMEOUT)
        return r.returncode == 0
    except Exception as e:
        _git_stat["lastError"] = type(e).__name__
        return False


def _git_ready():
    """저장소가 없으면 만든다. **한 번만 돈다.**"""
    if not GIT_ON:
        return False
    if _git_stat["ready"] is not None:
        return _git_stat["ready"]
    ok = False
    try:
        os.makedirs(DOC_ROOT, exist_ok=True)
        if os.path.isdir(os.path.join(DOC_ROOT, ".git")):
            ok = True
        elif _git(["init", "-q", "."]):
            _git(["config", "user.email", "board@kjcstudio.local"])
            _git(["config", "user.name", "KJC Board"])
            ign = os.path.join(DOC_ROOT, ".gitignore")
            if not os.path.exists(ign):
                io.open(ign, "w", encoding="utf-8", newline="\n").write(
                    "# git 이 저장본을 남기므로 이 폴더는 담지 않는다 (2026-10-01)\n"
                    "%s/\n" % HISTORY_DIRNAME)
            names = [n + ".json" for n in list_docs()]
            if names:
                _git(["add", "--"] + names)
            _git(["add", "--", ".gitignore"])
            _git(["commit", "-q", "-m", "보드 첫 커밋 — 지금 상태"])
            ok = True
    except OSError as e:
        _git_stat["lastError"] = type(e).__name__
    _git_stat["ready"] = ok
    return ok


def _git_covers():
    """git 이 저장본을 대신 남겨 주고 있나 — `history/` 복사를 건너뛸지 가른다.

    켜져 있고 · 저장소가 준비됐고 · **이번 실행에서 실패가 0** 일 때만 참이다.
    실패를 한 번이라도 봤으면 재시작 전까지 복사로 돌아간다 — 실패가 이어지는지
    한 번뿐인지 가를 값을 박지 않으려고 보수적으로 간다.
    """
    return _git_ready() and _git_stat["fails"] == 0


def _git_commit(name):
    """그 문서만 담아 커밋한다. **`_write_lock` 안에서만 부른다** —
    동시에 부르면 git 의 `index.lock` 이 부딪힌다.

    **바뀐 것이 없으면 커밋이 실패하는데 그것은 정상이다** — 같은 내용을
    다시 쓴 경우다. 그래서 `add` 만 보고 센다.
    """
    if not _git_ready():
        return
    if not _git(["add", "--", name + ".json"]):
        _git_stat["fails"] += 1
        return
    if _git(["commit", "-q", "-m", "보드 저장 — %s" % name]):
        _git_stat["commits"] += 1
        _git_gc_daily()


# ── 하루 한 번 묶는다 (2026-10-14 재권님 「가」) ─────────────────
#
# 저장마다 커밋이 낱개 파일로 쌓여 2026-10-14 에 `.git` 이 856MB(낱개 10,319개 ·
# 한 번도 안 묶임)였다. 손으로 한 번 묶으니 8MB · 커밋 3,437 그대로 · fsck 0.
# git 이 스스로 묶는 자동 정리(`gc --auto`)가 왜 안 돌았는지는 못 갈랐다 —
# 그래서 기대지 않고 여기서 부른다.
#
# **지우는 것이 아니라 묶는 것이다** — 커밋 · 저장본은 하나도 안 빠진다.
# **기다리지 않는다** — 따로 띄워 저장을 안 막는다. git 이 자기 잠금으로
# 커밋과 부딪히지 않게 한다. 실패해도 다음 날 다시 돈다.
GC_EVERY_SEC = 24 * 3600


def _git_gc_daily():
    now = time.time()
    if now - _git_stat.get("gcAt", 0) < GC_EVERY_SEC:
        return
    _git_stat["gcAt"] = now
    try:
        subprocess.Popen(["git", "gc", "-q"], cwd=DOC_ROOT,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception as e:
        _git_stat["lastError"] = type(e).__name__


def git_status():
    """`/api/board/health` 가 낸다 — **돌고 있나**를 눈으로 보는 자리다.

    **커밋 수를 git 에게 직접 묻는다.** `_git_stat` 은 재시작하면 0 이 되는데,
    그것만 내면 **「한 번도 안 돌았다」 와 「방금 떴다」 가 안 갈린다.**
    """
    out = {"on": GIT_ON, "ready": bool(_git_stat["ready"]),
           "commitsThisRun": _git_stat["commits"],
           "fails": _git_stat["fails"], "lastError": _git_stat["lastError"]}
    if not GIT_ON:
        return out
    try:
        r = subprocess.run(["git", "rev-list", "--count", "HEAD"],
                           cwd=DOC_ROOT, capture_output=True,
                           timeout=GIT_TIMEOUT, text=True)
        out["commitsTotal"] = int(r.stdout.strip()) if r.returncode == 0 else None
        r2 = subprocess.run(["git", "log", "-1", "--format=%cI"],
                            cwd=DOC_ROOT, capture_output=True,
                            timeout=GIT_TIMEOUT, text=True)
        out["lastCommitAt"] = r2.stdout.strip() or None if r2.returncode == 0 else None
    except Exception as e:
        out["lastError"] = type(e).__name__
    return out


class DocNameError(ValueError):
    """이름이 규칙에 안 맞는다. 부르는 쪽이 400 으로 돌려주면 된다."""


def _path(name):
    if not isinstance(name, str) or not NAME_RE.match(name):
        # **이름을 그대로 싣지 않는다.** `../` 같은 것이 로그에 남으면
        # 그 자체가 무엇을 시도했는지 알려준다. 길이만 적는다.
        raise DocNameError("문서 이름이 규칙에 안 맞습니다 (%d자). "
                           "영문·숫자·밑줄·붙임표 1~40자만 됩니다" % len(str(name)))
    return os.path.join(DOC_ROOT, name + ".json")


class DocConflict(Exception):
    """내가 읽은 뒤에 남이 썼다.

    **`updatedAt` 만 들고 있다. 데이터는 안 싣는다.**

    화면은 그것으로 **「내가 낡았다」 를 알 뿐**이고, **합치려면 다시 GET 해야
    한다.** 그 한 번을 아껴 주지 못한다.

    **왜 안 싣나**

        문서 전체를 409 에 실으면 **무겁다**
        그 순간 값이라 **받아서 합치는 사이 또 낡는다** — 여러 세션이 초 단위로 쓴다
        **다시 GET 이 그때의 최신**을 준다

    ⚠️ **전에 이 주석이 「다시 읽으러 안 나가도 된다」 로 읽히게 적혀 있었다**
    (2026-09-30). 그 말이 검수 세션을 거쳐 화면 쪽까지 갔고, **`주식페이지_개발1`
    이 8768 에서 재보고 `data` 가 없는 것을 찾았다.** **막은 것보다 더 막았다고
    적으면 읽는 쪽이 없는 것을 있다고 믿는다.**
    """

    def __init__(self, current):
        super().__init__("그 사이에 남이 썼습니다")
        self.current = current


# ── 견주고 쓰는 것을 한 덩어리로 묶는다 ────────────────────────────
#
# 견준 뒤 쓰기 전에 남이 끼어들면 **막으려던 그 일이 그대로 난다.**
# 이 서버는 **한 프로세스**라 스레드 잠금이면 된다 —
# 다른 포트는 `DOC_ROOT` 가 `__file__` 기준이라 **애초에 다른 파일**을 본다.
#
# ⚠️ **잠금과 `if_updated_at` 은 서로 다른 것을 막는다.** 락만 보고 안심하면
# 안 된다 — 락이 있어도 **덮어쓰기는 그대로 난다.**
#
#     잠금            **같은 프로세스 안**의 경합 — 견준 뒤 쓰기 전 그 틈
#     if_updated_at   **화면이 늦게 보내는 것** — 읽고 한참 뒤에 PUT 한다
#
# **앞은 밀리초, 뒤는 몇 분짜리다.** 사람이 보드를 열어 두고 한참 뒤에 저장하는
# 것은 **락으로 못 막는다** — 그 사이 락은 몇 번이고 풀렸다 잠긴다.
#
# ⚠️ **프로세스가 여럿이 되면 이 잠금은 못 막는다.** 지금은 보드가 8765
# 하나뿐이라 충분하다(2026-09-30 실측 — 메인만 문서 12·기록 32, 나머지 폴더는
# 거의 비었다). **「폴더마다 다른 보드」 를 하나로 합치는 날** 프로세스가
# 여럿이 되고, 그때는 **파일 락**이 필요하다 (`kis_proxy.py` 의 `RATE_FILE`
# 이 그 꼴이다). **`if_updated_at` 견주기는 그때도 그대로 듣는다.**
_write_lock = threading.Lock()


def doc_updated_at(name):
    """이 문서가 마지막으로 바뀐 때. 없으면 `None`.

    **파일 시각(mtime)을 쓴다.** 저장하는 값 안에 넣으면 그 값이 데이터가 되어
    화면이 그것까지 돌려보내야 하고, 빠뜨리면 조용히 어긋난다.

    ⚠️ **워커는 D1 의 `updated_at` 을 낸다.** 이름과 자리는 같고 **값의 생김새는
    다르다** — 저장소가 다르기 때문이다. **견주는 것은 같은 서버가 낸 것끼리**라
    문제가 없지만, **두 쪽 값을 섞어 견주면 안 된다.**
    """
    try:
        return datetime.fromtimestamp(os.path.getmtime(_path(name))).isoformat(
            timespec="microseconds")
    except OSError:
        return None


def read_doc(name):
    """문서를 읽는다. 없거나 깨졌으면 None.

    「없다」 와 「빈 것이 들어 있다」 는 다르다 — 빈 문서는 `write_doc` 이
    애초에 안 쓰므로, None 이면 **정말 없는 것**이다.
    """
    return read_json(_path(name), None)


def write_doc(name, data, history=True, if_updated_at=None):
    """문서를 **안전하게** 쓴다.

    하는 일이 넷이고 **순서가 뜻을 가진다.**

        ①  이름을 검사한다
        ②  **빈 것이면 안 쓴다** — None · {} · [] · ""
        ③  history=True 면 원본을 history/ 로 **복사**
        ④  write_json_atomic 으로 제자리에

    **②가 ③보다 앞이다.** 빈 값이 들어오면 직전 것도 안 밀린다. 뒤집으면
    빈 값이 열 번 들어올 때 history 까지 빈 값으로 채워져 **되살릴 것이
    없어진다** (2026-09-22 에 `주식페이지_개발2` 와 정리한 자리).

    **history 는 「안전하게 쓴다」 의 일부지 정책이 아니다.** 며칠을 남길지는
    쓰는 쪽이 정한다 — 이 층은 오래된 것을 지우지 않는다.

    **`if_updated_at` 을 주면 견준다.** 내가 읽은 뒤에 남이 썼으면
    `DocConflict` 를 던지고 **아무것도 안 쓴다.**

        준다       견준다 — 어긋나면 `DocConflict`
        **안 준다**  **지금처럼 그냥 쓴다** ← 옛 화면이 안 깨진다

    **뒤쪽이 중요하다.** 화면이 아직 안 고쳐진 동안에도 보드는 돌아야 한다.
    「늘 막는 검사는 검사가 아니다」 와 같은 자리다 — 안 보내는 쪽을 막으면
    **고치는 동안 보드를 아무도 못 쓴다.**

    Returns:
        True  썼다
        False **비어 있어서 안 썼다** — 원본은 그대로다

    Raises:
        DocConflict  `if_updated_at` 이 지금 값과 다르다
    """
    path = _path(name)

    # ② 빈 것이면 여기서 멈춘다. write_json_atomic 도 같은 검사를 하지만,
    #    그쪽까지 가면 ③ 이 이미 돌아 history 가 밀린 뒤다.
    if data is None or (isinstance(data, (dict, list, str)) and len(data) == 0):
        return False

    return write_doc_at(name, data, history, if_updated_at)[0]


def write_doc_at(name, data, history=True, if_updated_at=None):
    """`write_doc` 과 같고, **그 쓰기가 남긴 `updatedAt` 을 잠금 안에서 함께** 낸다 — `(썼나, 시각)`.

    **잠금 밖에서 시각을 따로 읽으면 남의 쓰기 시각이 섞인다** (2026-12-03 · 보드 메모 줄이 사라짐).
    화면 저장층(`projects/js/board-store.js`)은 쓰기 응답의 시각을 다음 쓰기의 기준으로 쓰는데,
    내 쓰기와 시각 읽기 사이에 남이 쓰면 **남의 시각을 내 내용의 시각으로** 들고 있게 되고,
    다음 쓰기가 409 를 지나 남의 것을 덮는다. 시각은 쓴 그 자리에서 읽는다."""
    path = _path(name)
    if data is None or (isinstance(data, (dict, list, str)) and len(data) == 0):
        return False, doc_updated_at(name)
    with _write_lock:
        wrote = _write_locked(name, path, data, history, if_updated_at)
        return wrote, doc_updated_at(name)


def read_doc_at(name):
    """문서와 그 `updatedAt` 을 함께 — `(내용, 시각)`. **시각을 먼저 읽는다** (2026-12-03).

    내용을 먼저 읽고 시각을 나중에 읽으면, 그 사이 남이 쓴 경우 **옛 내용 + 새 시각** 이 나간다.
    받은 쪽이 그것을 고쳐 PUT 하면 시각이 맞아 409 를 지나고 **남의 쓰기가 조용히 사라진다** —
    보드 메모 줄이 덮이던 까닭이다(시험 서버 재현: 여섯이 겹쳐 쓰면 240 줄 중 9~18 줄 사라짐 → 이 순서로 0).
    시각을 먼저 읽으면 거꾸로 **새 내용 + 옛 시각** 이 될 수 있는데, 그때는 다음 PUT 이 409 로 막혀 다시 읽는다 — 덮지 않는다.
    잠금을 잡지 않는다 — 쓰기 잠금은 git 커밋까지 쥐고 있어 읽기가 그만큼 늦어진다."""
    at = doc_updated_at(name)
    return read_doc(name), at


def _write_locked(name, path, data, history, if_updated_at):
    """**견주기와 쓰기를 한 덩어리로.** 잠금 밖에서 나눠 하면
    견준 뒤 쓰기 전에 남이 끼어들어 **막으려던 그 일이 그대로 난다.**"""
    # ②' 내가 읽은 뒤에 남이 썼나. **안 보냈으면 안 견준다** (옛 화면 호환)
    if if_updated_at is not None:
        now_at = doc_updated_at(name)
        if now_at != if_updated_at:
            raise DocConflict(now_at)

    # ③ 원본이 있으면 남긴다. **이동이 아니라 복사**다 —
    #    옮기면 그 순간 제자리가 비고, 거기서 죽으면 읽는 쪽은 빈 자리를 본다.
    #
    #    **git 이 돌고 있으면 건너뛴다 (2026-10-03 재권님 「(가)」).** 아래
    #    `_git_commit` 이 같은 일을 대신하는데 복사까지 하면 history/ 가 끝없이
    #    쌓인다(그날 1,000개 넘게 · 250MB 안팎). **있는 것은 지우지 않는다** —
    #    지우는 것은 따로 여쭌다. git 이 꺼졌거나(`KJC_DOCS_GIT=0`) 이번 실행에서
    #    **한 번이라도 실패했으면** 예전처럼 복사한다 — 백업이 둘 다 없는 순간을
    #    만들지 않는다.
    if history and os.path.exists(path) and not _git_covers():
        try:
            hdir = os.path.join(DOC_ROOT, HISTORY_DIRNAME)
            os.makedirs(hdir, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            with io.open(path, "r", encoding="utf-8") as src:
                body = src.read()
            with io.open(os.path.join(hdir, "%s-%s.json" % (name, stamp)),
                         "w", encoding="utf-8", newline="\n") as dst:
                dst.write(body)
        except OSError:
            # 직전 것을 못 남겨도 **새 것은 쓴다.** 여기서 멈추면
            # 백업 실패가 저장 실패가 된다.
            pass

    wrote = write_json_atomic(path, data)
    if wrote:
        # **잠금 안이다.** 밖에서 부르면 동시 커밋이 `index.lock` 에서 부딪힌다.
        _git_commit(name)
    return wrote


def list_docs(prefix=""):
    """문서 이름 목록. `history/` 는 안 센다.

    파일이 곧 목록이다 — 따로 목록 파일을 두면 「파일은 있는데 목록에 없는」
    어긋남이 생긴다. 목록 파일이 필요한 쪽은 그것도 문서로 쓰면 된다.
    """
    try:
        names = os.listdir(DOC_ROOT)
    except OSError:
        return []
    out = []
    for f in names:
        if not f.endswith(".json"):
            continue
        n = f[:-5]
        if NAME_RE.match(n) and n.startswith(prefix):
            out.append(n)
    return sorted(out)


def list_history(name):
    """그 문서의 직전 것들. 오래된 것부터."""
    hdir = os.path.join(DOC_ROOT, HISTORY_DIRNAME)
    try:
        names = os.listdir(hdir)
    except OSError:
        return []
    head = name + "-"
    return sorted(f[:-5] for f in names if f.startswith(head) and f.endswith(".json"))


# ── 카드에 붙인 파일 (2026-11-07 재권님 「프로젝트에서 카드 작성할때 첨부파일 이미지도 추가가능하게 개선해줘」 ·
#    「보드에 이미지 도 첨부할수있게 해줘」) ──────────────────────────────────────────────
#
# 파일은 문서(JSON) 안에 넣지 않는다 — 보드 문서는 저장할 때마다 통째로 오가서, 그림을 넣으면 저장 한 번이 수 MB 가 된다.
# **문서 옆 `files/` 에 따로 두고 카드에는 이름표(id · 이름 · 크기)만 남긴다.**
# 이 PC 안에만 있다(「저장은 이 PC 안에만 둔다」) — git 저장소(`.git`)는 문서를 **이름으로만** 담으므로(`_git_ready`) 여기 파일은 안 들어간다.
# 한 번 넣은 파일은 고치지 않는다(이름이 곧 내용) — 그래서 덮어쓰기 · 되살리기가 필요 없다.
# 카드에서 지워도 파일은 남는다 — 다른 카드 · 되돌린 저장본이 가리킬 수 있어서다.
FILE_DIRNAME = "files"
FILE_MAX_BYTES = 10 * 1024 * 1024          # 한 파일 크기 한도 — 화면은 /api/board/health 로 받는다(박지 않는다)
FILE_TYPES = {                             # 받는 종류 → 붙일 확장자. 그림과 PDF 만(브라우저가 열어도 스크립트가 안 도는 것)
    "image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp",
    "application/pdf": ".pdf",
}
_FILE_RE = re.compile(r"^[0-9a-z]{8,40}\.(png|jpg|gif|webp|pdf)$")


class FileRefused(ValueError):
    """받지 않는 파일 — `status` 는 응답 코드(400 종류 · 413 크기)."""
    def __init__(self, msg, status=400):
        ValueError.__init__(self, msg)
        self.status = status


def save_file(raw, ctype):
    """파일 하나를 `files/` 에 쓰고 id(파일 이름)를 돌려준다."""
    ctype = (ctype or "").split(";", 1)[0].strip().lower()
    ext = FILE_TYPES.get(ctype)
    if not ext:
        raise FileRefused("받는 파일은 그림(png · jpg · gif · webp)과 PDF 뿐입니다.")
    if not raw:
        raise FileRefused("빈 파일입니다.")
    if len(raw) > FILE_MAX_BYTES:
        raise FileRefused("파일이 %dMB 보다 큽니다." % (FILE_MAX_BYTES // (1024 * 1024)), 413)
    fid = "%x%s%s" % (int(time.time() * 1000), os.urandom(4).hex(), ext)
    folder = os.path.join(DOC_ROOT, FILE_DIRNAME)
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".up-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, os.path.join(folder, fid))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return fid


def file_path(fid):
    """id 로 파일 자리를 낸다. 모양이 틀리면(`../` 등) None."""
    if not fid or not _FILE_RE.match(fid):
        return None
    p = os.path.join(DOC_ROOT, FILE_DIRNAME, fid)
    return p if os.path.isfile(p) else None


def file_type(fid):
    ext = os.path.splitext(fid or "")[1]
    for k, v in FILE_TYPES.items():
        if v == ext:
            return k
    return "application/octet-stream"
