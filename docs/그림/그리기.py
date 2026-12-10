"""절차 그림 그리기 — 배치와 색 데이터(<이름>.json)를 틀(<이름>-틀.html)에 넣어 누르는 판 · 데스크탑 · 모바일 · 두 폭 보기를 낸다.
잰 칸: 못 쟀다 — 절차도라 견줄 화면 칸 없음 · 그림은 찍어서 다 열어 봄
값 출처: 이 폴더 <이름>.json · <이름>-틀.html · 칸 겉 글의 원천은 룰(.claude/그림/<이름>.글.json · tools/rule-picture.py --build) — 「룰을 그린 그림은 룰이 원천」
쓰는 법: python3 docs/그림/그리기.py <이름> [--again] [--port N]
  → temp/그림-<이름>.html(누르는 판) · -데스크탑1·2.png · -모바일1..K.png · -모바일.html · -두폭.html(드릴 주소)
  같은 이름 판이 이미 있으면 멈춘다(덮어쓰지 않음 · 고칠 일이면 --again)
  대조 — python3 tools/rule-picture.py docs/그림/<이름>.json --show
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.parse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "temp")   # 누르는 판 · 찍은 그림은 저장소 밖 — 그 자리 포트가 낸다
PORT_DEFAULT = 8770   # 디자인팀(개발3) 자리 — 다른 자리면 --port
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PHONE_H = 844
PHONE_W = 390
MERGE_H = 120      # 이보다 짧은 꼬리는 앞 장에 붙인다(한 줄 높이 넉넉히) — 바퀴 도구와 같은 값
PHONE_SCALE = 3    # shot.py --phone 이 찍는 배율
WIDE_H = 1120      # 넓은 폭 판 한 장 높이 — 틀의 svg viewBox 높이와 같은 값(30-4 틀)
PROFILE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "kjc-dev3-sg-chprof")   # 높이 재는 헤드리스 크롬 프로필(잠깐 쓰고 버림)


PROBE = ('<!doctype html><meta charset="utf-8"><!-- 잰 칸: 못 쟀다 — 모바일 폭(390)에서 판 높이를 재는 틀 · 값 출처: 그 판이 그린 그림의 세로 크기 -->'
         '<iframe id="f" style="width:390px;height:844px"></iframe><pre id="out">기다림</pre><script>'
         'const f = document.getElementById("f"); f.src = new URLSearchParams(location.search).get("src");'
         'f.onload = () => setTimeout(() => { const s = f.contentDocument.getElementById("s"), vb = (s.getAttribute("viewBox") || "").split(" ");'
         'document.getElementById("out").textContent = Math.round(+vb[3] || 0) + " (viewBox " + vb.join(" ") + ")"; }, 2000);</script>')


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def first_line(r):
    return r.stdout.strip().splitlines()[0] if r.stdout.strip() else r.stderr.strip()


def main():
    nn = sys.argv[1]   # 그림 이름(절차 등) — <이름>.json · <이름>-틀.html
    again = "--again" in sys.argv
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else PORT_DEFAULT
    base = os.path.join(OUT, "그림-%s" % nn)
    if os.path.exists(base + ".html") and not again:
        print("✗ 그림 %s 판이 이미 있습니다 — 덮어쓰지 않습니다(고칠 일이면 --again)" % nn)
        sys.exit(2)
    data = json.load(open(os.path.join(HERE, nn + ".json"), encoding="utf-8"))
    sg = "sg" in data   # 30-4 틀 안에 얹은 판(틀 위 · 아래 묶음 두 장)
    wheel_py = os.path.join(OUT, "개발3-디자인절차-바퀴.py")
    base30_json = os.path.join(OUT, "개발3-디자인절차-바퀴30-4.json")
    if sg and os.path.exists(wheel_py) and os.path.exists(base30_json):   # 바퀴 셈이 있는 자리에서만 다시 셈 · 없으면 데이터에 든 값
        spec = importlib.util.spec_from_file_location("wheel", wheel_py)
        wheel = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wheel)
        base30 = json.load(open(base30_json, encoding="utf-8"))
        cmp = json.loads(json.dumps(data))   # 견주기만 — 프로젝트 꼬리표(줄 넷째 칸)는 바퀴 셈이 모름
        for st in cmp["steps"]:
            st["items"] = [it[:3] for it in st["items"]]
        data["roundDiff"] = wheel.diff(base30, cmp)
    page = open(os.path.join(HERE, nn + "-틀.html"), encoding="utf-8").read()
    if data.get("ruleFingerprint"):   # 룰에서 뽑은 그림 글 지문 — 대조 도구가 낡음을 가림
        page = page.replace("<title>", '<meta name="kjc-rule-fingerprint" content="%s"><title>' % data["ruleFingerprint"], 1)
    open(base + ".html", "w", encoding="utf-8").write(page.replace("__DATA__", json.dumps(data, ensure_ascii=False)))
    name = os.path.basename(base)
    url = "http://localhost:%d/temp/%s.html" % (port, urllib.parse.quote(name))
    if sg:   # 02 부터 — 틀(위)과 아래 묶음을 화면 한 장씩(끝까지 찍기는 아래를 비워 냄 · 12-10 잼)
        for i, yy in enumerate((0, WIDE_H)):
            print(first_line(run(["python3", "tools/shot.py", url + "?y=%d" % yy, "temp/%s-데스크탑%d.png" % (name, i + 1)])))
    else:
        print(first_line(run(["python3", "tools/shot.py", url, "temp/%s-데스크탑.png" % name])))
    # 모바일 — 판 높이를 재서 화면 높이씩 다 찍는다
    probe_file = os.path.join(OUT, "그림-높이.html")
    if not os.path.exists(probe_file):
        open(probe_file, "w", encoding="utf-8").write(PROBE)
    probe = "http://localhost:%d/temp/그림-높이.html?src=%s" % (port, urllib.parse.quote("/temp/%s.html" % name))
    dom = run([CHROME, "--headless=new", "--disable-gpu", "--user-data-dir=" + PROFILE, "--virtual-time-budget=10000", "--dump-dom", probe]).stdout
    m = re.search(r'<pre id="out">(\d+)', dom)
    h = int(m.group(1)) if m else 0
    if not h:
        print("✗ 모바일 판 높이를 못 쟀습니다 — 모바일 그림은 안 찍었습니다")
        sys.exit(2)
    k = -(-h // PHONE_H)
    rest = h - (k - 1) * PHONE_H
    if k > 1 and rest < MERGE_H:   # 짧은 꼬리는 앞 장을 그만큼 길게
        k -= 1
        rest += PHONE_H
    for i in range(k):
        tall = ["--tall", str(rest + 200)] if i == k - 1 and rest > PHONE_H else []
        print(first_line(run(["python3", "tools/shot.py", url + "?y=%d" % (i * PHONE_H), "temp/%s-모바일%d.png" % (name, i + 1), "--phone"] + tall)))
    if rest < PHONE_H:   # 마지막 장은 판 끝에서 자른다
        last = os.path.join(ROOT, "temp/%s-모바일%d.png" % (name, k))
        run(["sips", "-c", str((rest + 8) * PHONE_SCALE), str(PHONE_W * PHONE_SCALE), "--cropOffset", "1", "1", last])
        tmp = last + ".nfc"   # sips 가 남긴 풀린 자모 이름을 한 꼴로
        os.rename(last, tmp)
        os.rename(tmp, unicodedata.normalize("NFC", last))
    imgs = "".join('<img src="%s-모바일%d.png" alt="모바일 %d">' % (name, i + 1, i + 1) for i in range(k))
    open(base + "-모바일.html", "w", encoding="utf-8").write(
        '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<!-- 잰 칸: 못 쟀다 — 모바일 그림 이음 · 값 출처: shot.py --phone 으로 화면 높이씩 찍은 그림 -->'
        '<title>그림 %s — 모바일</title><style>body{margin:0;background:#f7f8fa;display:flex;flex-direction:column;align-items:center}'
        'img{display:block;width:min(430px,100vw);height:auto}p{font:14px -apple-system,sans-serif;color:#6b7684;margin:10px}</style></head><body>'
        '<p>그림 %s 모바일(%d × %d) — 판 높이 %dpx · %d장을 위에서 아래로 이었습니다</p>%s</body></html>' % (nn, nn, PHONE_W, PHONE_H, h, k, imgs))
    write_both(base, name, nn, k, sg)
    print("두 폭 http://localhost:%d/temp/%s-두폭.html — 드릴 주소는 이것 하나(모바일 먼저 · 옆에 데스크탑)\n판 %s\n모바일 %d장 · 바퀴 30-4 판과 바뀐 줄 %d"
          % (port, urllib.parse.quote(name), url, k, len(data.get("roundDiff", []))))


def write_both(base, name, nn, k, sg):
    """두 폭 한 보기 페이지 — 모바일 먼저(왼쪽 · 좁은 창이면 위) · 옆에 데스크탑 · 누르는 판 가는 길은 맨 위
    재권님 「모바일 화면도 항상 같이 보여주기로 한거」(12-10 11:4x) · 룰북 보여드리기 「시안은 모바일부터 두 폭으로 드린다」"""
    desk = ["%s-데스크탑%d.png" % (name, i + 1) for i in range(2)] if sg else ["%s-데스크탑.png" % name]
    mob = "".join('<img src="%s-모바일%d.png" alt="모바일 %d장">' % (name, i + 1, i + 1) for i in range(k))
    dsk = "".join('<img src="%s" alt="데스크탑 %d장">' % (f, i + 1) for i, f in enumerate(desk))
    open(base + "-두폭.html", "w", encoding="utf-8").write(
        '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<!-- 잰 칸: 못 쟀다 — 두 폭 그림 이음 · 값 출처: shot.py(재권님 창 · --phone) 로 찍은 그림 -->'
        '<title>그림 %s — 두 폭</title><style>'
        'body{margin:0;background:#f7f8fa;font:15px -apple-system,"Apple SD Gothic Neo",sans-serif;color:#191f28}'
        'header{padding:12px 20px;display:flex;gap:18px;align-items:baseline;flex-wrap:wrap}header b{font-size:18px}header a{color:#1b64da;font-weight:700}'
        '.w{display:flex;gap:24px;padding:0 20px 24px;align-items:flex-start}'
        '.m{flex:0 0 auto;width:min(430px,100%%)}.d{flex:1 1 auto;min-width:0}'
        '.m h2,.d h2{font-size:15px;color:#4e5968;margin:6px 0 8px}img{display:block;width:100%%;height:auto;border-radius:10px;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:10px}'
        '@media (max-width:700px){.w{flex-direction:column}}'
        '</style></head><body><header><b>그림 %s — 모바일 · 데스크탑</b>'
        '<a href="%s.html">누르는 판 열기(칸을 누르면 글 전부)</a><span>모바일 %d장 · 데스크탑 %d장</span></header>'
        '<div class="w"><section class="m"><h2>모바일(좁은 폭 390)</h2>%s</section>'
        '<section class="d"><h2>데스크탑(재권님 창)</h2>%s</section></div></body></html>'
        % (nn, nn, urllib.parse.quote(name), k, len(desk), mob, dsk))


if __name__ == "__main__":
    main()
