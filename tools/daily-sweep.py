# -*- coding: utf-8 -*-
# 우리말 이름: 매일 점검
"""룰 점검 도구를 하루 한 번 저절로 돌리고, 걸린 것만 보드에 [미배분] 카드로 남긴다 (2026-12-08 · 하네스 ①).

지시 — 재권님 「순서대로 다 해」(작업우선순위 창 10:56) · qa 하네스 대조 후보 ①(정기 청소) · 안 temp/개념정의-하네스1.md(두 세션 검토).

    python3 tools/daily-sweep.py            돌리고 카드 · 로그
    python3 tools/daily-sweep.py --dry      돌리기만 · 카드 안 씀(켜기 전 셈 · 시험)
    python3 tools/daily-sweep.py --summary  오늘 로그 한 줄(세션 시작 훅이 부른다)

- **통과(종료 0)는 조용히** — 로그 한 줄만(logs/daily-sweep.log · 이 파일이 결과의 원천)
- **걸림(종료 1)은 도구마다 [미배분] 카드 하나** — 같은 카드가 열려 있으면 메모 한 줄만 더한다(날마다 쌓이지 않게) ·
  메모 첫머리에 걸린 파일의 구역(배분은 작업우선순위)
- **못 잼(종료 2 · 도구가 죽음)** 도 카드 — 0 으로 안 낸다
- **보드를 못 읽으면 카드를 못 쓴다** — 로그에 「보드 못 봄」 만 · 다음 --summary 가 그것을 낸다
- 훅이 막은 기록(logs/hook-blocks.log · tools/hook_retry.py 가 씀)의 지난 하루 줄 수를 훅별로 센다
"""
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "daily-sweep.log")
BLOCKS = os.path.join(ROOT, "logs", "hook-blocks.log")
# 돌릴 도구 — 늘면 한 줄. rulebook-extract --check 는 check-all 이 부르므로 여기 두지 않는다(두 번 돌지 않게 · 작업우선순위 검토)
TOOLS = [
    ("가리킴", ["tools/check-refs.py"]),
    ("멈춘 카드", ["tools/board-stale.py"]),
    ("대조 전체", ["tools/check-all.py"]),
    ("문서 검사", ["debugging/check.py", "--auto"]),
    ("훅 쌍", ["tools/hook-pairs.py"]),        # 막는 훅마다 걸려야 · 안 걸려야 한 쌍 — 「총칙 — 일하는 절차」 훅 날마다 검증
    ("룰 색인", ["tools/rulebook-extract.py", "--index", "--check"]),   # 이름표 색인 낡음 · 같은 이름표 두 절 — rule-docs 덩어리 절 7번
    ("검수 칸 쓸기", ["tools/board-card.py", "--sweep"]),   # 머지 없이 직행한 커밋 카드도 마지막 판정 통과면 done — 구멍 8(시험 판이면 --dry 를 붙임)
]
TIMEOUT = 300                       # 도구 하나 한도(초) — check-all 이 23초(12-08 잼)
CARD_HEAD = "매일 점검 걸림 — "      # 카드 제목 머리 — 같은 도구의 열린 카드를 이 머리로 찾는다
AREA = re.compile(r"(?<![\w/.-])((?:holdings|company-setup|projects|api-board|ai-work|kjcEngine|assets|data|partials|category|tools|debugging|launchd|\.claude|\.githooks)/[^\s:'\"`)]*)")


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


STALE_DIRTY_H = 24      # 미커밋 하루 넘음 — 고친 뒤 이만큼(시간) 커밋 안 된 추적 파일


def stale_dirty():
    """작업 폴더(git worktree)마다 커밋 안 된 추적 파일 가운데 STALE_DIRTY_H 넘게 묵은 수 — 「<폴더> N」 목록 · 못 읽으면 None.
    새 파일(??)은 뺀다(temp · 기록 파일이 대부분) · 저장소 밖 임시 폴더(/private · /tmp)의 작업 폴더도 뺀다(하위 작업자 격리 폴더)."""
    try:
        wl = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    cut = datetime.datetime.now().timestamp() - STALE_DIRTY_H * 3600
    out = []
    for d in [l[9:] for l in wl.splitlines() if l.startswith("worktree ")]:
        if d.startswith(("/private/", "/tmp/")) or not os.path.isdir(d):
            continue
        try:
            st = subprocess.run(["git", "-c", "core.quotepath=false", "status", "--porcelain"], cwd=d, capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            out.append("%s 못 셈" % os.path.basename(d))
            continue
        n = 0
        for l in st.splitlines():
            if l.startswith("??"):
                continue
            p = os.path.join(d, l[3:].split(" -> ")[-1].strip('"'))
            try:
                n += os.path.getmtime(p) < cut
            except OSError:              # 지운 파일 — 묵은 때를 못 잼 · 안 셈
                pass
        if n:
            out.append("%s %d" % (os.path.basename(d), n))
    return out


def board():
    spec = importlib.util.spec_from_file_location("board_card", os.path.join(ROOT, "tools", "board-card.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(cmd):
    """→ (종료, 출력). 도구가 죽거나 한도를 넘으면 2(못 잼)."""
    try:
        p = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT)
        out = (p.stdout or "") + (p.stderr or "")
        if p.returncode != 0 and "Traceback (most recent call last)" in out:
            return 2, "도구가 죽음(파이썬 예외) — " + out      # 걸림이 아니라 못 잼(qa 시뮬 12-08)
        return p.returncode, out
    except subprocess.TimeoutExpired:
        return 2, "한도 %d초 넘음" % TIMEOUT
    except Exception as e:                  # 부르지도 못함 — 못 잼으로
        return 2, "못 부름: %s" % e


def areas(out):
    """걸린 출력에 나온 경로의 맨 앞 폴더(구역) — 배분 재료. 못 찾으면 「구역 모름」."""
    seen = []
    for m in AREA.finditer(out):
        a = m.group(1).split("/")[0]
        if a not in seen:
            seen.append(a)
    return " · ".join(seen) if seen else "구역 모름"


def blocks_today():
    """hook-blocks.log 의 지난 24시간 줄을 훅별로 센다. 파일이 없으면 None(「못 쟀다」 — 0 이 아니다)."""
    if not os.path.exists(BLOCKS):
        return None
    since = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    c = {}
    with open(BLOCKS, encoding="utf-8", errors="replace") as f:
        for l in f:
            p = l.rstrip("\n").split("\t")
            if len(p) >= 2 and p[0] >= since:
                c[p[1]] = c.get(p[1], 0) + 1
    return c


def card(b, name, code, out):
    """같은 도구의 열린 카드가 있으면 메모 한 줄 · 없으면 [미배분] todo 카드 하나."""
    title = CARD_HEAD + name
    first = [l.strip() for l in out.splitlines() if l.strip()][-6:]
    line = "%s %s · 종료 %d · %s · %s" % (now()[11:], "걸림" if code == 1 else "못 잼", code, areas(out),
                                       " / ".join(first)[:400])

    def change(doc):
        ts = b.tasks(doc)
        hit = next((t for t in ts if t.get("text") == title and t.get("column") != "done"), None)
        if hit:
            hit["memo"] = (hit.get("memo") or "") + "\n  " + line
            hit["updatedAt"] = int(datetime.datetime.now().timestamp() * 1000)
        else:
            ms = int(datetime.datetime.now().timestamp() * 1000)
            ts.append({"id": "t%dr" % ms, "text": title, "column": "todo", "subs": [], "links": [], "due": "",
                       "priority": "normal", "createdAt": ms, "tag": "도구", "who": "미배분", "updatedAt": ms,
                       "memo": "  " + line + "\n  전체 출력은 logs/daily-sweep.log · 이 카드는 tools/daily-sweep.py 가 씀"})
    b.apply(change)


def log(text):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def summary():
    """오늘(없으면 마지막) 요약 한 줄 — 세션 시작 훅용. 로그가 없으면 아무것도 안 낸다."""
    if not os.path.exists(LOG):
        return 0
    last = [l for l in open(LOG, encoding="utf-8", errors="replace") if l.startswith("[요약]")]
    if last:
        print(last[-1].rstrip("\n"))
    return 0


def main(argv):
    if "--summary" in argv:
        return summary()
    dry = "--dry" in argv
    res = []
    for name, cmd in TOOLS:
        if dry and "--sweep" in cmd:
            cmd = cmd + ["--dry"]          # 시험 판은 보드를 안 쓴다
        code, out = run(cmd)
        res.append((name, code, out))
        log("%s%s\t%s\t종료 %d\n%s" % ("[시험] " if dry else "", now(), name, code, "\n".join("    " + l for l in out.rstrip().splitlines()[-40:])))
    bad = [r for r in res if r[1] != 0]
    seen = "보드 안 씀(--dry)" if dry else "보드 씀"
    if bad and not dry:
        try:
            b = board()
            for name, code, out in bad:
                card(b, name, code, out)
        except Exception as e:              # 보드 못 봄 — 카드도 못 쓴다 · 로그만(작업우선순위 검토 ③)
            seen = "보드 못 봄(%s)" % str(e)[:80]
    try:                                    # 개발 폴더 미커밋 룰 문서 — 걸림이 고치는 중인 판 때문인지 가르는 재료(창구 검토 (가))
        st = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout
        rule_dirty = sum(1 for l in st.splitlines() if re.search(r"(CLAUDE\.md|SKILL\.md|\.claude/rules/[^/]+\.md)$", l))
        latest = any(l.endswith("debugging/latest.json") for l in st.splitlines())
        dirty_txt = "개발 폴더 미커밋 룰 문서 %d%s" % (rule_dirty, " · debugging/latest.json 바뀜" if latest else "")
    except Exception:
        dirty_txt = "미커밋 못 셈"
    sd = stale_dirty()                      # 세션 폴더 미커밋 하루 넘음(구멍 목록 7번) — 알리기만 · 카드 안 씀
    dirty_txt += " · 미커밋 하루 넘음 " + ("못 셈" if sd is None else (" · ".join(sd) if sd else "0"))
    bl = blocks_today()
    bl_txt = "훅 막음 기록 없음(파일 없음)" if bl is None else ("훅 막음 하루 " + (" · ".join("%s %d" % kv for kv in sorted(bl.items())) or "0"))
    s = ("[시험]" if dry else "[요약]") + " %s 매일 점검 — 도구 %d · 걸림 %d · 못 잼 %d · %s · %s · %s%s" % (
        now(), len(res), sum(1 for r in res if r[1] == 1), sum(1 for r in res if r[1] not in (0, 1)), seen, dirty_txt, bl_txt,
        ("" if not bad else " · 걸린 것: " + " · ".join("%s(종료 %d)" % (r[0], r[1]) for r in bad)))
    log(s)
    print(s)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
