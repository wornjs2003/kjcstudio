# -*- coding: utf-8 -*-
# 우리말 이름: 린터 검사 — 룰 문서 「총칙 — 코딩 기본」 ① 이 이 이름으로 부른다
"""커밋에 더해진 줄만 린터로 본다 — 「틀리는 것만」 · 꼴 규칙은 안 켠다 · 봐야 할 자리(막지 않음).

재권님 「린터설치하자」(2026-12-08 09:2x) · 「총칙 — 코딩 기본」 아직 안 하는 것 ① · 토론 · 개념정의 정의(12-07).
  파이썬      ruff  F821(정의 안 된 이름) · F823(할당 전 지역 이름) · F401(안 쓰는 import) · F811(다시 정의 · 안 쓴 채) · F841(안 쓰는 지역 변수)
  자바스크립트 eslint no-undef(정의 안 된 이름) · no-unused-vars(script 파일은 함수 안만 — 맨 바깥 이름은 다른 <script> 가 쓴다 · 모듈 파일은 맨 바깥도 — 정말 안 쓰인다) · no-dupe-keys
더해진 줄만 낸다 — 있는 줄은 위반으로 읽지 않는다(「이미 있는 자리는 위반으로 읽지 않고 목록으로」).

자바스크립트 화면 파일은 여러 <script> 가 전역 이름을 함께 쓴다 — 그래서 no-undef 는 저장소 다른 .js 의 맨 바깥 선언 ·
브라우저 기본 이름(BROWSER) 에 있으면 안 낸다. 그래도 헛걸림이 있을 수 있어 「봐야 할 자리」 다.

쓰는 법
    python3 tools/lint-added.py              담은 것(장바구니) — 커밋 전 훅이 부른다
    python3 tools/lint-added.py <커밋>        그 커밋이 더한 줄
    python3 tools/lint-added.py --work <파일…>  고치는 중인 파일 — HEAD 와 작업 트리 사이에 더해진 줄(저장 직후 훅이 부른다 · 하네스 ③)
잰 것(12-08 09:4x · 12-01 뒤 .py · .js 커밋 137 재생) — 걸림 5 · 그중 진짜 1(kis_proxy 정의 안 된 이름 — 뒤에 고쳐짐) · 헛걸림 넷(맨 바깥 이름 · addEventListener)은 고침 · 그날 check-layout ping 버그(18dab95)도 잡음
qa 시뮬(12-08 09:37) — 꾸민 경우 14 다 맞음 · 11-20~12-01 커밋 1297 재생 걸림 19 다 진짜(단타 판 화면 정의 안 된 이름 — 지금 코드는 고쳐져 있음) · 커밋 하나 0.2초 안팎
못 본다 — .html 안 <script> · window. 없이 쓴 바깥 전역(지금 0) · node 로 도는 셈 파일의 require · process(그 파일이 생기면 node 환경을 따로)
종료  0 걸린 것 없음 · 1 봐야 할 자리 있음(막지 않는 쪽이 정한다) · 2 못 잼(린터 없음 · git 못 읽음)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PY_RULES = "F821,F823,F401,F811,F841"
JS_RULES = {"no-undef": "error", "no-unused-vars": ["error", {"vars": "local", "args": "none", "caughtErrors": "none"}], "no-dupe-keys": "error"}
SKIP = re.compile(r"(^|/)(vendor|node_modules|kjcEngine)/|\.min\.js$")
BROWSER = set("""window document navigator location history screen localStorage sessionStorage fetch console alert confirm prompt
setTimeout clearTimeout setInterval clearInterval requestAnimationFrame cancelAnimationFrame requestIdleCallback cancelIdleCallback
getComputedStyle matchMedia getSelection open close print scrollTo scrollBy innerWidth innerHeight outerWidth outerHeight
devicePixelRatio scrollX scrollY pageXOffset pageYOffset self top parent frames opener origin performance crypto indexedDB caches
HTMLElement HTMLCanvasElement HTMLInputElement HTMLSelectElement HTMLTextAreaElement HTMLButtonElement HTMLImageElement HTMLIFrameElement
HTMLAnchorElement HTMLDivElement HTMLTableElement HTMLTemplateElement Element Node NodeList NodeFilter Text Comment DocumentFragment
SVGElement SVGSVGElement Event CustomEvent KeyboardEvent MouseEvent PointerEvent WheelEvent TouchEvent FocusEvent InputEvent
UIEvent DragEvent ClipboardEvent MessageEvent ErrorEvent PopStateEvent HashChangeEvent StorageEvent EventTarget EventSource WebSocket
ResizeObserver MutationObserver IntersectionObserver PerformanceObserver AbortController AbortSignal FormData Blob File FileReader
Image Audio Option DOMParser XMLSerializer XMLHttpRequest Headers Request Response ReadableStream TextEncoder TextDecoder
URL URLSearchParams Worker SharedWorker BroadcastChannel MessageChannel Notification CanvasRenderingContext2D Path2D OffscreenCanvas
ImageData DOMRect DOMMatrix Range Selection CSS CSSStyleSheet structuredClone queueMicrotask atob btoa createImageBitmap
customElements visualViewport isSecureContext name status addEventListener removeEventListener dispatchEvent""".split())


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace")


WORK = "--work"      # 고치는 중인 파일 — HEAD 와 작업 트리를 견줌(저장 직후 훅 · 하네스 ③)


def added_lines(rev, only=None):
    """{파일: {더해진 줄 번호}} · 못 읽으면 None. only — 그 파일만(작업 트리 견줌 때)."""
    if rev == WORK:
        args = ["diff", "-U0", "--no-color", "HEAD"]
    else:
        args = ["diff", "--cached", "-U0", "--no-color"] if rev is None else ["diff", "-U0", "--no-color", rev + "~1", rev]
    r = git(*args, "--", *(only or ["*.py", "*.js", "*.mjs"]))
    if r.returncode != 0:
        return None
    out, cur = {}, None
    for l in r.stdout.splitlines():
        if l.startswith("+++ "):
            p = l[4:]
            cur = p[2:] if p.startswith("b/") else None
            if cur and SKIP.search(cur):
                cur = None
        elif l.startswith("@@") and cur:
            m = re.search(r"\+(\d+)(?:,(\d+))?", l)
            n0, k = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(cur, set()).update(range(n0, n0 + k))
    if rev == WORK:
        for f in only or []:                       # 아직 안 담긴 새 파일은 diff 에 안 나온다 — 줄 전부를 더해진 줄로
            if (f not in out and git("ls-files", "--error-unmatch", f).returncode != 0 and os.path.isfile(f)
                    and git("check-ignore", "-q", f).returncode != 0):   # 무시 폴더(temp/ 등) 시안 · 일회 셈은 안 센다(qa 시뮬 12-08 덧 ①)
                with open(f, encoding="utf-8", errors="replace") as fh:
                    out[f] = set(range(1, sum(1 for _ in fh) + 1))
    return {f: s for f, s in out.items() if s}


def content(rev, f):
    if rev == WORK:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return None
    r = git("show", (":" if rev is None else rev + ":") + f)
    return r.stdout if r.returncode == 0 else None


def repo_globals():
    """저장소 .js 맨 바깥에서 선언한 이름 — 다른 <script> 가 함께 쓴다."""
    r = git("grep", "-hoE", r"^(async +)?(function\*? +[A-Za-z_$][\w$]*|(const|let|var|class) +[A-Za-z_$][\w$]*)", "--", "*.js")
    names = set()
    for l in r.stdout.splitlines():
        names.add(l.split()[-1])
    r = git("grep", "-hoE", r"window\.[A-Za-z_$][\w$]* *=", "--", "*.js")
    for l in r.stdout.splitlines():
        names.add(l[7:].split("=")[0].strip())
    return names


def run_ruff(files, tmp):
    r = subprocess.run(["ruff", "check", "--isolated", "--no-cache", "--select", PY_RULES, "--output-format", "json", *files],
                       capture_output=True, text=True, cwd=tmp)
    try:
        return [(os.path.relpath(x["filename"], tmp), x["location"]["row"], x["code"], x["message"]) for x in json.loads(r.stdout or "[]")]
    except ValueError:
        return None


def run_eslint(files, tmp):
    cfg = os.path.join(tmp, "eslint.config.mjs")
    mods = [f for f in files if re.search(r"^\s*(import|export)\b", open(os.path.join(tmp, f), encoding="utf-8", errors="replace").read(), re.M)]
    with open(cfg, "w", encoding="utf-8") as fh:
        fh.write("export default [\n"
                 "  {files:['**/*.js','**/*.mjs'], languageOptions:{ecmaVersion:'latest', sourceType:'script'}, rules:%s},\n"
                 "  {files:%s, languageOptions:{sourceType:'module'}},\n];\n" % (json.dumps(JS_RULES), json.dumps(mods or ["__없음__"])))
    r = subprocess.run(["eslint", "--config", cfg, "--format", "json", "--no-warn-ignored", *files], capture_output=True, text=True, cwd=tmp)
    try:
        res = json.loads(r.stdout or "[]")
    except ValueError:
        return None
    out = []
    for f in res:
        for m in f.get("messages", []):
            if m.get("ruleId"):
                out.append((os.path.relpath(f["filePath"], tmp), m.get("line", 0), m["ruleId"], m.get("message", "")))
    return out


def main(argv):
    rev = argv[1] if len(argv) > 1 else None
    only = [os.path.relpath(os.path.abspath(x), git("rev-parse", "--show-toplevel").stdout.strip()) for x in argv[2:]] if rev == WORK else None
    if only is not None:
        os.chdir(git("rev-parse", "--show-toplevel").stdout.strip())
        only = [f for f in only if f.endswith((".py", ".js", ".mjs"))]
        if not only:
            print("린터 검사 — 대상 없음(.py · .js 아님)")
            return 0
    add = added_lines(rev, only)
    if add is None:
        print("린터 검사 — 못 잼(git diff 못 읽음)")
        return 2
    if not add:
        print("린터 검사 — 대상 없음(더해진 .py · .js 0)")   # 「대상 0개」 를 말없이 0 으로 내지 않는다(창구 12-08)
        return 0
    py = [f for f in add if f.endswith(".py")]
    js = [f for f in add if f.endswith((".js", ".mjs"))]
    miss = [n for n, fs in (("ruff", py), ("eslint", js)) if fs and not shutil.which(n)]
    hits, cant = [], []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)          # 맥은 /var → /private/var — 린터가 낸 경로와 맞추려고
        for f in py + js:
            c = content(rev, f)
            if c is None:
                cant.append(f)
                continue
            d = os.path.join(tmp, os.path.dirname(f))
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(tmp, f), "w", encoding="utf-8") as fh:
                fh.write(c)
        okpy = [f for f in py if f not in cant]
        okjs = [f for f in js if f not in cant]
        if okpy and "ruff" not in miss:
            r = run_ruff(okpy, tmp)
            if r is None:
                cant.append("ruff 결과 못 읽음")
            else:
                hits += r
        if okjs and "eslint" not in miss:
            r = run_eslint(okjs, tmp)
            if r is None:
                cant.append("eslint 결과 못 읽음")
            else:
                known = None
                for h in r:
                    if h[2] == "no-undef":
                        known = known if known is not None else repo_globals() | BROWSER
                        m = re.search(r"'([^']+)'", h[3])
                        if m and m.group(1) in known:
                            continue
                    hits.append(h)
    hits = [h for h in hits if h[1] in add.get(h[0], ())]
    if miss:
        print("린터 검사 — 못 잼: %s 이(가) 없습니다(파일 %d)" % (" · ".join(miss), len(py if "ruff" in miss else []) + len(js if "eslint" in miss else [])))
    for c in cant:
        print("린터 검사 — 못 읽음: " + c)
    if hits:
        print("린터 검사 — 봐야 할 자리 %d(더해진 줄만 · 대상 파일 %d · 막지 않음)" % (len(hits), len(add)))
        for f, n, code, msg in sorted(hits):
            print("  %s:%d  %s  %s" % (f, n, code, msg))
        return 1
    if miss or cant:
        return 2
    print("린터 검사 — 걸림 0 · 대상 파일 %d" % len(add))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
