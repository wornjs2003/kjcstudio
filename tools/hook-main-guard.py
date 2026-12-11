# -*- coding: utf-8 -*-
# 우리말 이름: 개발 · 메인 자리 지킴 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""PreToolUse(Bash · Edit · Write) 훅 — 개발 · 메인 자리를 재권님 허락 없이 건드리지 못하게 막는다 (2026-10-01 지시).

재권님 말씀 그대로 — 「메인쪽은 내 허락없이 절대 건들면 안되는곳이야 안정장치를 여러개 만들어줘」.

2026-10-01 17:4x 에 한 세션이 시험 코드에서 `KJC_DB_PATH` 로 **개발 서버(8765)의 market.db 를 쓰기 모드로** 가리켜
journal_mode 가 WAL 로 바뀌었다(-wal · -shm 생김). 그 세션은 개발 폴더에 있지도 않았다 — **경로만 적으면 어디서든
닿는다.** 그래서 폴더가 아니라 **명령·경로**를 본다.

**개발 · 메인 자리란** — 개발 폴더(`/Users/kjc/work/KJCStudio`)와 메인(`/Users/kjc/service` · 외부접속이 보는 자리 ·
재권님 「범위에 넣어줘」)의 **데이터와 돌고 있는 것**이다. 소스 코드가 아니다(그것은 레인 룰이 본다).

    데이터        두 폴더의 holdings/market.db(+ -wal · -shm) · holdings/data/ · holdings/secrets.json · holdings/.kis-token-cache.json
                  + 열쇠 파일 한 벌의 자리 ~/.kjc/ (폴더째 · 2026-10-12)
    돌고 있는 것   8765 · 8764 프로세스 — 재시작 · 죽이기 · install.command · launchd 등록(kr.kjcstudio.kis-proxy · service-8764)
    메인 트리   git merge · checkout · reset · pull 로 그 폴더를 바꾸는 것 — 옮기기는 service-deploy.command 로만

**두 갈래로 본다 (2026-10-01 · 네 판째).**

    ① 경로가 **낱말 하나(인자)** 로 왔다  →  **읽기 명령 목록만 통과**, 그 밖은 막는다 (mv · tee · dd · sed -i … 처음부터)
    ② 경로가 **글 안**에 있다(메모 · python -c · heredoc)  →  **닿는 동사**(open w · connect ro 없음 · KJC_DB_PATH · 리다이렉트)만

처음 두 판은 글자만 있어도 막아서 — qa 가 실제 명령 4,772건을 재생하니 **막힘 122 중 오탐 112** 였다. 셋째 판은 「위험한
동사를 세어 막기」 라 라운드마다 동사가 하나씩 더 나왔다(mv · xargs kill — 홈페이지_정리 지적). 그래서 뒤집었다 —
**읽기 목록은 열 몇 개로 고정되고 안 는다.** 글 안의 경로까지 뒤집으면 1차 오탐이 되살아나므로 ②는 그대로 둔다.

**프로세스 쪽은 닫힌 집합이다** — 8765 는 보드 메모 · `--port 8765` · curl 에 다 들어가 통과 목록으로 못 가른다.
kill · pkill · killall · xargs kill · launchctl · install.command · service-deploy.command 를 보고, **이름으로 죽이는 것**
(`pkill -f kis_proxy` · `killall python3` · `holdings/server`)은 포트가 없어도 막는다 — 여섯 서버가 함께 죽는다.

**허락을 받았으면 그 명령 앞에 `KJC_MAIN_OK=1` 을 붙인다.** 훅은 지나가게 두면서 **`logs/main-ok.log` 에 한 줄 남긴다**
(시각 · cwd · 세션 · 명령 앞 120자 · 막혔을 까닭). **셸 자리(명령 앞 · export)에 붙인 표시이거나 표시를 뺀 명령이 막혔을 때만 적는다**
(2026-10-14) — 글 안의 그 글자(grep 패턴 · printf 메모)는 안 적고, 입력의 session_id 가 훅을 돌리는 세션과 다르면(qa 재생) 판정만 하고 안 적는다. **재생은 OK_LOG 를 scratchpad 파일로 바꿔 끼우고 돌린다** — check_bash 를
바로 부르면 재생 가르기를 안 거친다. 허락을 받았는지는 기계가 못 보지만 **몇 번 썼는지는 센다** — `check-rules.py` 가
그 줄 수를 「봐야 할 자리」 로 낸다. **막는 메시지가 읽는 길을 알려 준다** — 그래야 표시로 도망가지 않는다.

**다섯째 판 (2026-10-02 · 재권님 「내가 말해주면 니거 만들어」) — 글과 명령을 먼저 가른다.** 넷째 판을 qa 가 재생하니 막힘 35 → 51 로
**오탐 22 가 새로 났다** — heredoc 몸통(`<<'PY' … PY`)과 `python3 -c "…"` 의 프로그램 글을 **줄마다 셸 명령으로 읽어** `p = "…"` 의
`p` · `"main-8765": …` · `#` 주석 · `(git` 서브셸이 「메인 경로를 인자로 받는 명령」 으로 잡혔다. 그래서 `segments()` 가
**(종류, 조각)** 을 내고, heredoc 몸통 · `-c` 뒤 프로그램 · 대입문 · 따옴표로 시작하는 줄은 **글**로 보아 ②(닿는 동사)만 건다.
①은 셸 조각에만. 그리고 `install.command $p` 처럼 **포트가 변수**면 「포트 없음(=전부)」 로 읽혀 막혔다 — 변수가 있으면 판정을 못 하는
것이지 전부가 아니므로 지나간다(실제 전부는 인자가 비어 있다).

**못 막는 것** — 변수에 담은 경로(`p=…; rm $p` · 파이썬에서 `connect(p)` · `open(tmp,"w")` 뒤 `os.replace` — qa 가 기록에서 찾은 진짜 쓰기 둘) · API 로 쓰기(curl PUT 8765) · 세션 밖 사람 · 8765 자신 ·
**heredoc 으로 스크립트 파일에 적어 두고 그 파일을 돌리는 것**(몸통은 글이라 kill · launchctl 을 안 센다 — 돌리는 명령 쪽에서 잡힌다) ·
`install.command $p`(변수 포트) · `bash < 스크립트`(표준 입력으로 먹인 것).
막히면 종료 0 에 `permissionDecision: deny` 를 낸다 — 세션이 그 이유를 보고 재권님께 여쭙는다.
"""
import importlib.util
import json
import os
import re
import shlex
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAIN = "/Users/kjc/work/KJCStudio"
SERVICE = "/Users/kjc/service"
ROOTS = (MAIN, SERVICE)
MAIN_DATA = ("holdings/market.db", "holdings/data/", "holdings/secrets.json", "holdings/.kis-token-cache.json")
OK_LOG = os.path.join(MAIN, "logs", "main-ok.log")
HOME = os.path.expanduser("~")
# 열쇠 파일 한 벌의 자리 (2026-10-12 재권님 「응 열쇠파일은 한자리로 모아」 · 「응 해줘」) — 폴더째 메인 데이터로 본다
KEYS_DIR = os.path.join(HOME, ".kjc")
GUARD_PORTS = ("8765", "8764")
GUARD_LABELS = r"kr\.kjcstudio\.(kis-proxy|service-8764)(\.plist)?(?![\w-])"

# 경로를 인자로 받아도 되는 읽기 명령 — 이 목록만 통과한다. 제어어(for · if …)는 그 자체가 아무것도 안 한다.
READ_HEADS = {"cat", "head", "tail", "less", "more", "ls", "stat", "du", "wc", "md5", "md5sum", "shasum", "sha256sum",
              "file", "grep", "rg", "ugrep", "egrep", "fgrep", "diff", "cmp", "find", "git", "sqlite3", "sed", "awk", "jq",
              "cut", "sort", "uniq", "tr", "xxd", "hexdump", "strings", "od", "nl", "column", "realpath", "basename",
              "dirname", "readlink", "test", "[", "[[", "echo", "printf", "cp", "rsync", "scp", "tar", "lsof", "which",
              "for", "while", "if", "then", "else", "elif", "do", "done", "fi", "case", "esac", "select", "in"}
OUR_TOOLS = r"^(tools|holdings/tools|debugging)/[^/]+\.py$"      # 우리 검사 도구는 경로를 인자로 받아도 통과 (홈페이지_정리)
HOWTO = " 읽기만이면: sqlite3 -readonly <db> \"SELECT …\" · 파이썬 sqlite3.connect(\"file:<db>?mode=ro\", uri=True)."
READ_SQL = r"(?i)^\s*(select|with|explain|\.tables|\.schema|\.dump|\.indexes|pragma\s+\w+\s*;?\s*)(\s|$)"
WRITE_SQL = r"(?i)\b(pragma\s+\w+\s*=|insert|update|delete|drop|alter|create|vacuum|replace|attach|reindex)\b"
KILL_NAMES = r"kis_proxy|holdings/server|kr\.kjcstudio|python3?$|^python3?$|Python"


def _deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "개발 · 메인 자리입니다 — 재권님 허락 없이 건드리지 않습니다 (룰 「개발 · 메인 자리는 재권님 허락 없이 건드리지 않는다」). "
        + reason + " 허락을 받았으면 명령 앞에 KJC_MAIN_OK=1 을 붙이십시오 — 그 사용은 logs/main-ok.log 에 남습니다."}}, ensure_ascii=False))


# ── 조각 나누기 — 따옴표 안의 ; | && 는 안 자른다. heredoc 몸통은 「글」 조각으로 따로 낸다 ──
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w-]*)\1")


def segments(cmd):
    """[(종류, 조각)] — 종류는 'sh'(셸 명령) 또는 'text'(heredoc 몸통)."""
    out, cur, q, i, pending = [], "", None, 0, []

    def flush():
        nonlocal cur
        if cur.strip():
            out.append(("sh", cur.strip()))
        cur = ""

    while i < len(cmd):
        c = cmd[i]
        if q:
            cur += c
            if c == "\\" and i + 1 < len(cmd):
                cur += cmd[i + 1]; i += 1
            elif c == q:
                q = None
        elif c in ("'", '"'):
            q = c; cur += c
        elif c == "\\" and i + 1 < len(cmd):
            cur += c + cmd[i + 1]; i += 1
        elif cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and HEREDOC.match(cmd, i):
            m = HEREDOC.match(cmd, i)
            pending.append(m.group(2)); cur += m.group(0); i += len(m.group(0)); continue
        elif cmd.startswith("&&", i) or cmd.startswith("||", i):
            flush(); i += 1
        elif c == "\n":
            flush()
            for word in pending:              # 다음 줄부터 종료어 줄까지가 몸통
                j, body = i + 1, []
                while True:
                    k = cmd.find("\n", j)
                    line = cmd[j:] if k < 0 else cmd[j:k]
                    if line.strip() == word:
                        i = len(cmd) if k < 0 else k
                        break
                    body.append(line)
                    if k < 0:
                        i = len(cmd); break
                    j = k + 1
                out.append(("text", "\n".join(body)))
            pending = []
        elif c in ";|":
            flush()
        else:
            cur += c
        i += 1
    flush()
    return out


def words(seg):
    try:
        return shlex.split(seg, posix=True)
    except ValueError:
        return seg.split()


SHELLS = ("bash", "sh", "zsh", "dash", "ksh")


def shell_c(opts):
    """셸 옵션 중 -c 묶음 뒤의 프로그램 글 — 없으면 None."""
    for k, w in enumerate(opts):
        if not w.startswith("-") or w.startswith("--"):
            return None
        if "c" in w[1:]:
            return opts[k + 1] if k + 1 < len(opts) else None
    return None


def head_of(ws):
    """환경변수 접두 · sudo · 경로 접두를 뗀 첫 낱말과 나머지."""
    i = 0
    while i < len(ws) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", ws[i]):
        i += 1
    while i < len(ws) and ws[i] in ("sudo", "nohup", "time", "env", "exec", "command"):
        i += 1
    # `bash ./launchd/install.command 8765` · `sh service-deploy.command` — 셸로 부른 스크립트는 그 스크립트를 머리로 본다
    # (2026-10-14 · qa 시뮬이 찾음 · 재권님 「응 해줘」 — 전에는 머리가 「bash」 라 개발 서버 올리기가 그냥 지나갔다).
    # 옵션(-x · -e · -l …)은 넘기되 `-c` 는 그대로 둔다 — 그 뒤는 스크립트 파일이 아니라 프로그램 글이다
    # `-n` 이 든 묶음은 문법 검사라 실행하지 않는다 — 셸을 머리로 둔다(qa 재생 오탐 7 · `sh -n launchd/install.command`).
    # `-o` · `-O` 는 값을 하나 받는다. `-c` 묶음(-c · -lc …)의 글은 check_bash 가 셸 조각으로 다시 판정한다(shell_c).
    # `source` · `.` 도 그 스크립트를 이 셸에서 돌린다 — 다음 낱말을 머리로 본다
    if i < len(ws) and ws[i] in ("source", ".") and i + 1 < len(ws):
        i += 1
    elif i < len(ws) and os.path.basename(ws[i]) in SHELLS and not shell_c(ws[i + 1:]):
        j, dry = i + 1, False
        while j < len(ws) and ws[j].startswith("-") and ws[j] != "--":
            if not ws[j].startswith("--") and "n" in ws[j][1:]:
                dry = True
            j += 2 if ws[j] in ("-o", "-O", "+o", "+O") else 1
        if j < len(ws) and ws[j] == "--":
            j += 1
        if not dry and j < len(ws):
            i = j
    return (os.path.basename(ws[i]) if i < len(ws) else ""), (ws[i + 1:] if i < len(ws) else [])


def norm(s):
    return s.replace("~/", HOME + "/").replace("$HOME/", HOME + "/").replace("${HOME}/", HOME + "/")


def is_main_path(tok, cwd):
    """이 낱말(경로 하나)이 메인 데이터인가. 경계를 본다 — 다른 폴더 안의 같은 꼬리는 아니다."""
    t = norm(tok).strip("'\"")
    t = re.sub(r"^file:", "", t).split("?")[0]
    if not t or "$" in t:
        return ""
    t = os.path.normpath(t if t.startswith("/") else os.path.join(cwd or "/", t))
    if t == KEYS_DIR or t.startswith(KEYS_DIR + "/"):
        return "~/.kjc/" + t[len(KEYS_DIR) + 1:]
    for root in ROOTS:
        for p in MAIN_DATA:
            full = os.path.normpath(os.path.join(root, p))
            if t == full or t.startswith(full + "/") or (p.endswith("market.db") and t.startswith(full)):
                return ("메인 " if root == SERVICE else "") + p
    return ""


def is_service_tree(tok, cwd):
    t = norm(tok).strip("'\"")
    if not t or "$" in t:
        return False
    t = os.path.normpath(t if t.startswith("/") else os.path.join(cwd or "/", t))
    return t == SERVICE or t.startswith(SERVICE + "/")


PATH_RE = r"(?<![\w./$-])((?:~|\$HOME|\$\{HOME\}|/|\./|holdings/)[^\s\"'();|&<>]*)"


def find_main_in(seg, cwd):
    """조각 글 안에서 메인 데이터 경로를 찾는다 (경계 있음)."""
    for m in re.finditer(PATH_RE, seg):
        p = is_main_path(m.group(1), cwd)
        if p:
            return p, m
    return "", None


WRAP = r"(?:(?:os\.path\.)?expanduser\s*\(\s*|(?:pathlib\.)?Path\s*\(\s*)?"     # 경로를 한 번 감싸는 것


DBPATH_TEXT = r"(?m)^\s*(?:os\.environ\[\s*[\"']KJC_DB_PATH[\"']\s*\]|KJC_DB_PATH|export\s+KJC_DB_PATH)\s*[=:]\s*\\?[\"']?([^\s\"'\\,)]+)"


def check_text(text, cwd, argv_hit=""):
    """② 글 안의 메인 경로 — 닿는 동사가 바로 붙은 것만. 경로가 여럿이면 전부 본다.
    argv_hit 는 `python3 - <메인 경로> <<'PY'` 처럼 **인자로 받아 sys.argv 로 쓰는** 경우 — 몸통에서 sys.argv 를
    쓰기로 여는지만 본다(qa 6차 — 개발1 이 ro 로 바르게 읽는데 ①에 막혔다)."""
    # KJC_DB_PATH 를 가리키는 **대입** 만 — 줄머리 `KJC_DB_PATH=` · `os.environ["KJC_DB_PATH"] =` · yaml `KJC_DB_PATH:`.
    # 메모 글에 그 낱말이 들어간 것(보드 카드 · 패치 글)은 안 막는다 — 「일은 보드에서 시작한다」 를 막았었다 (qa 6차)
    for mm in re.finditer(DBPATH_TEXT, text):
        if is_main_path(mm.group(1), cwd):
            return "KJC_DB_PATH 가 개발 서버(8765)의 market.db 를 가리킵니다 — 2026-10-01 에 이것으로 journal_mode 가 바뀌었습니다."
    if argv_hit:
        for line in text.split("\n"):
            if "sys.argv" in line and re.search(r"\bconnect\s*\(", line) and "mode=ro" not in line:
                return "파이썬 connect() 로 인자로 받은 개발 DB(%s)를 쓰기 가능하게 엽니다." % argv_hit + HOWTO
            if re.search(r"\bopen\s*\(\s*sys\.argv\[\d+\]\s*,\s*[\"'][rb]*[wax+]", line):
                return "파이썬 open() 으로 인자로 받은 메인 데이터(%s)를 쓰기 모드로 엽니다." % argv_hit
    for m in re.finditer(PATH_RE, text):
        hit = is_main_path(m.group(1), cwd)
        if not hit:
            continue
        before, after = text[:m.start()], text[m.end():]
        ls = before.rfind("\n") + 1
        le = text.find("\n", m.end())
        line = text[ls:] if le < 0 else text[ls:le]
        # 경로를 expanduser( · Path( 로 한 번 감싼 꼴도 같은 동사다 — 「open(os.path.expanduser('~/.kjc/…'),'w')」 가 빠졌다 (qa 2026-10-12)
        if re.search(r"\bopen\s*\(\s*" + WRAP + r"[rb]?\\?[\"']?$", before) and re.match(r"[\"']?\\?[\"']?\s*\)?\s*,\s*\\?[\"']?[rwax+b]*[wax+]", after):
            return "파이썬 open() 으로 메인 데이터(%s)를 쓰기 모드로 엽니다." % hit
        if re.search(r"\bconnect\s*\(\s*" + WRAP + r"[\"']?(file:)?\\?[\"']?$", before) and "mode=ro" not in line:
            return "파이썬 connect() 로 개발 DB(%s)를 쓰기 가능하게 엽니다." % hit + HOWTO
        if re.search(r"\b(remove|unlink|rename|replace|rmtree|write_text|write_bytes|copyfile|copy2?|move)\s*\(\s*" + WRAP + r"[rb]?\\?[\"']?$", before):
            return "파이썬 호출로 메인 데이터(%s)를 바꾸는 명령입니다." % hit
    return ""


def check_segment(seg, cwd, prev_seg, prev_hit):
    ws = words(seg)
    head, args = head_of(ws)
    if head in ("python3", "python") and "-c" in args:        # `-c` 뒤는 프로그램 글이다 — ①이 아니라 ②
        k = args.index("-c")
        r = check_text(" ".join(args[k + 1:]), cwd)
        if r:
            return r
        args = args[:k]
    if head in ("python3", "python") and args and args[0] == "-" and HEREDOC.search(seg):
        # `python3 - <경로> <<'PY'` — 경로는 프로그램의 argv 다. 몸통(다음 글 조각)에서 sys.argv 쓰기만 본다
        argv_hit = next((is_main_path(a, cwd) for a in args[1:] if not a.startswith("-") and "<" not in a and is_main_path(a, cwd)), "")
        return ("", argv_hit)
    hit, m = find_main_in(seg, cwd)

    # ── ① 경로가 낱말 하나(인자)로 왔다 → 읽기 명령만 통과 ──
    # `dd of=<경로>` · `--out=<경로>` 처럼 `키=경로` 꼴도 인자다
    # `-`(표준입력) · `-x` 옵션은 경로가 아니다 — cwd 가 메인 데이터 폴더면 `-` 가 그 안의 파일로 풀려 막혔다 (qa 6차 재생)
    # `<<EOF` 같은 heredoc 표식 · 리다이렉트 조각도 경로가 아니다 (같은 재생 — cwd 가 docs 폴더라 `<<EOF` 가 그 안 파일로 풀렸다)
    arg_hits = [a for a in args if (not a.startswith("-") and "<" not in a and ">" not in a and is_main_path(a, cwd))
                or ("=" in a and is_main_path(a.split("=", 1)[1], cwd))]
    if arg_hits:
        ours = head in ("python3", "python") and args and re.match(OUR_TOOLS, args[0].lstrip("./"))
        # `code -r <경로>` 는 세션이 쓰는 것이 아니라 재권님 VS Code 에 열어 손에 넘기는 것 — 열기만이라 통과 (2026-10-07 지시
        # 「코드에서 열리게 해줘」 · 작업우선순위 검토: 안 열어 주면 KJC_MAIN_OK=1 을 습관처럼 붙여 그 표시가 빈다)
        # 좁힌 것 둘(qa 손 시험) — sudo 로 열면 저장할 때 주인이 root 로 바뀔 수 있다 · DB 같은 이진 파일은 「글 파일」 이 아니다
        ours = ours or (head == "code" and ("-r" in args or "--reuse-window" in args)
                        and not re.match(r"\s*(sudo|doas)\b", seg)
                        and not any(re.search(r"\.(db|sqlite3?)(-wal|-shm|-journal)?$", a) for a in arg_hits))
        if head not in READ_HEADS and not ours:
            return ("%s 가 메인 데이터(%s)를 인자로 받습니다 — 읽기 명령(cat · ls · grep · git · sqlite3 -readonly …)이 아니면 막습니다."
                    % (head or "(이 명령)", hit)) + HOWTO
        if head in ("cp", "rsync", "scp") and is_main_path(args[-1], cwd):
            return "%s 의 도착지가 메인 데이터(%s)입니다." % (head, hit)
        if head == "rsync" and "--remove-source-files" in args:
            return "rsync --remove-source-files 는 메인 데이터(%s)를 원래 자리에서 지웁니다." % hit
        if head == "sed" and any(a == "-i" or a.startswith("-i") for a in args):
            return "sed -i 로 메인 데이터(%s)를 고칩니다." % hit
        if head == "tar" and args and re.match(r"^-?[a-zA-Z]*x", args[0]):
            return "tar 로 메인 데이터(%s) 자리에 풀어 넣습니다." % hit
        if head == "find" and re.search(r"-delete\b|-exec\s+(rm|mv|truncate|chmod|sed)\b", seg):
            return "find 로 메인 데이터(%s)를 지우거나 바꾸는 명령입니다." % hit
        if head == "sqlite3" and "-readonly" not in args:
            # 리다이렉트(2>&1 · > x)는 질의가 아니다 — 끝의 빈 문장(;)도 (qa 2차 재생 오탐)
            sql = " ".join(a for a in args if not is_main_path(a, cwd) and not a.startswith("-")
                           and not re.match(r"^\d*[<>]", a) and a != "&")
            if not sql.strip():
                return "sqlite3 로 개발 DB(%s)를 대화형으로 엽니다." % hit + HOWTO
            stmts = [x for x in sql.split(";") if x.strip()]
            if any(not re.match(READ_SQL, x) or re.search(WRITE_SQL, x) for x in stmts):
                return "sqlite3 로 개발 DB(%s)에 읽기가 아닌 질의를 보냅니다." % hit + HOWTO

    # 리다이렉트는 머리와 무관하다 — 대상이 상대 경로여도 cwd 로 풀어 본다(「cd ~/.kjc; echo x > a.json」 이 빠졌다 · qa 2026-10-12)
    for r in re.finditer(r"(?<![<\w])>{1,2}\s*[\"']?([^\s\"'|;&]+)", seg):
        rhit = is_main_path(r.group(1), cwd)
        if rhit:
            return "메인 데이터(%s)에 리다이렉트로 쓰는 명령입니다." % rhit

    # ── ② 글 안에 든 경로 → 닿는 동사가 붙은 것만 ──
    if hit and not arg_hits:
        for a in args:
            if re.match(r"^--(db|db-path|database|out|output)=", a) and is_main_path(a.split("=", 1)[1], cwd):
                return "메인 데이터(%s)를 쓰기 인자로 넘기는 명령입니다." % hit
        r = check_text(seg, cwd)
        if r:
            return r

    # ── 프로세스 · 등록 — 닫힌 집합 ──
    if head == "install.command" and "--check" not in args:
        nums = [a for a in args if re.fullmatch(r"\d{4}", a)]
        has_var = any("$" in a for a in args)
        if (not nums and not has_var) or any(n in GUARD_PORTS for n in nums):
            return "install.command 을 포트 없이(=전부) 또는 8765 · 8764 로 돌리면 개발 서버 · 메인 서버가 재시작됩니다."
    if head == "service-deploy.command":
        return "service-deploy.command 는 메인을 바꾸고 8764 를 다시 띄웁니다 — 재권님 지시로만 돌립니다."
    if head == "launchctl" and args and args[0] in ("unload", "bootout", "kickstart", "stop", "start", "kill", "remove", "disable"):
        if re.search(GUARD_LABELS, seg):
            return "launchctl 로 개발 서버(kr.kjcstudio.kis-proxy) 또는 메인(kr.kjcstudio.service-8764) 서버를 내리거나 올리는 명령입니다."
    if head in ("kill", "pkill", "killall") or (head == "xargs" and re.search(r"\b(kill|pkill)\b", seg)):
        joined = " ".join(args) + " " + (prev_seg if head == "xargs" else "")
        if any(p in joined for p in GUARD_PORTS) or re.search(GUARD_LABELS, joined):
            return "8765 · 8764 프로세스를 죽이는 명령입니다."
        if head == "pkill" and "-f" in args and any(re.search(KILL_NAMES, a) for a in args if a != "-f") \
           and not re.search(r"--port\s*\d{4}|\b87(6[6-9]|7\d)\b", joined):
            return "이름으로 kis_proxy 를 죽이면 여섯 서버가 함께 죽습니다 — 포트를 적으십시오."
        if head == "killall" and any(re.search(r"^[Pp]ython3?$", a) for a in args):
            return "killall python3 은 개발 서버 8765 · 메인 8764 까지 죽입니다."
    if head == "xargs" and re.search(r"\b(rm|mv|truncate|chmod)\b", seg) and prev_hit:
        return "xargs 로 메인 데이터(%s)를 지우거나 바꾸는 명령입니다." % prev_hit
    # ── 메인 작업 트리를 바꾸는 git ──
    if head == "git":
        tree = cwd
        if "-C" in args:
            i = args.index("-C")
            if i + 1 < len(args):
                tree = norm(args[i + 1]).strip("'\"")
        sub = next((a for a in args if not a.startswith("-") and a != tree), "")
        if sub in ("merge", "checkout", "switch", "reset", "pull", "clean", "restore", "rebase", "cherry-pick", "revert", "stash") \
           and is_service_tree(tree, cwd):
            return "메인(/Users/kjc/service)의 작업 트리를 바꾸는 git 명령입니다 — 옮기기는 service-deploy.command 로, 재권님 지시로."
    return ""


def log_ok(cmd, cwd, reason):
    try:
        os.makedirs(os.path.dirname(OK_LOG), exist_ok=True)
        with open(OK_LOG, "a", encoding="utf-8") as fp:
            fp.write("%s\t%s\t%s\t%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), cwd or "",
                                               os.environ.get("CLAUDE_CODE_SESSION_ID", "")[:8],
                                               " ".join(cmd.split())[:120], " ".join(reason.split())[:60]))
    except Exception:
        pass


def ok_prefixed(cmd):
    """표시가 셸 조각의 환경변수 접두(머리 앞)나 export 인자로 왔나 — 따옴표 · heredoc 안의 글자는 아니다."""
    for kind, seg in segments(norm(cmd)):
        if kind != "sh":
            continue
        ws = words(seg)
        head, args = head_of(ws)
        if "KJC_MAIN_OK=1" in ws[:len(ws) - len(args)] + (args if head == "export" else []):
            return True
    return False


def check_bash(cmd, cwd, replay=False):
    # 허락 표시가 있으면 — 표시를 뺀 명령을 그대로 판정해 **막혔을 것만** 기록한다 (2026-10-14 · 전수 검수 안 2 · 재권님 「응 해줘」).
    # 전에는 글자가 들어 있기만 하면 적어서, 그 글자를 찾는 grep · 메모에 적는 printf · qa 재생이 기록을 덮었다
    # (10-12 17:53:22 한 초에 92줄). 재생(replay)은 판정만 하고 안 적는다 — 옛 세션의 허락을 지금 세션 이름으로 적게 된다.
    # 셸 자리에 붙인 표시(`KJC_MAIN_OK=1 명령` · `export KJC_MAIN_OK=1`)는 막혔을지와 상관없이 적는다 — 막는 쪽이 못 보는 꼴
    # (bash ./service-deploy.command · 변수 경로로 연 DB)도 허락을 받아 붙인 것이면 기록에 남아야 한다(qa 시뮬 10-14).
    # 글 안의 표시(grep 패턴 · printf 메모)는 막혔을 때만.
    if "KJC_MAIN_OK=1" in cmd:
        reason = check_bash(re.sub(r"(?:export\s+)?KJC_MAIN_OK=1\s*;?", " ", cmd), cwd)
        if not reason and ok_prefixed(cmd):
            reason = "셸 자리 표시"
        if reason and not replay:
            log_ok(cmd, cwd, reason)
        return ""
    text = norm(cmd)
    cur = cwd or os.getcwd()
    prev_hit, prev_seg, argv_hit = "", "", ""
    for kind, seg in segments(text):
        if kind == "sh":
            seg = re.sub(r"^(?:[A-Za-z_]\w*=)?\$?\(\s*", "", seg).lstrip("{ ").strip()   # NAME=$(cmd … · (cmd … · { cmd
            if not seg or seg.startswith("#"):
                continue
            if re.match(r"^[A-Za-z_][\w.]*\s+=\s", seg) or seg[0] in "\"'{}[]),":       # 대입문 · 자료 줄 — 글이다
                kind = "text"
        if kind == "text":
            r = check_text(seg, cur, argv_hit)
            argv_hit = ""
            if r:
                return r
            prev_hit, prev_seg = find_main_in(seg, cur)[0], seg
            continue
        ws = words(seg)
        head, args = head_of(ws)
        # KJC_DB_PATH=<메인> 환경변수 접두 · export — 셸에서 실제로 가리키는 꼴만 (글 안의 낱말은 check_text 가 가른다)
        for w in ws[:len(ws) - len(args)] + (args if head == "export" else []):
            if w.startswith("KJC_DB_PATH=") and is_main_path(w.split("=", 1)[1], cur):
                return "KJC_DB_PATH 가 개발 서버(8765)의 market.db 를 가리킵니다 — 2026-10-01 에 이것으로 journal_mode 가 바뀌었습니다."
        if head == "cd":
            tgt = norm(args[0]).strip("'\"") if args else HOME
            if tgt in ("~", "$HOME", "${HOME}"):          # 맨 「~」 — norm 은 「~/」 만 바꾼다 (qa 2026-10-12)
                tgt = HOME
            cur = os.path.normpath(tgt if tgt.startswith("/") else os.path.join(cur, tgt))
            continue
        if os.path.basename(head) in SHELLS:                    # bash -c '…' · bash -lc '…' — 그 글을 셸로 다시 본다
            inner = shell_c(args)
            if inner:
                r = check_bash(inner, cur, True)
                if r:
                    return r
        r = check_segment(seg, cur, prev_seg, prev_hit)
        if isinstance(r, tuple):            # `python3 - <경로> <<'PY'` — 몸통에서 본다
            argv_hit = r[1]
            r = ""
        if r:
            return r
        prev_hit = find_main_in(seg, cur)[0]
        prev_seg = seg
    return ""


def check_edit(path):
    if not path:
        return ""
    p = is_main_path(path, os.getcwd())
    return "메인 데이터 파일(%s)을 직접 고치는 것입니다." % p if p else ""


RESTART_HINT = ("install.command", "service-deploy", "launchctl", "프로세스를 죽이는", "killall")


def measuring_note(cmd, cwd):
    """허락받은(KJC_MAIN_OK=1) 8765 · 8764 재시작 · 옮기기면 보드의 열린 측정을 세어 한 줄 — 알리기만 (2026-11-23 재권님 「응」 ·
    룰 「재시작은 둘만 묻는다」). 재시작이 아니면 · 보드를 못 보면 빈 글자."""
    if "KJC_MAIN_OK=1" not in cmd:
        return ""
    r = check_bash(re.sub(r"(?:export\s+)?KJC_MAIN_OK=1\s*;?", " ", cmd), cwd, True)
    if not r or not any(k in r for k in RESTART_HINT):
        return ""
    try:
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(os.path.dirname(os.path.abspath(__file__)), "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        doc, _ = bc.read()
        got = bc.measures(doc, list(GUARD_PORTS))
    except Exception as e:
        return "열린 측정 못 셈(%s) — 재시작 전에 python3 tools/board-card.py --measuring-list 를 손으로 보십시오." % (" ".join(str(x) for x in e.args) or type(e).__name__)
    if not got:
        return ""
    rows = " / ".join("%s · 포트 %s · 끝 %s" % (w, " · ".join(p) or "모름", e or "모름") for w, _, p, e in got)
    return ("8765 · 8764 를 재는 세션이 있습니다 — %s. 그 세션에 먼저 알리고, 기다리거나 재시작 시각을 그 카드에 메모 한 줄로 적으십시오"
            "(룰 「재시작은 둘만 묻는다」 · 막지 않음)." % rows)


# ── 자리 밖 창 — 창 폴더 ≠ 자리 폴더인 세션의 git 쓰기 · 서버 파일 고침(루트 「무엇이 어디에 있나」 창 폴더 줄 · 구멍 24) ──
AWAY_GIT = re.compile(r"^(?:commit|add|merge|cherry-pick|revert|pull|rebase|am)$")   # 그 폴더 가지에 커밋이 생기는 git 명령
OUR_TREES = (os.path.join(HOME, "work") + "/", os.path.join(HOME, "service"))           # 우리 작업 폴더들 — 시험 임시 저장소는 대상 밖
AWAY_SERVER = ("/holdings/server/", "/launchd/")


def _my_seat():
    """(세션 이름, 자리 폴더) — 루트 표에 창 폴더가 자리와 따로 적힌 세션만 · 그 밖은 자리 빈 글(대상 밖) · 못 읽으면 ("", "")."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("board_card_g", os.path.join(here, "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        spec = importlib.util.spec_from_file_location("session_addr_g", os.path.join(here, "session-addr.py"))
        sa = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sa)
        name = bc.session_name() or ""
        seat, win = sa.places().get(name) or ("", "")
        # 창 폴더가 따로 적힌 세션만 대상 — 창 = 자리인 세션(창구 · 개발 폴더 세션)은 업무상 다른 폴더에서 git 을 씀(창구 main 짝 · 문안 개념정의-창폴더-자리.md 3절)
        return (name, seat) if win and win != seat else (name, "")
    except Exception:          # 못 읽으면 이 갈래는 안 막음(자리 지킴의 다른 갈래는 그대로)
        return "", ""


def _inside(path, root):
    path, root = os.path.normpath(path), os.path.normpath(root)
    return path == root or path.startswith(root + "/")


def away_reason(tool, inp, cwd):
    """자리 밖 쓰기면 까닭 한 줄 · 아니면 빈 글 — git 쓰기는 명령이 도는 폴더(-C · cd 따라감)가 우리 작업 폴더인데 자리 밖일 때 ·
    고치기는 우리 작업 폴더의 서버 파일인데 자리 밖일 때. --git-dir · 자리 절대경로 인자가 있으면 지나감(창구 덧)."""
    if tool == "Bash":
        cmd = inp.get("command") or ""
        if not re.search(r"\bgit\b", cmd):
            return ""
    elif tool in ("Edit", "Write"):
        path = inp.get("file_path") or ""
        if not any(x in path for x in AWAY_SERVER):
            return ""
    else:
        return ""
    name, seat = _my_seat()
    if not seat:
        return ""
    if tool in ("Edit", "Write"):
        path = os.path.normpath(inp.get("file_path") or "")
        if path.startswith(OUR_TREES) and not _inside(path, seat):
            return "자리 밖 서버 파일입니다 — %s 의 자리는 %s 인데 %s 를 고치려 합니다. 자리 폴더의 같은 파일을 고치십시오" % (name, seat, path)
        return ""
    cur = cwd or os.getcwd()
    for kind, seg in segments(norm(cmd)):
        if kind != "sh":
            continue
        ws = words(seg)
        head, args = head_of(ws)
        if head == "cd":
            tgt = norm(args[0]).strip("'\"") if args else HOME
            cur = os.path.normpath(tgt if tgt.startswith("/") else os.path.join(cur, tgt))
            continue
        if os.path.basename(head) in SHELLS and shell_c(args):   # sh -c 'git commit …' — 그 글을 같은 셈으로 다시 봄(qa 덧 b8f5aca)
            r = away_reason("Bash", {"command": shell_c(args)}, cur)
            if r:
                return r
            continue
        if head != "git":
            continue
        where, i, verb = cur, 0, ""
        while i < len(args):
            a = args[i]
            if a == "-C" and i + 1 < len(args):
                t = norm(args[i + 1])
                where = os.path.normpath(t if t.startswith("/") else os.path.join(where, t))
                i += 2
                continue
            if a.startswith("--git-dir") or a.startswith("--work-tree"):
                where = None
                break
            if a == "-c" and i + 1 < len(args):
                i += 2
                continue
            if a.startswith("-"):
                i += 1
                continue
            verb = a
            break
        if where is None or not AWAY_GIT.match(verb or ""):
            continue
        if any(norm(x).startswith(seat + "/") or norm(x) == seat for x in args):
            continue
        if where.startswith(OUR_TREES) and not _inside(where, seat):
            return ("자리 밖 git 쓰기입니다 — %s 의 자리는 %s 인데 git %s 가 %s 에서 돕니다(그 폴더 가지에 커밋이 생김). "
                    "`git -C %s %s …` 로 자리 경로를 붙이십시오(루트 「무엇이 어디에 있나」 창 폴더 줄)" % (name, seat, verb, where, seat, verb))
    return ""


def _deny_away(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason}}, ensure_ascii=False))


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    tool = data.get("tool_name")
    inp = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    # 재생 가르기 — 진짜 호출은 입력의 session_id 가 훅을 돌리는 세션과 같다. qa 가 옛 기록을 먹이면 둘이 갈린다
    # (둘 중 하나라도 없으면 진짜로 본다 — 기록이 빠지는 쪽보다 남는 쪽이 낫다)
    me, sid = os.environ.get("CLAUDE_CODE_SESSION_ID", ""), data.get("session_id") or ""
    replay = bool(me and sid and me != sid)
    if tool == "Bash":
        reason = check_bash(inp.get("command") or "", cwd, replay)
    elif tool in ("Edit", "Write"):
        reason = check_edit(inp.get("file_path") or "")
    else:
        reason = ""
    if reason:
        _deny(reason)
        return 0
    away = "" if replay else away_reason(tool, inp, cwd)
    if away:
        try:
            import hook_retry
            hook_retry.log_block(away)
        except Exception:
            pass
        _deny_away(away)
    elif tool == "Bash" and not replay:
        note = measuring_note(inp.get("command") or "", cwd)
        if note:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "개발 · 메인 자리 지킴 훅"))
