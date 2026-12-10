# -*- coding: utf-8 -*-
# 우리말 이름: 규칙 검사 — 룰 문서 「총칙」 표 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳 · 2026-12-07)
"""저장소 룰 중 **기계가 볼 수 있는 것**을 한 번에 센다.

`.claude/rules/rule-docs.md` 의 「아직 검사가 없는 룰」 표(12-08 루트에서 옮김)에 적혀 있던 것들이다. 검사 방법은
적혀 있었는데 **돌리는 사람이 없어서 안 돌았다.** 2026-09-22 에 재권님이
「룰 안지키는거 감시안함?」 하고 물으셔서 만들었다.

**이 도구가 지키는 세 가지**

  ① **대상 값을 박지 않는다.** 폴더와 **세는 방법**만 적는다. 파일이
     늘어도 저절로 들어온다 (2026-09-16 에 `daily.css` 가 목록에 없어
     그냥 지나간 일이 있다).

  ② **셀 것이 없어서 나온 `0` 과 진짜 `0` 을 가른다.** 앞의 것은
     「없다」 가 아니라 **「안 봤다」** 다. 대상 개수를 함께 낸다.

  ③ **「걸렸다」 와 「위반이다」 를 가른다.** 2026-09-22 에 「자세히 ›」
     둘이 걸렸는데 **둘 다 이미 모달을 열고 있었다** — `grep` 이 JS
     가로채기를 못 봤다. 그런 검사는 `LOOK` 으로 내고 **종료코드를
     올리지 않는다.**

종료코드   0 걸린 것 없음 · 1 위반 있음 · 2 **못 쟀다**
"""
import io
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ("/.git/", "/node_modules/", "/vendor/", "/.claude/worktrees/",
        "/uidata/", "/logs/", "/history/")

BAD, LOOK = "BAD", "LOOK"

# ── 검사의 **근거**를 함께 낸다 (2026-09-22) ──────────────────
#
# `홈페이지_정리` 가 자기 도구에서 찾은 자리다. 그 도구가 「누르는 자리
# 44px 미만 13개」 를 냈는데, **44px 은 WCAG 2.5.5 의 AAA 기준**이고
# 표준이 보통 요구하는 **AA 는 24px(2.5.8)** 이었다. AA 로 다시 세니
# **0개**였다. **「표준을 어겼다」 가 아니라 「최고 등급에 못 미친다」** 였다.
#
# **읽는 쪽은 「켜졌다」 를 「어겼다」 로 읽는다.** 그래서 각 검사가
# **누가 정한 기준인지**를 함께 낸다. 셋은 무게가 다르다.
#
#     지시   재권님이 정하셨다        — 어기면 지시를 어긴 것이다
#     표준   밖에서 정해진 값이다     — **등급까지 적는다**
#     실측   이 저장소에서 깨져 봤다  — 그때 그 일이 또 난다
지시, 표준, 실측 = "지시", "표준", "실측"


def rd(path):
    try:
        return io.open(path, encoding="utf-8", errors="replace").read()
    except Exception:
        return ""


def walk(*exts):
    """저장소 안의 파일을 훑는다. 경로는 루트 기준으로 낸다."""
    for base, dirs, files in os.walk(ROOT):
        rel = "/" + os.path.relpath(base, ROOT).replace("\\", "/") + "/"
        if any(s in rel for s in SKIP):
            dirs[:] = []
            continue
        for f in files:
            if f.endswith(exts):
                yield os.path.relpath(os.path.join(base, f), ROOT).replace("\\", "/")


def strip_py_comments(src):
    """파이썬 줄 주석을 지운다. 주석 안의 예시를 위반으로 세지 않기 위해서다.

    문자열 안의 `#` 까지 가리지는 못하므로 **완벽하지 않다** — 그래서
    이 함수를 쓰는 검사는 걸린 줄을 함께 낸다."""
    out = []
    for line in src.split("\n"):
        out.append("" if line.lstrip().startswith("#") else line)
    return "\n".join(out)


# ─────────────────────────────────────────────────────────────
# 검사들. 각각 (이름, 대상 개수, 걸린 것 목록, 판정) 을 돌려준다.
# ─────────────────────────────────────────────────────────────

def c_bat_nonascii():
    """`cmd` 는 줄마다 파일을 되짚어서, `chcp` 뒤에 한글이 있으면 밀린다."""
    hits, n = [], 0
    for p in walk(".bat"):
        n += 1
        try:
            b = io.open(os.path.join(ROOT, p), "rb").read()
        except Exception:
            continue
        bad = len([x for x in b if x > 127])
        if bad:
            hits.append("%s — 비ASCII %d자" % (p, bad))
    return ".bat 안에 한글", n, hits, BAD, (실측, "chcp 뒤에 한글이 있으면 cmd 가 줄을 밀어 읽는다 (2026-09-16)")


def c_py_encoding():
    """한글을 찍고 `__main__` 이 있는 도구에 인코딩 두 줄이 있나."""
    hits, n = [], 0
    for p in walk(".py"):
        s = rd(os.path.join(ROOT, p))
        if "__main__" not in s or not re.search(r"[가-힣]", s):
            continue
        n += 1
        if "reconfigure" in s or "TextIOWrapper(sys.stdout" in s:
            continue
        hits.append(p)
    return "한글 출력 도구에 인코딩 두 줄", n, hits, BAD, (실측, "윈도우 콘솔이 cp949 라 `—` 같은 글자에서 죽는다. **독립 실행되는 것만** 본다 — 프로세스의 주인이 켜면 import 된 것도 따라온다")


def c_send_error_korean():
    """HTTP 상태 줄은 latin-1 이라 한글을 넣으면 **빈 응답**이 나간다."""
    hits, n = [], 0
    pat = re.compile(r'send_error\(\s*\d+\s*,\s*["\']([^"\']*)["\']')
    for p in walk(".py"):
        src = rd(os.path.join(ROOT, p))
        if "send_error(" not in src:
            continue
        n += 1
        for m in pat.finditer(strip_py_comments(src)):
            if re.search(r"[가-힣]", m.group(1)):
                hits.append("%s — %s" % (p, m.group(1)[:24]))
    return "send_error 에 한글 (빈 응답이 나간다)", n, hits, BAD, (표준, "HTTP 상태 줄은 latin-1 이다 (RFC 9110). 한글을 넣으면 빈 응답이 나간다")


def c_scrollbar():
    """모양은 `common.css` 한 곳에서만 정한다. 감추는 것은 덮어쓰기가 아니다."""
    hits, n = [], 0
    block = re.compile(r"::-webkit-scrollbar[^{]*\{([^}]*)\}")
    for p in walk(".css"):
        if p.endswith("common.css"):
            continue
        s = rd(os.path.join(ROOT, p))
        if "::-webkit-scrollbar" not in s:
            continue
        n += 1
        for m in block.finditer(s):
            body = m.group(1)
            hides = re.search(r"display\s*:\s*none|height\s*:\s*0|width\s*:\s*0", body)
            sets = re.search(r"\b(width|background)\s*:", body)
            if sets and not hides:
                hits.append(p)
                break
    return "스크롤바를 common.css 밖에서 덮어씀", n, hits, BAD, (지시, "「UI 에 사용되는 스크롤바는 하나로만 적용되도록」 (2026-09-18)")


def c_common_css_link():
    """구역 첫 화면이 공용 CSS 를 싣나. 새 구역이 빠뜨리는 것을 잡는다."""
    hits, n = [], 0
    for name in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, name)
        idx = os.path.join(d, "index.html")
        if not os.path.isdir(d) or name.startswith(".") or not os.path.exists(idx):
            continue
        if "assets/css/theme.css" not in rd(idx):
            continue                      # 구역이 아니다 (공용 테마를 안 쓴다)
        n += 1
        if "common.css" not in rd(idx):
            hits.append(name + "/index.html")
    return "구역 첫 화면이 common.css 를 안 실음", n, hits, BAD, (지시, "스크롤바 한 벌을 그 파일이 들고 있다 (2026-09-18). 안 실으면 브라우저 기본이 나온다")


def c_bat_timeout():
    """`timeout /t` 는 입력이 리다이렉트되면 즉시 죽는다."""
    hits, n = [], 0
    for p in walk(".bat"):
        n += 1
        for i, line in enumerate(rd(os.path.join(ROOT, p)).split("\n"), 1):
            if re.search(r"\btimeout\s+/t\b", line, re.I):
                hits.append("%s:%d" % (p, i))
    return ".bat 에서 timeout /t 를 씀", n, hits, BAD, (실측, "입력이 리다이렉트되면 `Input redirection is not supported` 로 즉시 죽는다")


def c_modal_links():
    """「자세히」·「더보기」가 화면을 벗어나나.

    **걸린 것이 곧 위반은 아니다.** 막는 길이 둘인데 이 검사는 한쪽만
    본다 — `data-modal` 은 보고 **JS 가로채기는 못 본다.** 그래서
    걸린 것을 `LOOK`(봐야 할 자리)으로 낸다. 2026-09-22 에 이것으로
    멀쩡한 코드 둘을 위반으로 넘겨 두 세션이 시간을 썼다.
    """
    hits, n = [], 0
    tag = re.compile(r"<a\s[^>]*href[^>]*>")
    for p in walk(".html"):
        if not p.startswith("holdings/"):
            continue
        s = rd(os.path.join(ROOT, p))
        n += 1
        for m in tag.finditer(s):
            seg = s[m.start():m.start() + 160]
            if re.search(r"더보기|자세히", seg) and "data-modal" not in m.group(0):
                hits.append("%s:%d" % (p, s[:m.start()].count("\n") + 1))
    return "모달로 안 옮긴 「자세히」·「더보기」", n, hits, LOOK, (지시, "「자세히 버튼은 차트에서 모달 띄우는 버튼으로 다 통일해줘」. **JS 가 가로채는 길을 이 검사가 못 본다**")


def c_hook_exec():
    """훅은 실행 비트가 없으면 git 이 **조용히 건너뛴다** — 오류도 안 낸다.

    2026-10-01 에 새로 만든 `post-merge` 가 100644 로 올라갔다. `core.fileMode=false` 라
    chmod 가 저장소에 안 실렸고, 창구가 main 에 합쳐도 카드가 안 움직였다. 「실패가 통과로
    보인다」 꼴 — 저장소에 **기록된** 모드(`git ls-files -s`)를 센다. 작업 트리 비트가 아니다.
    """
    hits, n = [], 0
    try:
        out = subprocess.run(["git", "ls-files", "-s", ".githooks/"], capture_output=True,
                             text=True, cwd=ROOT).stdout
    except Exception:
        return "훅에 실행 비트가 없다", 0, [], BAD, (실측, "git ls-files 를 못 돌렸다")
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        mode, path = parts[0], parts[3]
        if os.path.basename(path).startswith(".") or path.endswith((".md", ".txt")):
            continue
        n += 1
        if mode != "100755":
            hits.append("%s — %s (git update-index --chmod=+x %s)" % (path, mode, path))
    return "훅에 실행 비트가 없다 (git 이 조용히 건너뛴다)", n, hits, BAD, (실측, "2026-10-01 post-merge 가 100644 로 올라가 main 머지 때 카드가 안 움직였다")


def c_nav_gutter():
    """메뉴 줄의 기준선은 하나다 — 홀딩스 격자 (2026-10-01 지시 「홀딩스가 기준이야」).

    둘을 본다. ① `nav.css` 에서 `data-nav=` 선택자가 `.site-nav` 의 padding 을 바꾸는 곳 — 0 이어야
    한다(주석은 뺀다). ② 바탕값 둘(`theme.css` 의 `--grid-max` · `--grid-inset`)이 `frame.css` 의 `.kh-app`
    max-width · `.kh-main` 좌우 padding 과 같은가. frame.css 가 그 변수를 쓰면 복제가 없는 것이라 통과다 —
    「합칠 수 있으면 대조 도구보다 먼저 합친다」. 값을 박지 않고 서로를 읽는다.
    """
    nav = rd(os.path.join(ROOT, "assets/css/nav.css"))
    theme = rd(os.path.join(ROOT, "assets/css/theme.css"))
    frame = rd(os.path.join(ROOT, "holdings/css/frame.css"))
    if not nav or not frame or not theme:
        return "메뉴 기준선이 구역별로 갈림", 0, [], BAD, (지시, "nav.css · theme.css · frame.css 를 못 읽었다")
    strip = lambda x: re.sub(r"/\*.*?\*/", "", x, flags=re.S)
    nav_code, theme_code, frame_code = strip(nav), strip(theme), strip(frame)
    hits, n = [], 2
    for m in re.finditer(r"([^{}]*data-nav=[^{}]*\.site-nav[^{}]*)\{([^}]*)\}", nav_code):
        if re.search(r"\bpadding(-left|-right)?\s*:", m.group(2)):
            hits.append("nav.css — 구역별 예외: " + " ".join(m.group(1).split()))
    gut = re.search(r"--nav-gutter\s*:([^;]*);", nav_code)   # 식 모양은 박지 않는다 — 두 바탕값이 식 안에 있는지만 (2026-11-03 홀딩스 배율이 들어옴)
    if not gut or "var(--grid-inset)" not in gut.group(1) or "var(--grid-max)" not in gut.group(1):
        hits.append("nav.css 의 --nav-gutter 가 theme.css 의 --grid-inset · --grid-max 로 계산되지 않는다")
    gmax = re.search(r"--grid-max\s*:\s*(\d+)px", theme_code)
    gins = re.search(r"--grid-inset\s*:\s*(\d+)px", theme_code)
    app = re.search(r"\.kh-app\s*\{[^}]*max-width\s*:\s*([^;]+);", frame_code)
    main = re.search(r"\.kh-main\s*\{[^}]*padding\s*:\s*\S+\s+([^;\s]+)", frame_code)
    if not gmax or not gins:
        hits.append("theme.css 에 --grid-max · --grid-inset 이 없다")
    elif not app or not main:
        hits.append("frame.css 에서 .kh-app max-width · .kh-main 좌우 padding 을 못 찾았다")
    else:
        a, m_ = app.group(1).strip(), main.group(1).strip()
        if a != "var(--grid-max)" and a != gmax.group(1) + "px":
            hits.append("격자 폭이 갈렸다 — theme.css --grid-max %spx ↔ frame.css .kh-app %s" % (gmax.group(1), a))
        if m_ != "var(--grid-inset)" and m_ != gins.group(1) + "px":
            hits.append("안쪽 여백이 갈렸다 — theme.css --grid-inset %spx ↔ frame.css .kh-main %s" % (gins.group(1), m_))
    return "메뉴 기준선이 구역별로 갈림 · 홀딩스 격자와 어긋남", n, hits, BAD, (지시, "「홀딩스가 기준이야」 (2026-10-01) — 구역을 오갈 때 메뉴가 44px 움직였다")

# 다른 구역 파일을 거는 세 모양 — CSS 링크 · script src · JS import.
# 처음에는 CSS 링크만 셌다가 Insight 가 `../../holdings/js/components/modal.js` 를 import 하는 것을
# 놓쳤다 (2026-10-02 · 창구 카드). **상대 경로를 거는 파일 자리에서 풀어 구역을 견준다** — 깊이를 박지 않는다.
_SHARED_REF = [
    ((".html",), re.compile(r'<link[^>]*\bhref="((?:\.\.?/|/(?!/))[^"]+\.css)"')),
    ((".html",), re.compile(r'<script[^>]*\bsrc="((?:\.\.?/|/(?!/))[^"]+\.m?js)"')),
    ((".html", ".js"), re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)['"]((?:\.\.?/|/(?!/))[^'"]+\.m?js)['"]""")),
]
# `/` 로 시작하는 주소(/holdings/…)는 저장소 뿌리에서 푼다 — 처음 판은 ./ · ../ 만 세서 Insight 가 /holdings/js/store/timing.js 를
# 건 것이 「거는 쪽 둘 이상」 에 안 나왔다(2026-11-06 qa 찾음 · 재권님 「응」). `//` 로 시작하는 바깥 주소는 안 센다
_PUBLIC = ("assets/",)   # 룰이 정한 공용 자리 (「공통 자원은 루트에 하나만 둔다」)


def shared_files():
    """({거는 대상: [거는 파일들]}, 훑은 파일 수) — 거는 파일과 **다른 구역**에 있는 대상만."""
    by, n = {}, 0
    for p in walk(".html", ".js"):
        if p.startswith("temp/"):
            continue
        n += 1
        src_zone = p.split("/", 1)[0] if "/" in p else ""
        text = rd(os.path.join(ROOT, p))
        for exts, rx in _SHARED_REF:
            if not p.endswith(exts):
                continue
            for m in rx.finditer(text):
                ref = m.group(1)
                base = "" if ref.startswith("/") else os.path.dirname(p)
                t = os.path.normpath(os.path.join(base, ref.lstrip("/"))).replace("\\", "/")
                if t.startswith("..") or "/" not in t or t.startswith(_PUBLIC):
                    continue
                if t.split("/", 1)[0] == src_zone:
                    continue
                by.setdefault(t, set()).add(p)
    return {t: sorted(v) for t, v in by.items()}, n


def c_shared_css():
    """구역 밖에서 거는 파일은 「거는 쪽이 둘 이상인 파일」 이다 (2026-10-01 지시 「같이쓴다」).

    다른 구역 화면이 거는 파일(CSS 링크 · script src · JS import)을 **「봐야 할 자리」** 로 낸다 — 거는 것
    자체는 위반이 아니고, 그 파일을 고치는 쪽이 거는 화면 전부를 보고 다른 쪽에 먼저 알려야 한다는 표시다.
    파일 이름도 구역 이름도 박지 않는다. `assets/` 는 룰이 정한 공용 자리라 뺀다.
    """
    by, n = shared_files()
    hits = ["%s  ← %s" % (t, ", ".join(v)) for t, v in sorted(by.items())]
    return "거는 쪽이 둘 이상인 구역 파일 (CSS·JS)", n, hits, LOOK, (지시, "「같이쓴다」 (2026-10-01) — 고치면 거는 화면 전부를 보고 다른 쪽 세션에 먼저 알린다")

def c_main_guard():
    """개발 · 메인 자리는 재권님 허락 없이 건드리지 않는다 (2026-10-01 지시) — 장치가 조용히 꺼지는 것을 잡는다.

    훅 등록(settings.json) · 훅 파일 · 스킬 · deny 셋이 **다 있어야** 한다. 하나라도 빠지면 위반.
    2026-10-01 17:4x 에 한 세션이 메인 8765 의 market.db 를 쓰기 모드로 열어 journal_mode 가 바뀌었다.
    """
    hits, n = [], 4
    try:
        st = json.loads(rd(os.path.join(ROOT, ".claude/settings.json")) or "{}")
    except Exception:
        st = {}
    hooks = st.get("hooks", {}).get("PreToolUse", [])
    if not any("hook-main-guard" in h.get("command", "") for g in hooks for h in g.get("hooks", [])):
        hits.append(".claude/settings.json 에 hook-main-guard 훅 등록이 없다")
    if not os.path.exists(os.path.join(ROOT, "tools/hook-main-guard.py")):
        hits.append("tools/hook-main-guard.py 가 없다")
    if not os.path.exists(os.path.join(ROOT, ".claude/skills/main-guard/SKILL.md")):
        hits.append(".claude/skills/main-guard/SKILL.md 가 없다")
    deny = st.get("permissions", {}).get("deny", [])
    if not any("install.command 8765" in x for x in deny) or not any(x.endswith("kr.kjcstudio.kis-proxy)") for x in deny):
        hits.append(".claude/settings.json deny 에 개발 · 메인 자리 항목(install.command 8765 · launchctl 개발 서버)이 없다")
    return "개발 · 메인 자리 안전장치가 빠짐", n, hits, BAD, (지시, "「메인쪽은 내 허락없이 절대 건들면 안되는곳이야 안정장치를 여러개 만들어줘」 (2026-10-01)")

def c_rule_sync():
    """룰 문서는 폴더가 뒤처져도 최신을 읽는다 (2026-11-09 지시) — 훅이 조용히 꺼지는 것을 잡는다.

    tools/hook-rule-sync.py 가 세 자리(SessionStart · UserPromptSubmit · PreToolUse)에 **다 등록돼 있어야** 한다.
    PreToolUse 는 세션 간 메시지 턴(UserPromptSubmit 이 안 돈다)을 잡는 자리라 빠지면 창구 · 작업우선순위 · qa 가 비게 된다.
    """
    hits, n = [], 4
    try:
        st = json.loads(rd(os.path.join(ROOT, ".claude/settings.json")) or "{}")
    except Exception:
        st = {}
    for ev in ("SessionStart", "UserPromptSubmit", "PreToolUse"):
        gs = st.get("hooks", {}).get(ev, [])
        if not any("hook-rule-sync" in h.get("command", "") for g in gs for h in g.get("hooks", [])
                   if ev != "PreToolUse" or g.get("matcher") in ("*", "", None)):
            hits.append(".claude/settings.json %s 에 hook-rule-sync 훅 등록이 없다%s" % (ev, " (모든 도구 matcher 로)" if ev == "PreToolUse" else ""))
    if not os.path.exists(os.path.join(ROOT, "tools/hook-rule-sync.py")):
        hits.append("tools/hook-rule-sync.py 가 없다")
    return "룰 최신 읽기 훅이 빠짐", n, hits, BAD, (지시, "「룰을 공통으로 다 세션별로 잘 읽을 수 있도록」 (2026-11-09)")

def c_rule_text():
    """단타 코드를 짜는 세션에 투자전략 「룰」 탭 정의 글을 넣는 훅 (2026-12-03 재권님 「만들어」) — 훅이 조용히 꺼지는 것을 잡는다.

    tools/hook-rule-text.py 가 두 자리(SessionStart · PreToolUse 모든 도구)에 등록돼 있어야 하고, 읽는 셈 tools/rule-text.py 가 있어야 한다.
    """
    hits, n = [], 3
    try:
        st = json.loads(rd(os.path.join(ROOT, ".claude/settings.json")) or "{}")
    except Exception:
        st = {}
    for ev in ("SessionStart", "PreToolUse"):
        gs = st.get("hooks", {}).get(ev, [])
        if not any("hook-rule-text" in h.get("command", "") for g in gs for h in g.get("hooks", [])
                   if ev != "PreToolUse" or g.get("matcher") in ("*", "", None)):
            hits.append(".claude/settings.json %s 에 hook-rule-text 훅 등록이 없다%s" % (ev, " (모든 도구 matcher 로)" if ev == "PreToolUse" else ""))
    for f in ("tools/hook-rule-text.py", "tools/rule-text.py"):
        if not os.path.exists(os.path.join(ROOT, f)):
            hits.append(f + " 가 없다")
    return "룰 탭 정의 글 훅이 빠짐", n, hits, BAD, (지시, "「거기를 바탕으로 코딩하게끔」 · 「만들어」 (2026-12-03)")

def c_main_ok_log():
    """KJC_MAIN_OK=1 을 쓴 기록 — 허락은 기계가 못 보니 **몇 번 썼는지**를 「봐야 할 자리」 로 낸다 (작업우선순위 · 홈페이지_정리 검토)."""
    p = os.path.join(ROOT, "logs", "main-ok.log")
    if not os.path.exists(p):
        return "KJC_MAIN_OK=1 사용 기록", 1, [], LOOK, (지시, "아직 한 번도 안 썼다")
    lines = [l for l in rd(p).splitlines() if l.strip()]
    return "KJC_MAIN_OK=1 사용 기록 (허락받고 쓴 것인지 재권님이 보신다)", 1, [l[:150] for l in lines[-10:]], LOOK, (지시, "「메인쪽은 내 허락없이 절대 건들면 안되는곳」 — 쓴 자국을 남긴다")


def c_root_moved():
    """루트 절 ↔ 하위 md 두 벌 대조(묶음 ⑦ · 재권님 「하위 md 로 뺄 부분도 체크 · 동작에 오류가 없게」 12-09 15:2x) · 봐야 할 자리. 두 갈래를 함께 본다.

    ① 지금 — 루트 절과 같은 제목 절이 룰북 · 업무 파일 · 경로 룰에 있으면 루트에만 있는 문장을 센다(두 벌이 갈림).
    ② 지운 줄 — 루트에서 지운 줄(장바구니 diff + 루트를 고친 마지막 커밋 diff 의 - 줄)이 하위 md 셋 어디에도 없으면 센다 — 옮기다 잃은 글.
       ① 만으로는 지운 문장이 셈에서 사라져 잃는 순간 초록이 된다(qa 시뮬 12-09).
    문장은 번호 · 목록 표 · 굵게 · 앞뒤 빈칸을 빼고 댄다(rule-sentences 와 같은 결 · qa 시뮬 헛걸림 셋). 가리킴 줄 · 주석 · 가로줄 · 경위 줄은 뺀다(표 줄은 ② 만 셈).
    ② 의 하위 md 는 장바구니 판으로 읽는다 · 루트 안에서 고쳐 쓴 줄은 뺀다. 「마지막 루트 커밋」 은 다음 루트 커밋까지 같은 커밋이라 일부러 지운 줄도 그때까지 뜬다(봐야 할 자리 · 막지 않음).
    """
    def norm(x):
        x = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", x.strip())
        return x.replace("**", "").strip()
    def keep(x):
        return len(x) > 8 and not x.startswith(("|", "<!--", "---", "#")) and "본문은" not in x and not x.startswith("경위(그날")
    def secs(t):
        out, cur = {}, None
        for l in t.splitlines():
            m = re.match(r"^#{2,4} (.+)", l)
            if m:
                cur = m.group(1).strip(); out[cur] = []
            elif cur:
                out[cur].append(l)
        return out
    def sent(ls):
        return {y for y in (norm(x) for x in ls) if keep(y)}
    rt = rd(os.path.join(ROOT, "CLAUDE.md"))
    root = secs(rt)
    other, subtxt, walked = {}, [], set()
    for d in (".claude/playbook", ".claude/work", ".claude/rules"):
        p = os.path.join(ROOT, d)
        if os.path.isdir(p):
            for f in sorted(os.listdir(p)):
                if f.endswith(".md"):
                    t = rd(os.path.join(p, f))
                    r = subprocess.run(["git", "-C", ROOT, "show", ":%s/%s" % (d, f)], capture_output=True, text=True, encoding="utf-8")
                    staged = r.stdout if r.returncode == 0 else ""   # 장바구니 판 — 옮긴 줄을 안 담고 루트 지움만 담은 커밋을 잡으려(qa 다시 시뮬 (라))
                    subtxt.append(" ".join(norm(x) for x in staged.splitlines()))
                    for k, v in secs(t).items():
                        other.setdefault(k, set()).update(sent(v))
                        if any("결정 줄은 `CLAUDE.md` 같은 절에" in x for x in v):
                            walked.add(k)            # 두 벌 걷기(12-10)로 결정 줄을 루트에 남긴 절
    subtxt = " ".join(subtxt)
    hits, n = [], 0
    for k, v in root.items():
        if k not in other:
            continue
        if k in walked or any("상세(사례 · 잰 것)는" in x for x in v):
            continue                              # 두 벌 걷기(12-10) 뒤 루트가 결정 줄 · 룰북은 상세 — 루트에만 있는 문장이 맞는 자리(①)
        n += 1
        only = sent(v) - other[k]
        if only:
            hits.append("① CLAUDE.md 「%s」 — 루트에만 있는 문장 %d: %s" % (k[:40], len(only), sorted(only)[0][:50]))
    gone, added = set(), []
    for args in (["diff", "--cached", "-U0", "--", "CLAUDE.md"], ["log", "-1", "-p", "-U0", "--format=", "--", "CLAUDE.md"]):
        r = subprocess.run(["git", "-C", ROOT, "-c", "core.quotepath=false"] + args, capture_output=True, text=True, encoding="utf-8")
        gone |= {norm(l[1:]) for l in r.stdout.splitlines() if l.startswith("-") and not l.startswith("---")}
        added += [set(norm(l[1:]).split()) for l in r.stdout.splitlines() if l.startswith("+") and not l.startswith("+++")]
    now = rt
    def rewritten(x):                             # 루트 안에서 고쳐 쓴 줄 — 더한 줄과 낱말 절반 넘게 겹치면 옮김이 아니다(qa 다시 시뮬 (가))
        w = set(x.split())
        return bool(w) and any(len(w & a) * 2 > len(w) for a in added)
    def keep2(x):                                 # 표 줄도 센다 — 루트 표를 옮기다 비는 자리(qa 다시 시뮬 (다)) · 구분 줄 · 짧은 칸은 뺀다
        return keep(x) or (x.startswith("|") and len(x.strip("|- ")) > 8)
    lost = sorted(x for x in gone if keep2(x) and x not in now and x not in subtxt and not rewritten(x))   # 하위 md 는 이어 붙인 글에서 찾는다 — 두 줄을 한 줄로 이어 옮긴 것(qa 다시 시뮬 (나))
    for x in lost[:5]:
        hits.append("② 루트에서 지운 줄이 하위 md 에 없음: " + x[:60])
    if len(lost) > 5:
        hits.append("② … 그 밖 %d줄" % (len(lost) - 5))
    return "루트 절 · 하위 md 두 벌 대조(같은 제목 %d / 루트 절 %d · 지운 줄 %d)" % (n, len(root), len(gone)), n + len(gone), hits, LOOK, (지시, "묶음 ⑦ 루트 줄이기 — 재권님 「동작에 오류가 없게」 (2026-12-09)")


def c_doc_head():
    """룰 파일 머리 칸 넷이 있나 · 상태가 셋 중 하나인가 — 「룰 파일 머리」(2026-12-09) · 묶음 ⑧ 첫째 장치(재권님 「응」 15:05) · 처음은 봐야 할 자리.

    대상은 경로 룰 · 업무 파일 · 룰북(폴더로 셈 · 이름을 박지 않음). 상태 값은 「살아 있음 · 옮기는 중 · 걷을 것」 으로 시작해야 한다.
    """
    files = []
    for d in (".claude/rules", ".claude/work", ".claude/playbook"):
        p = os.path.join(ROOT, d)
        if os.path.isdir(p):
            files += [os.path.join(d, f) for f in sorted(os.listdir(p)) if f.endswith(".md")]
    hits = []
    for f in files:
        t = rd(os.path.join(ROOT, f))
        if "**머리**" not in t:
            hits.append(f + " — 「**머리**」 없음")
            continue
        h = t[t.index("**머리**"):]
        h = h[:re.search(r"\n(#|\*\*[^머])|\Z", h[8:]).start() + 8]   # 머리 칸만 본다 — 본문 예시 줄로 지나가지 않게(qa 시뮬 12-09)
        k = h.find("\n- **")
        if k >= 0 and h.find("\n\n", k) >= 0:
            h = h[:h.find("\n\n", k)]                 # 머리 목록 뒤 빈 줄에서 끊는다 — 맨 글 문단의 예시 줄을 머리로 안 읽게(qa 다시 시뮬 12-09)
        miss = [k for k in ("상태", "만든 날", "드는 길", "요약") if ("- **%s** —" % k) not in h]
        if "- **한 줄** —" in h:                  # 업무 꼴 — 상태 · 드는 길은 꼭 · 만든 날 · 요약은 한 줄이 대신(qa 시뮬 12-09 헛통과 (가)(나))
            miss = [k for k in miss if k in ("상태", "드는 길")]
        if miss:
            hits.append(f + " — 칸 없음: " + " · ".join(miss))
        m = re.search(r"- \*\*상태\*\* — (.+)", h)
        if m and not m.group(1).startswith(("살아 있음", "옮기는 중", "걷을 것")):
            hits.append(f + " — 상태 값이 셋 밖: " + m.group(1)[:30])
    return "룰 파일 머리 칸 · 상태", len(files), hits, LOOK, (지시, "「룰 파일 머리」 · 묶음 ⑧ 「응」 (2026-12-09)")


def _pillars():
    """기둥 이름 목록 — 루트 「## 총칙 — X」 제목에서 읽는다(박지 않음) · 날짜 괄호는 뗀다."""
    t = rd(os.path.join(ROOT, "CLAUDE.md"))
    return [re.sub(r"\s*\(20\d\d-[^)]*\)\s*$", "", m).strip() for m in re.findall(r"^## (총칙 — .+)$", t, re.M)]


def c_pillar_lines():
    """「바라보는 기둥」 줄 — ① 줄 없는 룰 파일 ② 줄 없는 루트 큰 절(총칙 절 밖) ③ 기둥 목록 밖 이름(봐야 할 자리 · 막지 않음).
    총칙빠짐 문안 2절 검사 둘(재권님 「좋아 이대(로)」 12-10 11:5x). 룰 파일 범위는 폴더 · 이름으로 셈(경로 룰 · 업무 · 룰북 · 절차서 · 이름 CLAUDE.md · SKILL.md).
    룰 파일 안 절은 파일 머리 줄에 딸린 것으로 센다 · 「사전」 은 받는다(기둥 아님) · 사전 파일 자신(총칙참고)은 줄이 없어도 된다."""
    pil = _pillars()
    if not pil:
        return "바라보는 기둥 줄", 0, ["루트 총칙 절 제목을 못 읽음 — 못 잼"], LOOK, (지시, "총칙빠짐 2절")
    files = []
    for d in (".claude/rules", ".claude/work", ".claude/playbook", ".claude/commands"):
        q = os.path.join(ROOT, d)
        if os.path.isdir(q):
            files += [os.path.join(d, f) for f in sorted(os.listdir(q)) if f.endswith(".md")]
    try:
        ls = subprocess.run(["git", "ls-files", "*CLAUDE.md", "*SKILL.md"], capture_output=True, text=True, cwd=ROOT, timeout=10).stdout.split()
    except Exception:
        return "바라보는 기둥 줄", 0, ["git ls-files 를 못 돌림 — 못 잼"], LOOK, (지시, "총칙빠짐 2절")
    files += [f for f in ls if os.path.basename(f) in ("CLAUDE.md", "SKILL.md") and f != "CLAUDE.md"]
    hits = []
    line = re.compile(r"\*\*바라보는 기둥\*\* — 「([^」]+)」")
    def odd(name):
        return name != "사전" and not any(name.startswith(x) for x in pil)   # 사전은 기둥 아님(룰 문서 쓰는 법 「룰 글은 셋으로 가른다」)
    for f in files:
        t = rd(os.path.join(ROOT, f))
        m = line.search(t)
        if not m and "- **요약** — 사전" in t:
            continue                                  # 사전 파일 — 기둥 아님
        if not m:
            hits.append(f + " — 기둥 줄 없음")
        elif odd(m.group(1)):
            hits.append(f + " — 기둥 목록 밖: " + m.group(1)[:24])
    root = rd(os.path.join(ROOT, "CLAUDE.md"))
    parts = re.split(r"(?m)^(## .+)$", root)
    n = 0
    for i in range(1, len(parts), 2):
        head, body = parts[i], parts[i + 1]
        if head.startswith("## 총칙"):
            continue
        n += 1
        top = re.split(r"(?m)^#{3,4} ", body)[0]
        m = line.search(top)
        if not m:
            hits.append("CLAUDE.md 「%s」 — 기둥 줄 없음" % head[3:40])
        elif odd(m.group(1)):
            hits.append("CLAUDE.md 「%s」 — 기둥 목록 밖: %s" % (head[3:30], m.group(1)[:24]))
    return "바라보는 기둥 줄(룰 파일 · 루트 큰 절)", len(files) + n, hits, LOOK, (지시, "총칙빠짐 2절 · 재권님 「좋아 이대(로)」 (2026-12-10)")


def strip_js_comments(src):
    """JS 의 /* */ 와 // 주석을 뺀다 — 줄 수는 그대로 둔다.

    따옴표를 따라가는 방식은 정규식 리터럴(/'/ 등) 하나에 어긋나 **주석 안의 예시가 코드로 세어졌다**(첫 판 ·
    daily-view.js 의 「전에는 setInterval(load, 60_000)」). 그래서 단순하게 간다 — 블록 주석은 통째로,
    // 는 앞 글자가 「:」 가 아닐 때만(「http://」 를 주석으로 읽지 않게)."""
    src = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    return re.sub(r"(^|[^:\\])//[^\n]*", r"\1", src)


def _call_args(s, start):
    """s[start] 가 「(」 일 때 맨 바깥 쉼표로 나눈 인자 목록."""
    depth, args, cur, i = 0, [], [], start
    while i < len(s):
        c = s[i]
        if c in "([{":
            depth += 1
            if depth == 1 and c == "(":
                i += 1; continue
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                args.append("".join(cur)); return args
        elif c == "," and depth == 1:
            args.append("".join(cur)); cur = []; i += 1; continue
        cur.append(c); i += 1
    return args


def c_screen_timers():
    """화면에 박힌 주기 — 숫자로 정한 타이머 (2026-10-03 · 개발1 셈 · 재권님 12:3x 「화면에 박힌 주기 지우기」 의 재발 검사).

    화면은 서버에 주기로 묻지 않는다 — 서버가 알려준다(「캐시·주기·한도 값을 화면에 박지 않는다」). 그런데
    **숫자 타이머가 서버를 묻는지 그리기인지는 기계가 못 가른다** — 시계 30초 · 「몇 초 전」 1초 · 미룸 180ms 도
    같은 모양이다. 그래서 **「봐야 할 자리」** 로 낸다. 세는 것:
      ① setInterval · setTimeout 의 지연 자리가 숫자식(30_000 · 30 * 1000 · 180)
      ② everyServerMs · serverMs 의 **열쇠 자리**에 숫자 (대체값 자리의 숫자는 허용)
    허용 — 이름에 FALLBACK 이 든 상수 · 지연이 0 이거나 없는 것. 주석은 빼고 센다. 범위 holdings/js · company-setup.
    """
    hits, n = [], 0
    num = re.compile(r"^[\s0-9_.*+()]+$")
    call = re.compile(r"\b(setInterval|setTimeout|everyServerMs|serverMs)\s*\(")
    for p in walk(".js"):
        if not (p.startswith("holdings/js/") or p.startswith("company-setup/")):
            continue
        n += 1
        s = strip_js_comments(rd(os.path.join(ROOT, p)))
        for m in call.finditer(s):
            args = _call_args(s, m.end() - 1)
            pos = 1 if m.group(1).startswith("set") else 0
            if len(args) <= pos:
                continue
            a = args[pos].strip()
            if "FALLBACK" in a or not num.match(a) or not re.search(r"[1-9]", a):
                continue
            line = s[:m.start()].count("\n") + 1
            hits.append("%s:%d  %s(… %s)" % (p, line, m.group(1), a))
    return "화면에 박힌 주기 (숫자 타이머)", n, hits, LOOK, (지시, "「화면은 서버에 주기로 묻지 않는다 — 서버가 알려준다」 (2026-10-02) — **서버를 묻는 것만 위반**, 그리기 주기는 괜찮다")


GLOSSARY = "data/glossary.json"


def glossary_items():
    try:
        return json.loads(rd(os.path.join(ROOT, GLOSSARY)) or "{}").get("items") or []
    except Exception:
        return []


def strip_html_comments(src):
    """html 의 <!-- --> 를 뺀다 — 줄 수는 그대로 둔다."""
    return re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)


# 화면이 용어를 가리키는 표기 — 한 표기만 세면 「그 표기로는 없다」 가 된다(qa 2026-10-12).
# 속성(큰 · 작은따옴표 · JS 문자열 안의 \") · dataset.term = … · setAttribute('data-term', …)
TERM_REFS = [
    re.compile(r"""data-term=(\\?)(["'])(.*?)\1\2"""),
    re.compile(r"""\.dataset\.term\s*=\s*()(["'`])(.*?)\2"""),
    re.compile(r"""\.dataset\[\s*["']term["']\s*\]\s*=\s*()(["'`])(.*?)\2"""),
    re.compile(r"""setAttribute\(\s*["']data-term["']\s*,\s*()(["'`])(.*?)\2\s*\)"""),
]
DYNAMIC = re.compile(r"""[$+{}'"`\\]""")      # 값을 이어 붙이거나 변수로 채우는 것 — 실행해 봐야 안다


def strip_comments_quoted(src):
    """// · /* */ 를 빼되 따옴표 안은 건너뛴다 — 줄 수는 그대로 둔다. 용어 표시를 셀 때만 쓴다.

    strip_js_comments 는 따옴표를 안 봐서 「href="//cdn…"」 · 「'holdings/*.js'」 뒤의 표시까지 지웠다(qa 2026-10-12 재시험).
    ' 와 " 는 줄 끝에서 닫는다 — 정규식 리터럴(/'/)이나 글 속 「don't」 가 따옴표를 열어도 그 줄에서 끝난다.
    틀려도 주석을 덜 지우는 쪽이라 「놓침」 이 아니라 「더 셈」 으로 난다."""
    out, i, n, q = [], 0, len(src), None
    while i < n:
        c = src[i]
        if q:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(src[i + 1]); i += 2; continue
            if c == q or (c == "\n" and q != "`"):
                q = None
            i += 1
        elif c in "'\"`":
            q = c; out.append(c); i += 1
        elif src.startswith("//", i) and (i == 0 or src[i - 1] not in ":\\"):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("\n" * src.count("\n", i, j)); i = j
        else:
            out.append(c); i += 1
    return "".join(out)


def term_refs(src):
    """(줄, 값) — 주석은 빼고 센다. 값을 이어 붙인 것(변수 · ${})은 뺀다. 빈 값은 '' 로 낸다. 줄 번호순."""
    src = strip_comments_quoted(strip_html_comments(src))
    out = []
    for pat in TERM_REFS:
        for m in pat.finditer(src):
            v = m.group(3)
            if DYNAMIC.search(v):
                continue
            out.append((src[:m.start()].count("\n") + 1, v))
    return sorted(out)


def c_glossary():
    """용어 설명은 한 곳에만 쓴다 (2026-10-12 지시) — 용어집 안이 어긋나거나 화면이 없는 용어를 가리키면 위반.

    용어집 안 — id · term 이 없다 · 겹친다 · 같은 「찾을 글자」(match) 가 두 항목에 있다 · 한 줄 뜻(short)이 비었다.
    화면 — 용어를 가리키는 표기(term_refs)의 값이 용어집에 없거나 비었다. 주석 안은 안 센다.
    순서가 「용어집 먼저 → 화면」 이라 막는다.
    """
    items = glossary_items()
    hits, seen, ms = [], {}, {}
    keys = set()
    for i, it in enumerate(items):
        for k in ("id", "term"):
            v = it.get(k)
            if not v:
                hits.append("%s 안 %d번째 항목에 %s 칸이 없다" % (GLOSSARY, i + 1, k))
                continue
            if v in seen.get(k, set()):
                hits.append("%s 안 %s 겹침: %s" % (GLOSSARY, k, v))
            seen.setdefault(k, set()).add(v)
        if not (it.get("short") or "").strip():
            hits.append("%s 안 한 줄 뜻(short) 없음: %s" % (GLOSSARY, it.get("id")))
        for m in it.get("match") or []:
            if m in ms and ms[m] != it.get("id"):
                hits.append("%s 안 찾을 글자 「%s」 가 두 항목에: %s · %s" % (GLOSSARY, m, ms[m], it.get("id")))
            ms[m] = it.get("id")
        keys |= {it.get("id"), it.get("term")} | set(it.get("match") or [])
    keys.discard(None)
    n = len(items)
    for f in walk(".html", ".js"):
        # projects/data/rulebook-docs.js 는 룰 문서 본문을 뽑은 글이다 — 그 안 「data-term "X"」 는 룰의 예시이지 화면이 아니다(12-07)
        if f.startswith(("temp/", "assets/js/glossary.js", "projects/data/rulebook-docs.js")):
            continue
        for line, t in term_refs(rd(os.path.join(ROOT, f))):
            n += 1
            if not t.strip():
                hits.append("%s:%d  용어 표시의 값이 비었다" % (f, line))
            elif t not in keys:
                hits.append("%s:%d  data-term \"%s\" — 용어집에 없다(용어집에 먼저 넣는다)" % (f, line, t))
    return "용어집이 어긋남 · 없는 용어를 가리킴", n, hits, BAD, (지시, "「하나 써놓으면 전체 페이지에 다 들어가도록」 (2026-10-12)")


def _is_def(v):
    """한 줄 뜻으로 읽히는 글자인가 — 종목 줄임 이름(「삼성」) · false 같은 값은 뜻이 아니다(qa 2026-10-12 재시험)."""
    return isinstance(v, str) and len(v.strip()) >= 12


def _entry(x):
    if not isinstance(x, dict):
        return False
    term = isinstance(x.get("term"), str) and bool(x["term"].strip())
    match = isinstance(x.get("match"), (list, str)) and bool(x.get("match"))
    return _is_def(x.get("short")) and (term or match) or term and match


def glossary_shapes(d, path="$"):
    """json 안에서 용어집 모양을 찾는다 — 어느 열쇠 아래든 · 목록이든 사전(이름 → 항목)이든."""
    if isinstance(d, list):
        if sum(map(_entry, d)) >= 2:
            yield path
        for i, x in enumerate(d):
            yield from glossary_shapes(x, "%s[%d]" % (path, i))
    elif isinstance(d, dict):
        vals = list(d.values())
        if sum(map(_entry, vals)) >= 2 or sum(isinstance(v, dict) and _is_def(v.get("short")) for v in vals) >= 2:
            yield path
            return
        for k, v in d.items():
            yield from glossary_shapes(v, "%s.%s" % (path, k))


# 열쇠는 따옴표가 있어도 없어도 된다(「term:」 · 「"term":」). short 는 글자 · match 는 글자나 목록일 때만.
JS_TERM = re.compile(r"""(?<![\w$])["']?term["']?\s*:\s*["'`]""")
JS_DEF = re.compile(r"""(?<![\w$])["']?(?:short["']?\s*:\s*["'`]|match["']?\s*:\s*[\["'`])""")


def js_entries(src):
    """term 열쇠를 품은 객체 글자 중 short · match 도 가진 것의 개수 — 안에 다른 객체가 들어 있어도 센다."""
    n, seen = 0, set()
    for m in JS_TERM.finditer(src):
        d, a = 0, m.start()
        while a > 0:                      # 감싸는 「{」 를 거꾸로 찾는다
            a -= 1
            if src[a] == "}":
                d += 1
            elif src[a] == "{":
                if d == 0:
                    break
                d -= 1
        else:
            continue
        d, b = 0, a
        while b < len(src):               # 짝 「}」
            if src[b] == "{":
                d += 1
            elif src[b] == "}":
                d -= 1
                if d == 0:
                    break
            b += 1
        if a not in seen and JS_DEF.search(src, a, b):
            seen.add(a); n += 1
    return n


def c_glossary_copy():
    """용어집 밖에 용어 설명이 또 생겼나 — 「봐야 할 자리」 (2026-10-12).

    이름을 박지 않고 모양으로 센다(창구 검토) — 루트 용어집 밖에 「term 과 match」(또는 short 와 term · match)를 가진 항목이
    둘 이상 모여 있으면 또 하나의 용어집이다. json 은 어느 열쇠 아래든 · 사전 꼴(이름 → 항목)이든 보고, js 는 그런 객체 글자가
    둘 이상인 파일을 낸다(qa 2026-10-12). 그리고 화면 코드 · 데이터에 용어집의 한 줄 뜻(short)이 그대로 들어 있으면 설명을 베낀 것이다.
    위반으로 내지 않는다 — 같은 문장이 우연히 맞을 수 있다.
    """
    items = glossary_items()
    shorts = [x["short"] for x in items if len(x.get("short") or "") >= 12]
    hits, n = [], 0
    for f in walk(".json", ".js", ".html"):
        if f in (GLOSSARY, "assets/js/glossary.js") or f.startswith(("temp/", "debugging/history/", "logs/")):
            continue
        src = rd(os.path.join(ROOT, f))
        n += 1
        if f.endswith(".json") and "short" in src or f.endswith(".json") and "term" in src:
            try:
                for where in list(glossary_shapes(json.loads(src)))[:1]:
                    hits.append("%s %s — 용어집 모양이 %s 밖에 있다" % (f, where, GLOSSARY))
            except Exception:
                pass
        elif f.endswith(".js") and js_entries(strip_comments_quoted(src)) >= 2:
            hits.append("%s — 용어집 모양의 객체(term 과 short · match)가 %s 밖에 있다" % (f, GLOSSARY))
        for sh in shorts:
            if sh in src:
                hits.append("%s — 용어집 한 줄 뜻이 그대로 있다: %s" % (f, sh[:30]))
    return "용어집 밖의 용어 설명", n, hits, LOOK, (지시, "「같은 단어가 여기저기에서 설명이 들어가는 게 아니고」 (2026-10-12)")


_HOST = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
def _main_host():
    """메인 주소의 호스트 — `holdings/server/dart.py` 의 `MAIN_URL` 한 곳에서 읽는다(값을 이 검사에 박지 않는다 ·
    「알림 · 화면 밖으로 나가는 글의 링크는 메인 주소 한 곳에서」 2026-11-11). 못 읽으면 None."""
    m = re.search(r'^MAIN_URL\s*=\s*["\']https?://([^/"\']+)', rd(os.path.join(ROOT, "holdings/server/dart.py")), re.M)
    return m.group(1).lower() if m else None


# 우리 주소 — 「바깥 주소 셈」 에서 뺀다. 메인 호스트는 상수에서 읽는다(전에는 옛 주소만 박혀 있어 새 메인이 바깥으로 세어졌다)
# · 옛 주소(thekjcstudio.com)는 거둘지가 재권님 홀딩이라 그대로 둔다
_LOCAL = tuple(x for x in ("localhost", "127.0.0.1", "thekjcstudio.com", _main_host()) if x)


def _domain(h):
    """호스트의 도메인 끝 — 보통 끝 둘, 나라 도메인 아래 한 칸(co.kr · or.kr · go.kr 꼴)이면 끝 셋."""
    p = h.lower().split(".")
    if len(p) >= 3 and len(p[-1]) == 2 and len(p[-2]) <= 3:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def c_same_source():
    """두 구역이 같은 값을 쓰면 받는 곳은 서버 하나 (2026-10-14 재권님 「응 해줘」 · 「두 구역이 같은 값을 쓰면」).

    서버(`holdings/server/`)가 부르는 바깥 주소의 호스트를 **서버 코드에서 뽑아**(목록을 박지 않는다), **서버 밖 전부**
    (폴더 이름을 박지 않는다 · 2026-10-14 qa — 범위를 박았더니 tools/ · holdings/worker/ 를 놓쳤다)에서 같은 도메인을
    부르는 파일을 「봐야 할 자리」 로 낸다. **호스트가 아니라 도메인 끝으로 견준다** — api.stlouisfed.org 와
    fred.stlouisfed.org 처럼 표기만 다른 같은 출처를 놓치지 않으려고(qa). 같은 바깥 값을 도구가 따로 받는 자리다 —
    위반은 아니다. 서버 쪽에 보기 링크 · Referer 주소가 섞여 「같은 값」 이 아닌 짝도 나온다 — 그래서 봐야 할 자리다.
    주석은 빼고 센다.
    """
    srv = set()
    for f in walk(".py"):
        if f.startswith("holdings/server/"):
            srv |= set(_HOST.findall(strip_py_comments(rd(os.path.join(ROOT, f)))))
    srv = {_domain(h) for h in srv if h not in _LOCAL}
    hits, n = [], 0
    for f in walk(".py", ".js", ".html", ".sh"):
        if f.startswith("holdings/server/") or f == "tools/check-rules.py":
            continue
        n += 1
        src = rd(os.path.join(ROOT, f))
        src = strip_py_comments(src) if f.endswith(".py") else strip_js_comments(src)
        src = re.sub(r'href\s*=\s*["\'][^"\']*["\']', "", src)   # 누르는 링크는 받는 곳이 아니다(qa · 논문 링크 오탐)
        got = sorted({_domain(h) for h in _HOST.findall(src)} & srv)
        if got:
            hits.append("%s — 서버도 받는 곳: %s" % (f, " · ".join(got)))
    return "서버와 같은 바깥 출처를 따로 받는 곳", n, hits, LOOK, (지시, "「홀딩스와 인사이트에 중복된 값들 … 룰 잡아봐」 (2026-10-14) — 받는 곳은 서버 하나")


_SENDS = re.compile(r"telegram", re.I)   # 보내는 파일만이 아니라 글을 만드는 파일까지 — 글을 지어 넘기는 파일(daily.py)은 보내는 함수를 안 부른다(qa 11-11 시뮬)
_DOCSTR = re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'')
_CALLS = re.compile(r"urlopen|Request\(|requests\.|_URL\b|\burl\b|BASE|--port|%d/")      # 서버를 부르는 주소 — 보내는 글이 아니다


def c_alert_links():
    """알림 · 화면 밖으로 나가는 글의 링크는 메인 주소 한 곳에서 (2026-11-11 재권님 「옮긴 홈페이지룰로 통일해」).

    텔레그램을 다루는 파이썬 전부(폴더를 박지 않는다 — 「telegram」 글자가 든 파일 · 글만 짓고 보내지는 않는 파일도 든다)에서
    주석 · 세 겹 따옴표 설명 글이 아닌 줄에
    ① 메인 호스트(`MAIN_URL` 에서 읽음) · 옛 주소가 글자로 든 줄 — `MAIN_URL = …` 정의 줄은 뺀다
    ② localhost · 127.0.0.1 이 든 줄 중 서버를 부르는 주소(urlopen · requests · `*_URL` · BASE)가 아닌 것
    을 「봐야 할 자리」 로 낸다. **글로 나가는지는 사람이 가른다** — 막지 않는다. 바깥 출처 원문 링크(DART · SEC)는 안 센다(우리 주소가 아니다).
    """
    host = _main_host()
    if not host:
        return "알림 글에 박힌 우리 주소", 0, ["holdings/server/dart.py 에서 MAIN_URL 을 못 읽었다 — 못 쟀다"], LOOK, (지시, "「옮긴 홈페이지룰로 통일해」 (2026-11-11)")
    ours = re.compile("|".join(re.escape(h) for h in (host, "thekjcstudio.com")), re.I)
    me = os.path.relpath(os.path.abspath(__file__), ROOT).replace("\\", "/")
    hits, n = [], 0
    for f in walk(".py"):
        if f == me:
            continue
        src = rd(os.path.join(ROOT, f))
        if not _SENDS.search(src):
            continue
        n += 1
        src = _DOCSTR.sub(lambda m: "\n" * m.group(0).count("\n"), src)   # 설명 글은 빼되 줄 번호는 그대로
        for i, line in enumerate(src.split("\n"), 1):
            t = line.strip()
            if not t or t.startswith("#") or re.match(r"MAIN_URL\s*=", t):
                continue
            code = t.split("  #")[0]
            if ours.search(code):
                hits.append("%s:%d — 우리 주소를 글자로: %s" % (f, i, code[:80]))
            elif re.search(r"(?:https?://)?(?:localhost|127\.0\.0\.1):(?:\d|%)", code) and not _CALLS.search(code):   # 포트가 붙은 주소 꼴만 — 소켓 · 서버 여는 줄 · 안내 낱말은 안 셈
                hits.append("%s:%d — localhost(글로 나가는지 볼 것): %s" % (f, i, code[:80]))
    return "알림 글에 박힌 우리 주소 (MAIN_URL 밖)", n, hits, LOOK, (지시, "「텔레그램에 … 옮긴 홈페이지룰로 통일해」 (2026-11-11) — 링크는 MAIN_URL + 경로로만")


OLD_PLACE = re.compile("메인서버|메인 폴더|메인 DB|서비스방")


def _unquoted(line):
    """「…」(겹쳐도) · 백틱 안을 뺀 글. 인용 · 절 참조 · 코드 이름은 옛 이름 그대로 둔다."""
    out, depth, tick = [], 0, False
    for ch in line:
        if ch == "`" and depth == 0:
            tick = not tick
            continue
        if not tick and ch == "「":
            depth += 1
            continue
        if not tick and ch == "」" and depth:
            depth -= 1
            continue
        if not tick and not depth:
            out.append(ch)
    return "".join(out)


def c_old_place_names():
    """자리 이름 — 메인 = 회사 페이지(8764) · 개발 서버 = 8765 (2026-11-03 지시) — 옛 이름이 남은 자리를 센다.
    범위는 룰 문서(CLAUDE.md 꼴) · 스킬 · 도구 글. 「…」 · 백틱 · 「>」 인용 줄은 뺀다. 「메인」 단독은 뜻이 둘이라 안 센다."""
    hits, n = [], 0
    me = os.path.relpath(os.path.abspath(__file__), ROOT).replace("\\", "/")
    for p in walk(".md", ".py"):
        name = os.path.basename(p)
        if p == me:
            continue
        if not (name == "CLAUDE.md" or p.startswith(".claude/skills/") or p.startswith(".claude/rules/") or (p.startswith("tools/") and p.endswith(".py"))):
            continue
        n += 1
        for i, line in enumerate(rd(os.path.join(ROOT, p)).split("\n"), 1):
            if line.lstrip().startswith(">"):
                continue
            m = OLD_PLACE.search(_unquoted(line))
            if m:
                hits.append("%s:%d — %s" % (p, i, m.group(0)))
    return "옛 자리 이름(메인서버 · 메인 폴더 · 메인 DB · 서비스방)", n, hits, LOOK, (지시, "「회사페이지를 메인이라 하고 기존의 메인은 개발이라 정정 하자」 (2026-11-03) — 인용 · 백틱 안은 그대로")


_D5 = "-" * 5   # 조각으로 적는다 — 이 파일 자신이 안 걸리게
_KEY_HEAD = re.compile(_D5 + r"BEGIN (?:(?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY|PGP PRIVATE KEY BLOCK)" + _D5)
_PPK = re.compile(r"(?m)^PuTTY-User-Key-File-\d+: ")                                    # PuTTY 열쇠 파일 첫 줄
_BCRYPT = re.compile(r"\$2[aby]\$\d\d\$[./A-Za-z0-9]{53}")                                # 비밀번호 해시 한 벌(60자) 전체만 — 낱말 언급은 안 걸린다
_BCRYPT_B64 = re.compile(r"JDJ[hi5]JD[A-Za-z0-9+/]{74,}={0,2}")                         # 옛 Caddy 꼴 — 그 해시를 base64 로 싼 것(80자)


# ── 늦게 여는 날 장 시각 (2026-11-24 룰 · 검사는 11-30 재권님 「응」) ──────────────
# 장 시각을 쓰는 파일은 **이름을 박지 않고 셈으로** 고른다 — 늦은 분 · 여는 시각 · 장 시각 표 · 단타 셈을 부르는 파일
_LATE_SCOPE = re.compile(r"\blate_min\b|\bopenAt\b|\bmarket_hours\b|\bimport dt30\b|\bfrom dt30\b|\bdt30\.")
# 장 시각 글자 — "0900" · "09:30" · '1030' · (9, 30). 프리장 · 애프터까지(07~20시)
_LATE_HM = re.compile(r"""["'](?:0[7-9]|1\d|20):?[0-5]\d["']|\(\s*(?:0?[7-9]|1\d|20)\s*,\s*[0-5]?\d\s*\)""")
# 검사가 읽는 주석 표시 — 이 목록 한 곳(code.md 「주석 · 설명」) · 걷지 않는다 · 새 주석 경위 셈에서도 뺀다
COMMENT_MARKS = ("늦게 여는 날 안 옮김", "빼냄", "서버가 주면 안 씀", "우리말 이름:")
_LATE_KEEP = COMMENT_MARKS[0]                  # 정해진 안 옮기는 시각 줄의 주석 — 따로 낸다
_LATE_OUT = ("tools/", ".claude/", ".githooks/", "debugging/", "launchd/", "kjcEngine/")   # 서버 · 화면 코드 밖
_HOURS_FILE = "holdings/server/market_hours.py"


def _added_lines():
    """커밋에 더해진 줄 — 장바구니(staged)가 있으면 그것, 없으면 마지막 커밋. → (어느 것, {경로: [(줄번호, 글)]}) · 못 읽으면 None."""
    for what, args in (("담은 것", ["diff", "--cached"]), ("마지막 커밋", ["show", "--format=", "HEAD"])):
        try:
            out = subprocess.run(["git", "-c", "core.quotepath=off", "-C", ROOT] + args + ["-U0", "--no-color", "--", "*.py", "*.js"],
                                 capture_output=True, text=True, check=True).stdout
        except Exception:
            return None
        if not out.strip():
            continue
        got, path, ln = {}, None, 0
        for line in out.split("\n"):
            if line.startswith("+++ "):
                path = line[6:] if line.startswith("+++ b/") else None
            elif line.startswith("@@"):
                m = re.search(r"\+(\d+)", line)
                ln = int(m.group(1)) if m else 0
            elif line.startswith("+") and path:
                got.setdefault(path, []).append((ln, line[1:]))
                ln += 1
        return what, got
    return "더해진 줄 없음", {}


def c_late_open_hours():
    """늦게 여는 날 — 장 시각을 쓰는 서버 · 화면 코드에 **새로 더해진** 장 시각 글자 · 장 시각 표 밖에서 여는 시각 값을 다시 적은 줄을 센다.
    이미 있는 줄은 안 센다(룰 5번 — 위반으로 읽지 않는다). 그 시각이 정말 장 시각인지(뉴스 · 거시 받는 시각도 같은 꼴)는 사람이 가른다 — 그래서 봐야 할 자리."""
    m = re.search(r"""REG_OPEN\s*,\s*REG_CLOSE\s*=\s*["'](\d{4})["']""", rd(os.path.join(ROOT, _HOURS_FILE)))
    if not m:
        raise RuntimeError("장 시각 표에서 여는 시각(REG_OPEN)을 못 읽음")
    reg = m.group(1)
    reg_re = re.compile(r"""\b[A-Za-z_][A-Za-z0-9_]*\s*=\s*["']%s:?%s["']""" % (reg[:2], reg[2:]))
    scope = set()
    for p in walk(".py", ".js"):
        if p.startswith(_LATE_OUT):
            continue
        if _LATE_SCOPE.search(rd(os.path.join(ROOT, p))):
            scope.add(p)
    ad = _added_lines()
    if ad is None:
        raise RuntimeError("git 으로 더해진 줄을 못 읽음")
    what, got = ad
    hits = []
    for p, rows in sorted(got.items()):
        if p.startswith(_LATE_OUT) or "/vendor/" in "/" + p or p == _HOURS_FILE:
            continue
        for ln, s in rows:
            t = s.strip()
            if t.startswith(("#", "//", "*", "/*")):
                continue
            keep = _LATE_KEEP in s
            if p in scope and _LATE_HM.search(s):
                hits.append("%s:%d — %s%s" % (p, ln, "(예외 주석 있음) " if keep else "", t[:100]))
            elif reg_re.search(s):
                hits.append("%s:%d — 여는 시각을 장 시각 표 밖에서 다시 적음 — %s" % (p, ln, t[:100]))
    return ("늦게 여는 날 — 새로 박은 장 시각(%s)" % what, len(scope), hits, LOOK,
            (지시, "「장 시각으로 셈하는 코드는 늦게 여는 날 그만큼 옮긴다 — 늦은 분은 서버 한 곳」 (2026-11-24) — 「보통 날 시각」 상수로 두고 늦은 분을 더한다"))


def c_secret_in_repo():
    """저장소(공개 GitHub)에 개인 열쇠 · 비밀번호 해시가 들어왔나 (2026-11-04 「thekjc.co.kr 앞문 서버」 룰).

    룰이 「GitHub 에는 설정만」 이다 — 서버 설정 사본(`tools/thekjc-front/server/`)을 고치다 해시 한 줄이 따라 들어오는 날을
    막는다(홈페이지_정리 검토). 범위는 추적 파일 전부 — 폴더를 박지 않고 SKIP 도 안 뺀다(vendor 안 열쇠도 공개된다).
    **작업 폴더가 아니라 장바구니(인덱스) 내용을 읽는다** — 커밋에 들어가는 것은 그것이다. 작업 파일만 보면 담은 뒤 지운 열쇠가
    지나가고, 남이 안 담은 파일 때문에 내 커밋이 막힌다(2026-11-04 qa 시뮬).
    """
    name = "저장소에 개인 열쇠 · 비밀번호 해시"
    try:
        out = subprocess.run(["git", "ls-files", "-s", "-z"], capture_output=True, cwd=ROOT).stdout
    except Exception:
        return name, 0, [], BAD, (지시, "git ls-files 를 못 돌렸다")
    ents = []
    for e in out.split(b"\0"):
        if not e:
            continue
        head, rel = e.split(b"\t", 1)
        mode, sha = head.split()[:2]
        if mode == b"160000":   # 하위 저장소
            continue
        ents.append((sha.decode(), rel.decode("utf-8", "replace")))
    if not ents:
        return name, 0, [], BAD, (지시, "장바구니가 비었다 — 못 쟀다")
    try:
        r = subprocess.run(["git", "cat-file", "--batch"], input="".join(s + "\n" for s, _ in ents).encode(),
                           capture_output=True, cwd=ROOT).stdout
    except Exception:
        return name, 0, [], BAD, (지시, "git cat-file 을 못 돌렸다")
    hits, n, pos = [], 0, 0
    for sha, rel in ents:
        nl = r.index(b"\n", pos)
        size = int(r[pos:nl].split()[2])
        raw = r[nl + 1: nl + 1 + size]
        pos = nl + 1 + size + 1
        if size > 2_000_000:
            continue
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            s = raw.decode("utf-16", "replace")
        elif b"\0" in raw[:4096]:
            continue
        else:
            s = raw.decode("utf-8", "replace")
        n += 1
        if _KEY_HEAD.search(s) or _PPK.search(s):
            hits.append("%s — 개인 열쇠" % rel)
        if _BCRYPT.search(s) or _BCRYPT_B64.search(s):
            hits.append("%s — 비밀번호 해시(bcrypt)" % rel)
    return name, n, hits, BAD, (지시, "2026-11-04 재권님 「깃허브에서 백업」 — 설정만 · 열쇠 · 비밀번호는 두지 않는다(공개 저장소)")


def c_rule_sentences():
    """룰 문서 문장 대조 — 담은 것(없으면 마지막 커밋)이 고친 룰 문서마다 꼴 고침인가 뜻 고침 후보인가.
    셈은 tools/rule-sentences.py 한 곳(커밋 전 훅도 같은 도구) — 여기서는 그 결과를 「봐야 할 자리」 로 옮긴다.
    뜻 고침은 「응」 받은 문안이 있으면 맞는 것이라 위반이 아니다 — 꼴 고침이라 적은 커밋인데 걸리면 그것을 본다."""
    rel = "tools/rule-sentences.py"
    staged = subprocess.run(["git", "-C", ROOT, "diff", "--cached", "--name-only"], capture_output=True, text=True).stdout.strip()
    args = [sys.executable, os.path.join(ROOT, rel)] + ([] if staged else ["HEAD"])
    r = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
    if r.returncode == 2:
        raise RuntimeError("문장 대조 못 잼 — " + (r.stdout.strip() or r.stderr.strip())[:80])
    n = len(subprocess.run(["git", "-C", ROOT, "ls-files", "*CLAUDE.md", "*SKILL.md", ".claude/rules/*.md"],
                           capture_output=True, text=True).stdout.split())
    hits = [l[len("문장 대조 — "):] for l in r.stdout.splitlines() if "뜻 고침 후보" in l]
    return ("룰 문서 문장 대조(%s)" % ("담은 것" if staged else "마지막 커밋"), n, hits, LOOK,
            (지시, "「룰 문서에 들어간 글은 「응」 하신 문안과 대 본다」 3번 (2026-12-08) — 꼴 고침은 낱말이 안 바뀌어야 한다"))


_CORE = re.compile(r"<!-- 핵심 줄: (\S+) ")
def c_core_copy():
    """루트 핵심 줄 두 자리 대조 (2026-12-08 · 보고 글 꼴 되돌림) — 루트 CLAUDE.md 의 `<!-- 핵심 줄: <파일> -->` … `<!-- /핵심 줄 -->` 사이 줄은
    그 파일에 글자 그대로 있어야 한다. 못 합치는 복제라 대조 도구를 함께 둔다(「같은 값은 한 곳에만 둔다」) — 한쪽만 고치면 막는다.
    구조 맞추기(핵심 줄은 루트 · 상세는 참고)에서 한 자리로 정리될 때까지의 임시 꼴이다."""
    hits, n, src, body = [], 0, None, []
    for i, l in enumerate(rd(os.path.join(ROOT, "CLAUDE.md")).splitlines(), 1):
        m = _CORE.match(l)
        if m:
            if src:
                hits.append("CLAUDE.md:%d 핵심 줄 덩어리가 안 닫힌 채 새 덩어리가 열림 — 닫는 표지를 고치십시오" % i)
            src, body, opened = m.group(1), [], i
            continue
        if l.startswith("<!-- /핵심 줄"):
            if not src:
                hits.append("CLAUDE.md:%d 여는 표지 없이 닫는 표지만 있음 — 여는 표지를 고치십시오" % i)
                continue
            n += 1
            ref = rd(os.path.join(ROOT, src)) if src else ""
            if not ref:
                hits.append("CLAUDE.md:%d 핵심 줄 원본 %s 를 못 읽음" % (i, src))
            else:
                have = set(ref.splitlines())
                hits += ["CLAUDE.md:%d 이 줄이 %s 에 없다 — 두 자리를 같이 고치십시오: %s" % (j, src, s[:40]) for j, s in body if s.strip() and s not in have]
            src = None
            continue
        if src:
            body.append((i, l))
    if src:
        hits.append("CLAUDE.md:%d 핵심 줄 덩어리가 끝까지 안 닫힘 — 닫는 표지를 고치십시오" % opened)
    return "루트 핵심 줄이 원본과 갈림", n, hits, BAD, (지시, "「뜻이 바뀌지않게 잘 검토해서 수정해서 올린다」 (2026-12-08) · 두 세션 검토 — 복제는 대조 도구와 함께")


_BROAD_PY = re.compile(r"^\s*except\s*(?:\(?[^:]*\b(?:Exception|BaseException)\b[^:]*)?:")
_HANDLED = re.compile(r"\b(?:raise|log|logger|logging|print|note|warn|console\.(?:error|warn|log))\b")
_EMPTY_JS = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*(?:/\*.*?\*/\s*)?\}")
_FUNC_LIMIT = 40                                   # 굳은 한도 아님 — 「총칙 — 코딩 기본」 ⑤ · 구글 파이썬 3.18


def c_broad_except():
    """넓은 예외 삼킴 — 커밋에 **새로 더해진** 줄의 파이썬 `except:` · `except Exception` · 자바스크립트 빈 `catch {}` 를 낸다(봐야 할 자리).
    있는 줄은 안 센다(「이미 있는 자리는 위반으로 읽지 않고 목록으로」). 기록을 남기거나 다시 던지는지는 사람이 본다 — 그래서 막지 않는다."""
    ad = _added_lines()
    if ad is None:
        raise RuntimeError("git 으로 더해진 줄을 못 읽음")
    what, got = ad
    hits, n = [], sum(1 for _ in walk(".py", ".js"))          # 대상은 룰이 걸리는 파일 수 — 더해진 줄이 없는 커밋도 「0 · 못 쟀다」 가 아니게(늦게 여는 날 갈래와 같은 꼴)
    for p, rows in sorted(got.items()):
        if "/vendor/" in "/" + p:
            continue
        cur = None
        for ln, t in rows:
            if (p.endswith(".py") and _BROAD_PY.search(t)) or (p.endswith(".js") and _EMPTY_JS.search(t)):
                if cur is None:
                    cur = rd(os.path.join(ROOT, p)).split("\n") if os.path.isfile(os.path.join(ROOT, p)) else []
                nxt = " ".join(cur[ln:ln + 2]) if p.endswith(".py") else ""
                tag = ("(다음 줄에 기록 · 다시 던짐) " if _HANDLED.search(nxt)
                       else "(저장소 감쌈) " if re.search(r"localStorage|sessionStorage", t) else "")   # 브라우저 저장소는 try/catch 로 감싸라는 자리(qa 시뮬 12-08)
                hits.append("%s:%d — %s%s" % (p, ln, tag, t.strip()[:100]))
    return ("넓은 예외 삼킴 — 새 줄(%s)" % what, n, hits, LOOK,
            (지시, "「총칙 — 코딩 기본」 ④ (2026-12-04 「응 해줘」) — 잡으면 기록하거나 다시 던진다 · 새로 더한 줄만"))


# 주석 안 경위 꼴 — 날짜 · 잰 시각 · 말씀(재권님) — 괄호 인용만으로는 안 센다(화면 글 · 단추 이름이 많다) ·
# 맨 시각은 끝자리 x 꼴이거나 뒤에 잼 · ) 가 붙을 때만(장 시각 · 일정 설명은 빼려고 — qa 재생 532 커밋)
_HIST = re.compile(r"\b20\d\d-\d\d|\b\d{1,2}-\d{2}\b(?=\s*[·)\s「])|\b[0-2]?\d:[0-5]x\b|\b[0-2]?\d:[0-5]\d(?=\s*(?:잼|\)))|재권님")


def _comment_part(path, t):
    """줄에서 주석 부분 — 파이썬 # · 자바스크립트 // · /* * 줄. 못 가르면 빈 글(주소의 // · 글 안 # 은 앞 칸이 빈칸일 때만 주석으로)."""
    s = t.strip()
    if s.startswith(("#", "//", "*", "/*")):
        return s
    m = re.search(r"\s#\s" if path.endswith(".py") else r"\s//\s", t)
    return t[m.start():].strip() if m else ""


def c_comment_history():
    """새 주석 경위 — 커밋에 **새로 더해진** 주석 줄에 날짜 · 시각 · 「재권님」 · 「 」 인용이 들면 낸다(봐야 할 자리 · 막지 않음).
    경위는 커밋 메시지 · 카드로 — 「주석 · 설명」(.claude/rules/code.md · 2026-12-08 재권님 「가」 → 「응」). 검사가 읽는 표시(COMMENT_MARKS)가 든 줄은 뺀다.
    있는 주석은 안 센다 — 다음에 손댈 때 그 레인이 걷는다."""
    ad = _added_lines()
    if ad is None:
        raise RuntimeError("git 으로 더해진 줄을 못 읽음")
    what, got = ad
    hits, n = [], sum(1 for _ in walk(".py", ".js"))
    for p, rows in sorted(got.items()):
        if "/vendor/" in "/" + p:
            continue
        for ln, t in rows:
            c = _comment_part(p, t)
            if c and _HIST.search(c) and not any(m in c for m in COMMENT_MARKS):
                hits.append("%s:%d — %s" % (p, ln, c[:100]))
    return ("새 주석 경위 — 날짜 · 시각 · 말씀 인용(%s)" % what, n, hits, LOOK,
            (지시, "「주석 · 설명」 (.claude/rules/code.md · 2026-12-08) — 주석에는 「왜」 만 · 경위는 커밋 메시지 · 카드로"))


def _func_len(lines, i, py):
    """i 번째 줄(0부터)에서 시작하는 함수의 줄 수 — 파이썬은 들여쓰기 · 자바스크립트는 중괄호 짝. 못 세면 None."""
    if py:
        ind = len(lines[i]) - len(lines[i].lstrip())
        j, inq = i + 1, False
        while j < len(lines):
            l = lines[j]
            q = l.count('"""') + l.count("\'\'\'")
            if not inq and l.strip() and (len(l) - len(l.lstrip())) <= ind and not l.lstrip().startswith((")", "]", "}")):
                break
            if q % 2:
                inq = not inq                         # 열 0 에서 시작하는 여러 줄 글 안은 함수 끝으로 안 본다(qa 시뮬 12-08)
            j += 1
        while j - 1 > i and not lines[j - 1].strip():
            j -= 1
        return j - i
    depth, seen = 0, False
    for j in range(i, len(lines)):
        for ch in lines[j]:
            if ch == "{":
                depth += 1; seen = True
            elif ch == "}":
                depth -= 1
        if seen and depth <= 0:
            return j - i + 1
    return None


_DEF_PY = re.compile(r"^\s*(?:async\s+)?def\s+\w+")
_DEF_JS = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\b|^\s*(?:const|let|var)\s+\w+\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>\s*\{)")


def _old_names(p, rev):
    """그 커밋의 부모(rev)에 있던 그 파일의 함수 이름들 — 머리만 고친 옛 함수를 가르려고(qa 시뮬 12-08). 못 읽으면 빈 집합."""
    try:
        src = subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (rev, p)], capture_output=True, text=True).stdout
    except Exception:
        return set()
    return {a or b for a, b in re.findall(r"(?:def|function)\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=", src)}


def c_long_new_func():
    """새 함수 40줄 넘음 — 커밋에 **새로 더해진** 함수 머리 줄(def · function · 화살표 함수)의 함수가 지금 파일에서 몇 줄인지 센다(봐야 할 자리 · 굳은 한도 아님)."""
    ad = _added_lines()
    if ad is None:
        raise RuntimeError("git 으로 더해진 줄을 못 읽음")
    what, got = ad
    hits, n = [], sum(1 for _ in walk(".py", ".js"))
    for p, rows in sorted(got.items()):
        if "/vendor/" in "/" + p or not os.path.isfile(os.path.join(ROOT, p)):
            continue
        py = p.endswith(".py")
        heads = [(ln, t) for ln, t in rows if (_DEF_PY if py else _DEF_JS).search(t)]
        if not heads:
            continue
        lines = rd(os.path.join(ROOT, p)).split("\n")
        old = _old_names(p, "HEAD" if what == "담은 것" else "HEAD~1")
        for ln, t in heads:
            k = _func_len(lines, ln - 1, py) if 0 < ln <= len(lines) else None
            if k is None:
                hits.append("%s:%d — 줄 수 못 셈 — %s" % (p, ln, t.strip()[:60]))
            elif k > _FUNC_LIMIT:
                m = re.search(r"(?:def|function)\s+(\w+)|(?:const|let|var)\s+(\w+)", t)
                name = m and (m.group(1) or m.group(2))
                tag = "(옛 함수 · 머리만 고침) " if name and name in old else ""
                hits.append("%s:%d — %s%d줄 — %s" % (p, ln, tag, k, t.strip()[:60]))
    return ("새 함수 %d줄 넘음(%s)" % (_FUNC_LIMIT, what), n, hits, LOOK,
            (지시, "「총칙 — 코딩 기본」 ⑤ (2026-12-04 「응 해줘」) — 굳은 한도 아님 · 쪼갤 수 있나 본다"))


CHECKS = [c_bat_nonascii, c_py_encoding, c_send_error_korean,
          c_scrollbar, c_common_css_link, c_bat_timeout, c_modal_links, c_hook_exec, c_nav_gutter, c_shared_css, c_main_guard, c_rule_sync, c_rule_text, c_main_ok_log, c_doc_head, c_root_moved, c_screen_timers,
          c_glossary, c_glossary_copy, c_same_source, c_alert_links, c_old_place_names, c_secret_in_repo, c_late_open_hours, c_rule_sentences, c_core_copy, c_broad_except, c_long_new_func, c_comment_history, c_pillar_lines]


def main():
    if "--shared" in sys.argv:
        # 훅용 — 「대상<TAB>거는 파일」 한 줄씩. pre-commit 이 같은 셈을 쓰게 한다 (셈은 한 곳에).
        by, _ = shared_files()
        for t, v in sorted(by.items()):
            for f in v:
                print("%s\t%s" % (t, f))
        return 0
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    print("룰 검사 — 「아직 검사가 없는 룰」(.claude/rules/rule-docs.md) 을 한 번에 센다")
    print("=" * 66)

    bad_total, look_total, unmeasured = 0, 0, []

    for fn in CHECKS:
        try:
            name, n, hits, kind, (근거종류, 근거글) = fn()
        except Exception as e:
            print("  ??  %-42s **못 쟀습니다** (%s)" % (fn.__name__, e))
            unmeasured.append(fn.__name__)
            continue

        if n == 0:
            # 셀 것이 없었다. 「없다」 가 아니라 「안 봤다」 다.
            print("  ??  %-42s **대상 0개 — 못 쟀습니다**" % name)
            unmeasured.append(name)
            continue

        if not hits:
            print("  OK  %-42s 0   (대상 %d)  [%s]" % (name, n, 근거종류))
            continue

        mark = "!!" if kind == BAD else "-> "
        tail = "" if kind == BAD else "   <- 위반인지는 봐야 압니다"
        print("  %s  %-42s %-3d (대상 %d)  [%s]%s"
              % (mark, name, len(hits), n, 근거종류, tail))
        print("        근거: " + 근거글)
        for h in (hits if verbose else hits[:4]):
            print("        " + h)
        if not verbose and len(hits) > 4:
            print("        … 그 밖 %d개 (--verbose 로 전부)" % (len(hits) - 4))

        if kind == BAD:
            bad_total += len(hits)
        else:
            look_total += len(hits)

    print("=" * 66)
    print("  위반 %d · 봐야 할 자리 %d · 못 잰 검사 %d"
          % (bad_total, look_total, len(unmeasured)))

    if look_total:
        print()
        print("  「봐야 할 자리」 는 위반이 아닐 수 있습니다. 고치기 전에 재십시오 —")
        print("  「자세히」·「더보기」 는 JS 가 가로채는 길이 따로 있습니다.")
        print("      grep -rn preventDefault holdings/js/ --include=*.js | grep -v vendor")

    if unmeasured:
        print()
        print("  **못 잰 검사가 있습니다.** 「0」 이 아니라 「안 봤다」 입니다:")
        for u in unmeasured:
            print("      " + u)

    # 위반이 먼저다 — 다른 검사 하나가 「못 쟀다」 라고 잰 위반까지 통과(2)가 되면 안 된다(2026-11-04 qa — 열쇠가 나갈 뻔한 자리)
    if bad_total:
        return 1
    return 2 if unmeasured else 0


if __name__ == "__main__":
    sys.exit(main())
