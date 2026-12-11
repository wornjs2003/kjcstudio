#!/usr/bin/env python3
# 우리말 이름: 담당 지정 도구 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
# 어디서: 개발 폴더 판 — 세션이 tools/ 로 불러도 도구 전 훅이 개발 폴더 판으로 부름(tools/tool_main.py)
"""자리마다 담당 세션 — 원천은 docs/자리.json 한 곳 · 플레이북 4장 자리 표는 여기서 뽑는다.

재권님 「세션의 이름이나 담당이 바뀔수도 있으니 담당을 지정하는 파일이 따로 있고 담당자 누구야 라고 말하면 거기에 들어가고
여기 들어가 있는 담당을 가져오는 방향이 있어야해」(2026-12-10 15:01) → 문안에 「응 만들어」(개념정의 창) · 문안 temp/개념정의-담당파일.md

    python3 tools/seat.py                              자리 · 담당 목록
    python3 tools/seat.py --who <자리 일부>             그 자리 담당(「누구야」 에 답할 때)
    python3 tools/seat.py --seat <세션>                 그 세션이 맡은 자리
    python3 tools/seat.py --set <자리 일부> <세션> "<말씀 · 시각>"
                                                       담당 바꿈 — 작업우선순위만 · 파일 · 플레이북 4장 표를 고치고 그 둘만 커밋 · 푸시
    python3 tools/seat.py --add-seat "<자리>" "<하는 일>" "<말씀 · 시각>"     자리 만들기(담당 없이) — 작업우선순위만
    python3 tools/seat.py --remove-seat <자리 일부> "<말씀 · 시각>"           자리 지우기 — 작업우선순위만
    python3 tools/seat.py --rename <옛 세션> <새 세션> "<말씀 · 시각>"         세션 이름 바꾸기(모든 자리) — 작업우선순위만
    python3 tools/seat.py --rename-seat <옛 자리> <새 자리> "<말씀 · 시각>"   자리 보이는 이름 바꾸기 — 열쇠 그대로(도구 · 훅 안 깨짐) · 4장 표 · 카드 「<자리>의 쉬는 세션」 · 룰 본문은 셈만 — 작업우선순위만
    KJC_SEAT_CARD="<카드 제목 일부>" 를 앞에 두면 바꾸는 커밋 메시지에 「카드: …」 줄(옮기기 문턱이 담당 카드를 찾음)
    python3 tools/seat.py --keys                       열쇠 → 지금 이름(세션 · 팀) · 이름 이력 — 룰 글의 「{세션:<열쇠>}」 「{팀:<열쇠>}」 를 끼우는 표
    python3 tools/seat.py --table                      플레이북 4장 표를 파일에서 다시 뽑음(작업 트리)
    python3 tools/seat.py --check                      플레이북 4장 표가 파일과 같은가(종료 0 같음 · 1 다름 · 2 못 잼)
"""
import importlib.util
import json
import os
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "자리.json")
PLAYBOOK = os.path.join(ROOT, "docs", "플레이북.md")
TABLE_HEAD = "| 자리 | 하는 일 | 세션 | 늘 하는 업무 |"
KEY = "열쇠"                       # 자리마다 바뀌지 않는 열쇠 — seat_names 와 같은 칸
SKEY = "세션 열쇠"                # 세션 열쇠 → 지금 세션 이름 — 룰 글은 「{세션:<열쇠>}」 로 쓰고 보일 때 끼움(seat_names.fill) · 열쇠는 처음 이름
HIST = "이름 이력"                 # 이름 바꿈마다 한 줄(때 · 갈래 · 옛 · 새 · 열쇠 · 근거) — 룰 책이 그날 이름 옆에 지금 이름을 보일 재료
SETTER = "작업우선순위"           # 담당을 바꾸는 손 — 문안 2절 (가) · 「작업우선순위는 저장소 파일을 고치지 않는다」 의 한 줄 예외


def load():
    """자리 목록 — 못 읽으면 None."""
    try:
        return json.load(open(DATA, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def ensure_keys(doc):
    """세션 열쇠 표가 없으면 지금 세션 이름 그대로 열쇠로 굳힌다(처음 이름 = 열쇠) · 새로 보이는 세션도 더함 · 돌려줌: 더한 수."""
    m = doc.setdefault(SKEY, {})
    now = set(m.values())
    n = 0
    for s in doc["자리"]:
        for x in s.get("세션") or []:
            if x not in now:
                m.setdefault(x, x)
                now.add(x)
                n += 1
    doc.setdefault(HIST, [])
    return n


def history(doc, kind, old, new, key, why):
    doc.setdefault(HIST, []).append({"때": time.strftime("%Y-%m-%d %H:%M"), "갈래": kind, "옛": old, "새": new, "열쇠": key, "근거": why.strip()})


def save(doc):
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, DATA)


def row(s):
    """자리 한 줄 → 플레이북 4장 표 줄."""
    who = s.get("조건") or " · ".join("`%s`" % x for x in s.get("세션") or []) or "지금 세션 없음(자리만)"
    return "| %s | %s | %s | %s |" % (s["자리"], s["하는 일"], who, s.get("늘 하는 업무") or "—")


def table(doc):
    return [TABLE_HEAD, "|---|---|---|---|"] + [row(s) for s in doc["자리"]]


def playbook_table():
    """(줄 목록, 처음 줄 번호, 끝 줄 번호) — 4장 표를 못 찾으면 None."""
    lines = open(PLAYBOOK, encoding="utf-8").read().split("\n")
    try:
        i = lines.index(TABLE_HEAD)
    except ValueError:
        return None
    j = i
    while j < len(lines) and lines[j].startswith("|"):
        j += 1
    return lines, i, j


def find(doc, part):
    hits = [s for s in doc["자리"] if s.get(KEY) == part or s["자리"] == part] or [s for s in doc["자리"] if part in s["자리"]]   # 열쇠도 — 이름을 바꾼 뒤 옛 이름(열쇠)으로 불러도(qa 시뮬 f564ae3)   # 글자 그대로 같은 자리 먼저(「총관리」 가 직속 둘과 함께 걸림 · 작업우선순위 15:2x)
    if len(hits) != 1:
        sys.exit("자리 %d개 걸림 — 더 좁혀서: %s(자리: %s)" % (len(hits), part, " · ".join(s["자리"] for s in doc["자리"])))
    return hits[0]


def session_name():
    spec = importlib.util.spec_from_file_location("bc", os.path.join(ROOT, "tools", "board-card.py"))
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    return bc.session_name()


def guard(why):
    """바꾸는 손 · 근거 확인 — 작업우선순위만 · 근거는 재권님 말씀."""
    me = session_name()
    if me != SETTER:
        sys.exit("담당은 %s 가 바꿉니다(배분 자리 · 재권님 말씀을 받은 자리) — 지금 세션 %s" % (SETTER, me or "모름"))
    if not why.strip().startswith("재권님"):
        sys.exit("근거는 재권님 말씀 — 「재권님 「…」(시각)」 꼴로")


def write_commit(doc, msg, extra=()):
    """담당 파일 · 플레이북 4장 표(+ extra 파일)를 쓰고 그것만 커밋 · 푸시 — 돌려줌: (종료코드, 짧은 해시)."""
    save(doc)
    got = playbook_table()
    if got:
        lines, i, j = got
        lines[i:j] = table(doc)
        open(PLAYBOOK, "w", encoding="utf-8").write("\n".join(lines))
    rel = [os.path.relpath(DATA, ROOT), os.path.relpath(PLAYBOOK, ROOT)] + list(extra)
    card = ((os.environ.get("KJC_SEAT_CARD") or "").strip().splitlines() or [""])[0]   # 옮기기 문턱이 담당 카드를 찾게 — 「카드: <제목 일부>」 줄(창구 12-10)
    tail = "\n\n지도: 플레이북 4장 자리 표 함께 고침" + ("\n카드: %s" % card if card else "")
    r = subprocess.run(["git", "-C", ROOT, "commit", *rel, "-q", "-m", msg + tail], capture_output=True, text=True)
    if r.returncode:
        print("파일은 고쳤으나 커밋 못 함 — %s" % (r.stderr or r.stdout).strip()[-200:])
        return 1, ""
    subprocess.run(["git", "-C", ROOT, "push", "-q", "origin", "HEAD"], capture_output=True, text=True)
    return 0, subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()


def cmd_add(doc, name, work, why):
    """자리 하나 만들기 — 담당 없이(「지금 세션 없음(자리만)」) · 같은 이름이 있으면 막음."""
    guard(why)
    if any(x["자리"] == name for x in doc["자리"]):
        sys.exit("이미 있는 자리 — %s" % name)
    doc["자리"].append({"자리": name, KEY: name, "하는 일": work, "세션": [], "늘 하는 업무": "—",
                       "바뀐 때": "%s — 자리 만듦 · %s" % (time.strftime("%Y-%m-%d %H:%M"), why.strip())})
    code, h = write_commit(doc, "자리 만듦 — %s\n\n%s" % (name, why.strip()))
    print("자리 만듦 — %s · 커밋 %s · 담당은 --set" % (name, h)) if not code else None
    return code


def cmd_remove(doc, part, why):
    """자리 하나 지우기 — 그 자리를 부르는 룰 · 도구는 룰팀이 정리(조직도 7번)."""
    guard(why)
    s = find(doc, part)
    doc["자리"] = [x for x in doc["자리"] if x is not s]
    code, h = write_commit(doc, "자리 지움 — %s\n\n%s" % (s["자리"], why.strip()))
    print("자리 지움 — %s · 커밋 %s · 그 자리를 부르는 룰 · 도구 정리는 룰팀 카드로" % (s["자리"], h)) if not code else None
    return code


def cmd_rename(doc, old, new, why):
    """세션 이름 바꾸기 — 모든 자리의 담당 목록에서 옛 이름을 새 이름으로 · 옛 이름이 없으면 막음."""
    guard(why)
    hit = [x for x in doc["자리"] if old in (x.get("세션") or [])]
    if not hit:
        sys.exit("담당 파일에 없는 세션 이름 — %s" % old)
    for x in hit:
        x["세션"] = [new if n == old else n for n in x["세션"]]
        x["바뀐 때"] = "%s — 세션 이름 %s → %s · %s" % (time.strftime("%Y-%m-%d %H:%M"), old, new, why.strip())
    ensure_keys(doc)
    keys = [k for k, v in doc[SKEY].items() if v == old]
    for k in keys:
        doc[SKEY][k] = new                 # 열쇠는 그대로 · 지금 이름만 — 룰 글의 「{세션:<열쇠>}」 가 새 이름으로 보임
    history(doc, "세션", old, new, keys[0] if keys else old, why)
    code, h = write_commit(doc, "세션 이름 바꿈 — %s → %s(자리 %d)\n\n%s" % (old, new, len(hit), why.strip()))
    print("세션 이름 바꿈 — %s → %s · 자리 %d · 커밋 %s · 창 이름 · 보드 담당 라벨은 따로(세션 창 /rename · 작업우선순위)" % (old, new, len(hit), h)) if not code else None
    return code


def cmd_rename_seat(doc, old, new, why):
    """자리 보이는 이름 바꾸기 — 열쇠는 그대로(도구 · 훅은 열쇠로 부름) · 4장 표 · 보드 카드 담당 「<자리>의 쉬는 세션」 을 함께 · 룰 본문은 셈만.
    열쇠가 아직 없는 자리는 바꾸기 전 이름을 열쇠로 굳힌다 — 몇 번을 바꿔도 부르는 쪽이 안 깨지게(재권님 「나중에 좀더 고민해서 이름 바꿔도 상관없도록 해놔」)."""
    guard(why)
    s = next((x for x in doc["자리"] if x["자리"] == old), None)
    if not s:
        sys.exit("자리 이름이 글자 그대로 맞아야 함 — %s(자리: %s)" % (old, " · ".join(x["자리"] for x in doc["자리"])))
    if any(x["자리"] == new or x.get(KEY) == new for x in doc["자리"] if x is not s):
        sys.exit("이미 있는 자리 이름 · 열쇠 — %s" % new)
    s.setdefault(KEY, old)
    s["자리"] = new
    s["바뀐 때"] = "%s — 자리 이름 %s → %s(열쇠 %s 그대로) · %s" % (time.strftime("%Y-%m-%d %H:%M"), old, new, s[KEY], why.strip())
    history(doc, "팀", old, new, s[KEY], why)
    moved = []
    names = {old, old.split("· ")[-1].strip()}

    def change(bdoc):
        for t in bc.tasks(bdoc):
            m = bc.TEAM_IDLE.match((t.get("who") or "").strip())
            if m and m.group(1).strip() in names:
                t["who"] = "%s의 쉬는 세션" % new.split("· ")[-1].strip()
                bc.touch(t)
                moved.append(t.get("text", "")[:30])
    try:
        spec = importlib.util.spec_from_file_location("bc_r", os.path.join(ROOT, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        bc.apply(change)
    except (SystemExit, Exception) as e:   # 보드를 못 쓰면 이름만 바꾸고 알림 — 카드는 손으로
        print("보드 카드 담당을 못 바꿈 — %s · 「%s의 쉬는 세션」 카드는 손으로" % (e, old))
    code, h = write_commit(doc, "자리 이름 바꿈 — %s → %s(열쇠 %s 그대로)\n\n%s\n- 보드 카드 담당 %d" % (old, new, s[KEY], why.strip(), len(moved)))
    rules = subprocess.run(["git", "-C", ROOT, "grep", "-c", "-F", old, "--", "*.md"], capture_output=True, text=True).stdout.strip().splitlines()
    if not code:
        print("자리 이름 바꿈 — %s → %s · 열쇠 %s 그대로 · 커밋 %s · 카드 %d 장" % (old, new, s[KEY], h, len(moved)))
        print("룰 본문에 옛 이름이 남은 파일 %d — 룰팀이 이름 바꿈 커밋으로(셈만 · 안 고침):" % len(rules))
        for r in rules[:12]:
            print("  " + r)
    return code


def cmd_set(doc, part, who, why):
    guard(why)
    s = find(doc, part)
    known = {x for t in doc["자리"] for x in t.get("세션") or []}
    unknown = [x.strip() for x in who.split(",") if x.strip() and x.strip() not in known]
    if unknown:
        sys.exit("담당 파일에 없는 세션 이름 — %s · 새 세션이면 그 이름을 「무엇이 어디에 있나」 표에 먼저 올리고 룰팀에 청합니다(알려진 이름: %s)" % (
            " · ".join(unknown), " · ".join(sorted(known))))
    old = s.get("조건") or " · ".join(s.get("세션") or [])
    s.pop("조건", None)
    s["세션"] = [x.strip() for x in who.split(",") if x.strip()]
    s["바뀐 때"] = "%s — %s → %s · %s" % (time.strftime("%Y-%m-%d %H:%M"), old or "없음", who, why.strip())
    code, h = write_commit(doc, "담당 바꿈 — %s: %s → %s\n\n%s" % (s["자리"], old or "없음", who, why.strip()))
    if not code:
        print("담당 바꿈 — %s: %s → %s · 커밋 %s · 업무 파일 정리는 룰팀 카드로(조직도 7번)" % (s["자리"], old or "없음", who, h))
    return code


def main(argv):
    doc = load()
    if doc is None:
        print("못 잼 — 담당 파일을 못 읽음(%s)" % os.path.relpath(DATA, ROOT))
        return 2
    if argv[:1] == ["--who"] and len(argv) > 1:
        s = find(doc, argv[1])
        print("%s — %s" % (s["자리"], s.get("조건") or " · ".join(s.get("세션") or []) or "지금 세션 없음"))
        return 0
    if argv[:1] == ["--seat"] and len(argv) > 1:
        name = argv[1]
        hits = [s["자리"] for s in doc["자리"] if name in (s.get("세션") or [])]
        print("%s — %s" % (name, " · ".join(hits) if hits else "적힌 자리 없음(조건으로 정해지는 자리는 카드로 · 개발팀은 누구나)"))
        return 0
    if argv[:1] == ["--set"] and len(argv) > 3:
        return cmd_set(doc, argv[1], argv[2], argv[3])
    if argv[:1] == ["--add-seat"] and len(argv) > 3:
        return cmd_add(doc, argv[1], argv[2], argv[3])
    if argv[:1] == ["--remove-seat"] and len(argv) > 2:
        return cmd_remove(doc, argv[1], argv[2])
    if argv[:1] == ["--rename-seat"] and len(argv) > 3:
        return cmd_rename_seat(doc, argv[1], argv[2], argv[3])
    if argv[:1] == ["--rename"] and len(argv) > 3:
        return cmd_rename(doc, argv[1], argv[2], argv[3])
    if argv[:1] == ["--keys"]:
        ensure_keys(doc)
        for k, v in doc[SKEY].items():
            print("세션  %s → %s" % (k, v))
        for s in doc["자리"]:
            print("팀    %s → %s" % (s.get(KEY) or s["자리"], s["자리"]))
        for h in doc.get(HIST) or []:
            print("이력  %s %s %s → %s(열쇠 %s)" % (h["때"], h["갈래"], h["옛"], h["새"], h["열쇠"]))
        return 0
    if argv[:1] in (["--table"], ["--check"]):
        got = playbook_table()
        if not got:
            print("못 잼 — 플레이북 4장 자리 표 머리를 못 찾음")
            return 2
        lines, i, j = got
        want = table(doc)
        if argv[0] == "--check":
            same = lines[i:j] == want
            print("같음" if same else "다름 — python3 tools/seat.py --table 로 다시 뽑으십시오")
            return 0 if same else 1
        lines[i:j] = want
        open(PLAYBOOK, "w", encoding="utf-8").write("\n".join(lines))
        print("뽑음 — 플레이북 4장 자리 표 %d줄" % (len(want) - 2))
        return 0
    if argv:
        print(__doc__.split("\n\n")[2])
        return 2
    for s in doc["자리"]:
        print("%s — %s" % (s["자리"], s.get("조건") or " · ".join(s.get("세션") or []) or "지금 세션 없음"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
