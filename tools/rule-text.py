#!/usr/bin/env python3
"""투자전략 「룰」 · 「종목」 탭 정의 글을 읽어 보여 준다 — 손으로 · 훅이 함께 쓴다 (2026-12-03 재권님 「만들어」).

재권님 「거기를 바탕으로 코딩하게끔」(12-03 10:0x) · 「룰텝의 정의 글에다가 내가 수정할수 있게 하고 저장한다」(11:0x) →
안 「단타 코드를 짜는 세션에 룰 탭 정의 글을 자동으로 보여 주는 장치」 에 「만들어」(11:5x · 개념정의 창). 두 세션(창구 · 작업우선순위) 검토.

    python3 tools/rule-text.py            글 전문(출처 머리 + 칸마다 제목 · 줄) — 검수 세션(개념정의 · qa)이 dt30 커밋을 보기 전에
    python3 tools/rule-text.py --brief    칸 제목만

읽는 길(같은 셈을 훅 tools/hook-rule-text.py 가 가져다 쓴다)
    1  GET /api/board/rule-text — 개발 서버(8765) 하나가 기준 · 재권님이 탭에서 저장한 글이 있으면 그것 · 없으면 기본 글
       (세션 포트 서버는 /api/board/ 를 8765 로 넘기므로 어디서 불러도 같지만, 여기서는 8765 를 바로 부른다)
    2  못 읽으면 저장소 기본 글 `git show main:data/dt30-rule-text.json` — 그 까닭을 가른다
         주소 없음(404 · 옛 서버) · 서버 못 읽음(연결 · 시간 넘김 · 5xx) — 「저장본 없음」 과 다르다(창구 검토)
    3  둘 다 못 읽으면 「못 읽음」 — 0 · 빈 글로 내지 않는다
읽기만 한다 — 개발 DB · 룰 문서에 쓰지 않는다(GET 만).
끝 — 0 읽음 · 2 못 읽음.
"""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

URL = os.environ.get("KJC_RULE_TEXT_URL", "http://127.0.0.1:8765/api/board/rule-text")
TIMEOUT = 1.5                      # 보드 읽기와 같은 값 — 「못 볼 때는 막지 않는다」
FILE = "data/dt30-rule-text.json"
TABS = (("rule", "「룰」 탭"), ("stock", "「종목」 탭"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _from_file(cwd):
    """main 의 기본 글 → 서버 GET 과 같은 꼴 {tab: [{id,no,title,body,source}]} | None."""
    try:
        r = subprocess.run(["git", "-C", cwd, "show", "main:" + FILE], capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            return None, None
        d = json.loads(r.stdout)
    except Exception:
        return None, None
    out = {}
    for tab, _ in TABS:
        out[tab] = [{"id": x.get("id"), "no": x.get("no"), "title": x.get("title"), "body": x.get("body"), "source": "default"}
                    for x in (d.get(tab) or []) if isinstance(x, dict) and x.get("id")]
    return out, d.get("ver")


def fetch(cwd=ROOT):
    """→ (data | None, 머리 한 줄). data 는 {tab: [칸…]}."""
    why = None
    try:
        with urllib.request.urlopen(URL, timeout=TIMEOUT) as r:
            body = json.load(r)
        if isinstance(body, dict) and isinstance(body.get("data"), dict):
            data, meta = body["data"], body.get("meta") or {}
            rows = [x for tab, _ in TABS for x in (data.get(tab) or [])]
            if rows:
                saved = [x for x in rows if x.get("source") == "doc"]
                head = ("저장본(재권님이 탭에서 고친 칸 %d · 문서 %s) + 기본 글 %s" % (len(saved), meta.get("updatedAt") or "시각 모름", meta.get("ver") or "")
                        if saved else "기본 글 %s(저장본 없음)" % (meta.get("ver") or ""))
                return data, head
            why = "서버가 글 없음으로 냄(기본 글 파일을 못 읽음 · fileRead %s)" % meta.get("fileRead")
        else:
            why = "서버 응답 꼴이 다름"
    except urllib.error.HTTPError as e:
        why = "주소 없음(404 · 옛 서버)" if e.code == 404 else "서버 못 읽음(HTTP %d)" % e.code
    except Exception as e:
        why = "서버 못 읽음(%s)" % type(e).__name__
    data, ver = _from_file(cwd)
    if data and any(data.values()):
        return data, "기본 글 %s — 저장본은 못 읽음: %s" % (ver or "", why)
    return None, "못 읽음 — %s · 기본 글 파일도 못 읽음" % why


def render(data, head, brief=False, only=None):
    """글로 — only 는 {"tab:id"} 이면 그 칸만."""
    out = ["투자전략 「룰」 · 「종목」 탭 정의 글 — 출처 %s" % head,
           "코드는 이 글을 따른다 · 「(지금 …」 덧말이 없는 줄인데 코드와 다르면 고치기 전에 재권님께 · 덧말 줄은 그 고침 카드 몫 · {set.키} 는 룰 문서 rules.dt30.set 의 지금 값"]
    for tab, name in TABS:
        rows = [x for x in (data.get(tab) or []) if not only or "%s:%s" % (tab, x.get("id")) in only]
        if not rows:
            continue
        out.append("")
        out.append("■ %s" % name)
        for x in rows:
            no = "%s " % x["no"] if x.get("no") is not None else "· "
            src = " (재권님 저장본)" if x.get("source") == "doc" else ""
            out.append("%s%s%s" % (no, x.get("title") or x.get("id"), src))
            if not brief:
                for ln in x.get("body") or ["(글 없음)"]:
                    out.append("  - " + ln)
    return "\n".join(out)


def main():
    brief = "--brief" in sys.argv[1:]
    data, head = fetch()
    if data is None:
        print("투자전략 정의 글 — " + head)
        return 2
    print(render(data, head, brief=brief))
    return 0


if __name__ == "__main__":
    sys.exit(main())
