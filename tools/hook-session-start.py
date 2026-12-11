# -*- coding: utf-8 -*-
# 우리말 이름: 시작 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""SessionStart 훅 — 세션이 열리면(처음 · 이어서 · /clear 뒤 · 압축 뒤) 「new-session 스킬을 읽으십시오」 를 띄운다
(2026-10-02 지시 — 「응 해줘」).

**왜** — new-session 스킬은 세션이 「내 자리가 어디지」 하고 **물을 때만** 읽힌다(qa 실측). 묻지 않고 바로 일을
시작하는 세션은 안 읽는다. 열릴 때 한 줄 띄우면 그 틈이 메워진다.

**어떻게** — SessionStart 훅의 표준 출력은 세션의 문맥에 더해진다. 그래서 막는 것이 아니라 **읽을 것을 가리키는
한 줄**만 낸다. 룰 본문은 여기 없다 — 스킬이 CLAUDE.md 절을 가리키고, 여기는 스킬을 가리킨다.

**못 보는 것** — 세션이 실제로 읽었는지. 그것은 기계가 못 본다.
"""
import json
import re
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


def main():
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("hook_main_copy", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook_main_copy.py"))
        hm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hm)
        hm.run_main_copy(__file__)          # 세션 폴더 판이 낡아도 개발 폴더 판으로 돈다 — 플레이북 · 깨우기 줄 · 매일 점검 기록이 다 개발 폴더 것이다
    except Exception:
        pass
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    src = data.get("source") or ""          # startup · resume · clear · compact
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill = os.path.join(root, ".claude", "skills", "new-session", "SKILL.md")
    if not os.path.exists(skill):
        return 0                            # 스킬이 없는 폴더(옛 가지)면 조용히
    why = {"startup": "세션이 새로 열렸습니다", "resume": "세션을 이어서 엽니다",
           "clear": "/clear 뒤입니다", "compact": "문맥이 압축됐습니다"}.get(src, "세션이 열렸습니다")
    # **가리키기만 하면 안 읽는다** (qa 2026-10-02 실측 — 한 줄은 6/6 들어가는데 묻지 않는 세션은 0/5 스킬을 안 읽었다.
    # 그런데 문맥에 **든** 룰은 따랐다). 그래서 핵심 몇 줄을 여기 직접 담고, 자세한 것은 스킬로 보낸다.
    # 룰 본문은 베끼지 않는다 — 한 줄씩 **어느 절인지**만 가리킨다 (「같은 값은 한 곳에만 둔다」).
    print("[new-session] %s. 일을 시작하기 전에 — 자세한 것은 스킬 `new-session`(.claude/skills/new-session/SKILL.md)." % why)
    print("  · 내 이름 · 레인 · 자리(폴더 · 가지 · 포트)를 먼저 찾는다 — 룰 「세션 역할 분담」 · 룰 「무엇이 어디에 있나」(자리는 플레이북 4장). 표에 없는 창이면 손대기 전에 여쭙는다")
    print("  · 레인 표가 이보다 좁으면 레인 표가 이긴다 (qa · 작업우선순위 · 홈페이지_정리)")
    print("  · 파일을 고치거나 만드는 일은 먼저 안을 드리고 「그렇게 해」 뒤에. 읽기만 하는 일은 바로 — 「작업 착수 규칙」")
    print("  · 지시를 받으면 첫 행동은 보드 카드 — 「일은 보드에서 시작한다」. 진행 상태도 카드에 적는다")
    print("  · 개발 폴더 · 메인의 데이터와 8765 · 8764 는 허락 없이 안 건드린다 — 스킬 `main-guard`")
    print("  · 커밋은 재권님이 하라고 하실 때만 · 경로 지정 · 커밋 지시는 푸시까지 — 「커밋 · 푸시 · 배포 규칙」")
    print("  · 재권님이 답하실 것은 맨 아래 하나 · 한국어로만 · 숫자에는 뜻 — 「응답 규칙」")
    # 재시작마다 SendMessage 이름이 바뀌어 세션끼리 주소를 잃었다(2026-10-02 지시 「재발 안하게 룰 만들어줘」)
    print("  · 세션 간 메시지는 보낼 때마다 주소를 센다 — `python3 tools/session-addr.py`(세션 이름 → 지금 주소). 기억한 이름을 쓰지 않는다 · 첫 줄에 내 세션 이름")
    playbook_head(root)
    away_line(root, data.get("cwd") or os.getcwd())
    if src == "clear":
        clear_notice(root, data.get("session_id") or "")
    open_work(root, src, data.get("session_id") or "")   # 새로 연 창(startup · resume)도 열린 일을 받음 — 기억 줄이 「위 [열린 일]」 을 가리킴(12-11 개발2 새 창에서 빠짐) · 깨우기 줄은 안에서 비움 · 압축 때만
    memory_index(root)
    sweep_line(root)
    return 0


PLAYBOOK = "docs/플레이북.md"
PLAYBOOK_PARTS = ("## 0.", "## 3.")      # 세션마다 넣는 장 — 목표 · 판정 규칙(1장 · 2장은 그 일을 할 때 연다)


def playbook_head(root):
    """플레이북 맨 위 한 장의 목표 · 판정 규칙 장을 넣는다 — 세션 폴더가 뒤처져도 개발 폴더(main) 판을 읽는다. 못 읽으면 한 줄."""
    import subprocess
    try:
        text = subprocess.run(["git", "-C", root, "show", "main:" + PLAYBOOK], capture_output=True, text=True, timeout=3).stdout
    except Exception:
        text = ""
    if not text:
        print("[플레이북] 못 읽음 — `git show main:%s` 로 직접 여십시오" % PLAYBOOK)
        return
    keep, on = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            on = line.startswith(PLAYBOOK_PARTS)
        if on:
            keep.append(line)
    print("[플레이북 — 회사 맨 위 한 장 · 루트 설명서도 이긴다 · 본문 %s] 목표 · 판정 규칙 두 장" % PLAYBOOK)
    print("\n".join(keep))
    renamed_keys()
    my_seat(root, text)


def away_line(root, cwd):
    """창이 자리 · 창 폴더 밖에서 떴으면 시작 글 첫머리에 한 줄 + 작업우선순위가 읽는 기록(idle.log)에 한 줄 —
    루트 「무엇이 어디에 있나」 창 폴더 줄(구멍 24) · 표에 자리가 따로 없는 세션(개발 폴더 세션)은 대상 밖 · 못 읽으면 조용히."""
    import time
    import importlib.util
    try:
        name = _session(root)
        spec = importlib.util.spec_from_file_location("session_addr_s", os.path.join(root, "tools", "session-addr.py"))
        sa = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sa)
        seat, win = sa.places().get(name) or ("", "")
    except Exception:
        return
    here = os.path.normpath(cwd or "")
    if not seat or any(here == x or here.startswith(x + "/") for x in (seat, win)):
        return
    print("[자리 밖 창 · %s] 이 창은 %s 에서 떴습니다 — 자리 %s%s. 자리 경로 없는 git 쓰기 · 자리 밖 서버 파일 고침은 자리 지킴 훅이 막습니다 · "
          "창을 자리 폴더에서 다시 열지는 작업우선순위에 알리십시오(루트 「무엇이 어디에 있나」 창 폴더 줄)"
          % (name, here, seat, (" · 창 " + win) if win != seat else ""))
    try:
        import hook_main_copy
        logs_root = hook_main_copy.main_root(root) or root
    except Exception:
        logs_root = root
    try:
        with open(os.path.join(os.environ.get("KJC_IDLE_LOGDIR") or os.path.join(logs_root, "logs"), "idle.log"), "a", encoding="utf-8") as f:
            f.write("%s %s 자리 밖 창 — %s 에서 뜸(자리 %s)\n" % (time.strftime("%Y-%m-%d %H:%M"), name, here, seat))
    except OSError:
        pass


def renamed_keys():
    """이름이 바뀐 열쇠가 있으면 「열쇠 → 지금 이름」 한 줄 — 룰 파일을 직접 읽을 때 열쇠를 지금 이름으로 읽게(이름 열쇠 계획 · 경로 룰은 끼울 수 없어 이 줄이 대비). 없으면 안 찍음."""
    try:
        doc = seat_names._doc() or {}
        pairs = ["세션 %s → %s" % (k, v) for k, v in (doc.get("세션 열쇠") or {}).items() if k != v]
        pairs += ["팀 %s → %s" % (r["열쇠"], r["자리"]) for r in doc.get("자리") or [] if isinstance(r, dict) and r.get("열쇠") and r["열쇠"] != r.get("자리")]
    except Exception:          # 안내 글이라 못 읽으면 안 찍음
        return
    if pairs:
        print("[이름 열쇠] 룰 글의 「{세션:<열쇠>}」 · 「{팀:<열쇠>}」 는 지금 이렇게 읽습니다 — " + " · ".join(pairs))


def my_seat(root, text):
    """플레이북 4장 「자리」 표에서 이 세션 줄만 넣는다 — 표 전부는 안 싣는다(그 장을 Read). 못 찾으면 「못 잼」 한 줄."""
    name = _session(root)
    head, rows, on = None, [], False
    for line in text.splitlines():
        if line.startswith("## "):
            on = line.startswith("## 4.")
            continue
        if on and line.startswith("|"):
            if head is None:
                head = line
            elif name and "`%s`" % name in line:
                rows.append(line)
    if not name or head is None or not rows:
        print("[자리] 못 잼 — 플레이북 4장 「자리」 표에서 이 세션 줄을 못 찾음(세션 %s) · `git show main:%s` 4장을 여십시오" % (name or "이름 못 얻음", PLAYBOOK))
        return
    print("[자리 · %s] 플레이북 4장 「자리」 표의 이 세션 줄 — 자리 밖 일은 되묻는다(루트 「내 레인 밖의 일을 시키시면 — 하지 않고 되묻는다」)" % name)
    print(head)
    print("\n".join(rows))


def memory_index(root):
    """그 세션 몫 기억 색인(기억 폴더 MEMORY-<세션>.md)을 넣는다 — 공통 색인(MEMORY.md)에는 모든 세션 몫만 둔다
    (2026-12-08 재권님 「가 로 하자」 · 카드 「메모리 색인 가르기」). 기억 폴더는 개발 폴더 것 한 곳(세션 폴더 · 다른 계정은 링크).
    못 읽으면 조용히 — 세션 색인이 없는 세션도 있다."""
    import subprocess
    try:
        common = subprocess.run(["git", "-C", root, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, timeout=3).stdout.strip()
        main_root = os.path.dirname(common)
        mem = os.path.join(os.path.expanduser("~"), ".claude", "projects", main_root.replace("/", "-"), "memory")
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(root, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        name = bc.session_name()
        if not name:
            return
        path = os.path.join(mem, "MEMORY-%s.md" % name)
        if not os.path.exists(path):
            return
        lines = open(path, encoding="utf-8").read().strip().split("\n")
        # 밀린 목록 줄은 넣지 않는다 — 열린 일은 보드(위 [열린 일])가 원천 · 기억은 배경
        # (룰북 일하는 방식 「기록에 기댄다 — 룰은 룰 문서 · 오늘 할 일은 카드에서 읽는다」 4번 · 2026-12-10 12:01)
        kept = [l for l in lines if "밀린 목록" not in l]
        cut = len(lines) - len(kept)
        body = "\n".join(kept).strip()
        if body or cut:
            print("[기억 · %s] 이 세션 몫 색인(%s) — 습관 · 홀딩 배경(근거 아님) · 밀린 목록은 기억에 새로 안 쓰고 카드에" % (name, path))
            if cut:
                print("- 밀린 목록 줄 %d 은 넣지 않음 — 열린 일은 보드에서 읽는다(위 [열린 일])" % cut)
            print(body[:6000])
    except Exception:
        pass


SWEEP_HAND = seat_names.seat_who("총관리", ("작업우선순위",))   # 담당 파일 못 읽으면 옛 이름 · launchd 등록 전 매일 점검을 손으로 돌리는 세션(12-08 11:33 그 세션이 정함)


def _session(root):
    """이 세션 이름 — 보드 도구의 셈 한 곳 · 못 얻으면 빈 글."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_card_s", os.path.join(root, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        return bc.session_name() or ""
    except Exception:
        return ""


def sweep_line(root):
    """매일 점검(tools/daily-sweep.py)의 마지막 요약이 오늘 것이고 걸림 · 못 잼 · 보드 못 봄이 있으면 한 줄 (하네스 ① · 2026-12-08).
    세션 메시지는 받는 세션이 떠 있어야 닿으므로 로그가 원천이고, 몇 시에 뜨든 여기서 받는다(작업우선순위 검토 ②). 못 읽으면 조용히."""
    try:
        import datetime
        log = os.path.join(root, "logs", "daily-sweep.log")
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        runs = [l for l in open(log, encoding="utf-8", errors="replace") if l.startswith("[요약]")] if os.path.exists(log) else []
        if not any(today in l[:20] for l in runs) and _session(root) == SWEEP_HAND:
            # launchd 등록이 막혀 있는 동안 아침 손 돌림은 작업우선순위 몫(12-08 11:33 정함) — 안 돌았다는 말이 없어 12-09 에 빠졌다(재권님 「원래는 어떻게 되었지?」)
            print("[매일 점검] 오늘 아직 안 돎 — launchd 등록이 막혀 있는 동안 작업우선순위가 손으로 `python3 tools/daily-sweep.py`(12-08 정함 · 등록되면 그만둠)")
            return
        last = runs[-1].strip()
        if today in last[:20] and ("걸린 것:" in last or "못 봄" in last or " 못 잼 0 " not in last + " "):
            print("[매일 점검] " + last[5:] + " — 걸린 것은 [미배분] 카드 · 배분은 작업우선순위")
    except Exception:
        pass


CLEAR_ASK = re.compile(r"(/clear|대화를\s*비워).{0,40}(청합니다|청함|해\s*주십시오|해\s*주시면|쳐\s*주십시오|쳐\s*주시면)")   # 청하는 꼴만 — /clear 를 말하기만 한 물음은 안 닫는다(qa 12-08)
OTHER_WIN = re.compile(r"([가-힣A-Za-z0-9_]+)\s*창")


def close_clear_asks(bc, doc, label):
    """/clear 뒤 그 세션의 「/clear 청함」 물음을 닫는다 (2026-12-08 재권님 「응 맞아」) — 재권님이 /clear 를 치신 것이 곧 그 답이다.
    안 닫으면 현황판이 끝난 물음을 「답 기다림」 으로 그려 진짜 물음을 가렸다(그날 14:05 물음 · 14:2x 재권님이 찾으심).
    닫은 카드 제목 목록을 돌려준다 · 못 쓰면 빈 목록(막지 않는다)."""
    import contextlib
    import io
    done = []
    for t in bc.tasks(doc):
        if bc.who_of(t) != label or (t.get("column") or "todo") == "done":
            continue
        q = bc.open_question(t.get("memo") or "")
        if not (q and CLEAR_ASK.search(q)):
            continue
        if any(w != label and not w.endswith(label) for w in OTHER_WIN.findall(q)):
            continue                              # 다른 창의 /clear 를 청한 물음(「qa 창 /clear 해 주시면」) — 이 세션 /clear 가 답이 아니다
        title = t.get("text") or ""
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                bc.cmd_note(title, "답: 쳤음 — /clear(새로 시작 · 시작 훅이 닫음)", None, None)
            done.append(title[:40])
        except (SystemExit, Exception):
            pass
    return done


CLEAR_MARK = "비워져 새로 시작"   # 비움 알림 줄 표시 — 빈 창 알림 훅(tools/hook-idle-notify.py)이 같은 표시로 가른다


def clear_notice(root, sid):
    """/clear 뒤 그 세션이 비워졌다는 알림 줄을 logs/idle.log 에 남긴다 — 작업우선순위 읽기 훅이 늘 넣는다(깨우기 줄과 따로 · 세션이 스스로 보내는 것에 기대지 않음).
    세션 이름을 못 얻어도 폴더 이름으로 남긴다 · 작업우선순위 자신은 안 남긴다(읽는 쪽이 자기). 못 쓰면 조용히 지나간다."""
    import time
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("hook_main_copy_c", os.path.join(root, "tools", "hook_main_copy.py"))
        hm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hm)
        logs_root = hm.main_root(root) or root
    except Exception:
        logs_root = root
    name = _session(root) or ("이름 못 얻음 · 폴더 %s" % os.path.basename(os.getcwd()))
    if name == seat_names.seat_who("총관리", ("작업우선순위",)):
        return
    try:
        spec = importlib.util.spec_from_file_location("board_card_c", os.path.join(root, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        doc, _ = bc.read()
        n = "%d" % len(left_cards(root, bc, doc, bc.label_of(name)))
    except Exception:
        n = "못 셈"
    try:
        with open(os.path.join(os.environ.get("KJC_IDLE_LOGDIR") or os.path.join(logs_root, "logs"), "idle.log"), "a", encoding="utf-8") as f:   # 시험 손잡이(감싸개와 같음)
            f.write("%s %s %s(/clear) · 이어 갈 카드 %s — 알림만 [세션 %s]\n" % (time.strftime("%Y-%m-%d %H:%M"), name, CLEAR_MARK, n, sid or "?"))
    except Exception:
        return


NO_CARD_SKIP = seat_names.seat_all("참모", ("토론",)) + seat_names.seat_all("총관리", ("작업우선순위",))   # 담당 파일 못 읽으면 옛 이름 · 카드 0 장 /clear 에도 안 깨우는 창 — 대화 창 · 배분 자리 자신(다음 일을 청할 곳이 자기라서)


def idle_line(root, bc, n, how, sid):
    """/clear · 압축 뒤 진행 중 카드가 있으면 logs/idle.log 에 깨우기 줄 — 세션 밖 주기 작업(tools/wake-sessions.py)이 그 창을 깨우고,
    그 작업이 안 돌면 작업우선순위의 빈 창 알림 읽기(tools/hook-idle-notify.py)가 집는다 — 「이어 갈 카드가 남았으면 「없습니다」 로 끝내지 않는다」 4번.
    검수만 기다리는 카드(review)는 이어 갈 일이 없어 세지 않는다. 못 쓰면 조용히 지나간다."""
    import time
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("hook_main_copy", os.path.join(root, "tools", "hook_main_copy.py"))
        hm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hm)
        logs_root = hm.main_root(root) or root   # 깨우는 주기 작업은 개발 폴더 기록만 읽는다 — 어느 폴더 세션이든 그 한 곳에 적는다
    except Exception:
        logs_root = root
    try:
        name = bc.session_name() or "?"
        logs_dir = os.environ.get("KJC_IDLE_LOGDIR") or os.path.join(logs_root, "logs")   # 시험 손잡이 — 진짜 깨우기 기록에 시험 줄이 안 들게(감싸개와 같은 손잡이)
        with open(os.path.join(logs_dir, "idle.log"), "a", encoding="utf-8") as f:
            tail = "이어 갈 카드가 있음 · 후보 여쭐 일 아님" if n else "이어 갈 카드 없음 · 다음 일 청함"
            f.write("%s %s 새로 시작(%s) · 열린 카드 %d — 깨워 주십시오(%s) [세션 %s]\n"
                    % (time.strftime("%Y-%m-%d %H:%M"), name, "/clear" if how == "clear" else "압축", n, tail, sid or "?"))
    except Exception:
        return
    if how == "clear" and sid:
        # /clear 는 1분 주기를 기다리지 않고 몇 초 뒤 바로 깨운다(간격은 wake-sessions.py 의 NOW_STEP)
        # 떼어 띄운다 — 표준 입출력을 물려주면 Claude Code 가 그 작업이 끝날 때까지 이 훅을 기다린다
        import subprocess
        try:
            env = dict(os.environ, KJC_WAKE="send")
            env.pop("KJC_HOOK_MAIN", None)
            if os.environ.get("KJC_IDLE_LOGDIR"):     # 시험 손잡이 — 깨우기도 그 폴더 기록 · 잠금으로만 돌고 창에 안 넣음(qa 덧 09:10)
                env["KJC_WAKE_LOGDIR"] = os.environ["KJC_IDLE_LOGDIR"]
                env.pop("KJC_WAKE", None)
            subprocess.Popen([sys.executable, os.path.join(logs_root, "tools", "wake-sessions.py"), "--now", sid],
                             cwd=logs_root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
        except Exception as e:
            sys.stderr.write("깨우기 바로 띄우기 못 함 %s\n" % type(e).__name__)


def left_cards(root, bc, doc, label):
    """이어 갈 카드 — 셈은 이어 가기 훅(tools/hook-keep-going.py)의 left_cards 한 곳(기다림 · 뒤에 진행 · 홀딩은 안 셈). 못 읽으면 빈 목록."""
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("keep_going", os.path.join(root, "tools", "hook-keep-going.py"))
        kg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kg)
        return kg.left_cards(bc, doc, label)
    except Exception:
        return []


def open_work(root, src="", sid=""):
    """압축 · /clear 뒤 그 세션의 열린 일을 보드에서 넣는다 — 「받은 지시는 끝나거나 재권님이 거두실 때까지 보드에 살아 있다」
    (2026-11-11 지시 「응 만들어」). 압축 요약을 세션이 잘 쓰는 것에 기대지 않는다 — 카드가 원천이다.
    11-10 1분봉 — 답 없는 물음이 압축 뒤 짧은 꼴로도 안 떠 다음날 재권님이 찾으셨다."""
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(root, "tools", "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        label = bc.label_of(bc.session_name())
        if not label:
            print("[열린 일] 못 읽음 — 세션 이름을 못 얻었다. `python3 tools/board-card.py --mine --label <담당>` 으로 보십시오")
            return
        doc, _ = bc.read()                      # 못 보면 Unseen — 「못 볼 때는 막지 않는다」 와 같은 셈(1.5초 · 503 · 5xx)
        closed = close_clear_asks(bc, doc, label) if src == "clear" else []
        if closed:
            doc, _ = bc.read()
    except Exception as e:
        print("[열린 일] 못 읽음(%s) — 보드(8765)가 돌아오면 `python3 tools/board-card.py --mine` 으로 보십시오" % type(e).__name__)
        return
    rows, asks, after = [], [], []
    today = bc.today_of(bc.tasks(doc)) if hasattr(bc, "today_of") else None   # 오늘 우선 동안 다른 카드 물음은 세움(룰북 일하는 방식 「오늘 우선」 2번)
    held = 0
    for t in bc.tasks(doc):
        if bc.who_of(t) != label:
            continue
        col = t.get("column") or "todo"
        memo = t.get("memo") or ""
        title = (t.get("text") or "")[:70]
        if col in ("doing", "review"):
            rows.append("%s · %s" % (col, title))
        if col != "done":
            q = bc.open_question(memo)
            if q and today is not None and (bc.is_stood(t, today) if hasattr(bc, "is_stood") else t is not today):   # 세움 셈 한 곳 — 표 단 그날 · 표 전 물음만
                held += 1
                q = None
            if q:
                at = ""
                for ln in memo.split("\n"):
                    m = re.match(r"^\s*(\d{1,2}:\d{2})\s+묻는 중:", ln)
                    if m:
                        at = m.group(1)
                asks.append("%s「%s」 — 카드 「%s」" % ((at + " ") if at else "", q, title[:40]))
            ls = [x for x in memo.split("\n") if x.strip()]
            if col == "todo" and ls and "뒤에 진행:" in ls[-1]:
                after.append("%s — %s" % (title[:50], ls[-1].split("뒤에 진행:", 1)[1].strip()))
    if src in ("clear", "compact"):
        left = left_cards(root, bc, doc, label)
        if left or (src == "clear" and label not in NO_CARD_SKIP):
            idle_line(root, bc, len(left), src, sid)   # 카드 0 장 /clear 도 깨워 작업우선순위에 다음 일을 받게 한다 · 없으면 대기
    print("[열린 일 · %s] 보드에서 읽음 — 하던 일과 걸린 물음을 이것으로 잇는다" % label)
    try:                                   # 살아 있는 하위 작업자 허락 줄 — 비우기 · 압축 뒤에도 다시 실림(줄 선 일이 셋 아래면 도구가 거둠)
        live = bc.allow_live(label, doc) if hasattr(bc, "allow_live") else None
        if live:
            print("  · 하위 작업자 허락 살아 있음 — 하위를 띄울 때 지시문 첫 줄에 그대로: %s" % live)
    except Exception:                      # 허락 줄을 못 읽어도 열린 일은 그대로 낸다
        pass
    if label == getattr(bc, "LEDGER_OWNER", None):
        op, unf = bc.ledger_status(bc.tasks(doc))      # 말씀 장부 — 짝 없는 줄 · 안 끝난 할 일(문안 temp/개념정의-말씀장부.md 6번)
        if op or unf:
            print("  [말씀 장부] 짝 없는 말씀 %d · 안 끝난 할 일 %d — `python3 tools/board-card.py --ledger` · 짝은 `--pair <번호> \"<짝>\"`" % (len(op), len(unf)))
            for n, l in op[:3]:
                print("    · " + l[:120])
            for u in unf[:3]:
                print("    · " + u)
    for c in closed:
        print("  · /clear 청함 물음을 닫음(답: 쳤음) — 카드 「%s」" % c)
    if held:
        print("  · 세운 물음 %d — 오늘 우선 「%s」 동안 다시 내지 않는다(끝줄은 「지금 답하실 것은 없습니다」 · 룰북 일하는 방식 「오늘 우선」 2번)" % (held, (today.get("text") or "")[:30]))
    if not (rows or asks or after):
        print("  · 열린 카드 · 걸린 물음 없음")
        return
    for r in rows[:8]:
        print("  · " + r)
    if len(rows) > 8:
        print("  · … 외 %d장 — `python3 tools/board-card.py --mine`" % (len(rows) - 8))
    for a in after[:5]:
        print("  · 뒤에 진행: " + a)
    if asks:
        print("  답 없는 물음(앞 시각은 날짜 없이 시각만 — 메모에 날짜가 없다 · 오늘인지 며칠 전인지는 `python3 tools/board-stale.py` 로 본다)")
        print("  — **자기 기록에서 답이 있었는지 먼저 본다.** 있었으면 `--answer` 로 닫고 안 올린다 ·"
              " 없으면 ▶ 로 다시 내지 않고 끝을 위아래 「────」 줄 사이 「답 기다림(HH:MM · 카드 <제목 일부>) — <물음 한 줄>」(HH:MM 은 처음 여쭌 시각을 date 로 잰 숫자)(▶ 없이)로 둔다(짧은 꼴은 재권님이 다른 이야기를 하신 뒤 첫 턴 한 번만 · 다시 내면 답 끝 훅이 막는다) ·"
              " 물음 안의 커밋 번호는 일 이름으로 바꿔 옮긴다(Stop 훅 hook-hash 가 막는다)")
        for a in asks[:5]:
            print("  · " + a)
        if len(asks) > 5:
            print("  · … 외 %d개" % (len(asks) - 5))


if __name__ == "__main__":
    sys.exit(main())
