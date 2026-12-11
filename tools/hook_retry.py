# -*- coding: utf-8 -*-
"""Stop 훅이 막을 때 글 끝에 붙이는 한 줄 — 다섯 훅(한국어 · 커밋 번호 · 확인란 · 주소 꼴 · 읽기 쉬움)이 함께 읽는다.

재권님 「이거 하고 똑같이 말하지 말고 말하기전에 훅 읽고 한번만 해주면 안되나?」 → 「다른세션도 다 그렇게 말하던데」(2026-12-01 16:1x) ·
「좋은 방법으로 해줘」(16:2x). 막힌 글도 재권님 화면에 보이므로(12-01 재권님 창에서 확인) 다시 내는 글은 고친 줄만이다.
룰 「재권님께 여쭙는 글은 읽기 쉽게」 6번. 글은 이 한 곳에만 둔다(「같은 값은 한 곳에만 둔다」).
"""

NOTE = ("\n앞 글은 재권님 화면에 이미 보입니다 — 통째로 다시 쓰지 말고 걸린 줄만 고쳐 짧게 내십시오. "
        "끝줄(막힌 글에 ▶ 가 이미 있었으면 그 물음도 · 걸린 물음뿐이어도 위아래 「────」 줄 사이에 「답 기다림(HH:MM · 카드 <제목 일부>) — <물음 한 줄>」(HH:MM 은 처음 여쭌 시각을 date 로 잰 숫자)(▶ 없이 · 막힌 글에 ▶ 가 없었던 새 물음만 ▶ 확인란 전문) · 없으면 「지금 답하실 것은 없습니다」)은 꼭 붙이고, ▶ 가 가리키는 명령 · 주소 줄도 함께 냅니다. 다른 세션 메시지 · 작업 알림에 답한 턴에는 걸린 ▶ 를 다시 붙이지 않습니다.")


def log_block(reason):
    """막은 것을 logs/hook-blocks.log 에 한 줄(시각 · 훅 파일 · 세션 기록 · 까닭 앞 80자) — 매일 점검이 센다(하네스 ⑤ · 2026-12-08).
    쓰기 실패는 조용히 — 막는 일을 막지 않는다."""
    try:
        import datetime, os, sys
        import subprocess
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # 어느 폴더(세션 워크트리)에서 막혀도 개발 폴더 logs/ 한 곳에 — 공용 .git 의 위 폴더(qa 시뮬 12-08 · 다섯 폴더를 못 세던 것)
        try:
            common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=here,
                                    capture_output=True, text=True, timeout=3).stdout.strip()
            root = os.path.dirname(common) if common.endswith(".git") else here
        except Exception:
            root = here
        if os.environ.get("KJC_IDLE_LOGDIR"):
            root = None                     # 시험 손잡이 — 기록은 그 폴더에(다른 훅 · 감싸개와 같은 손잡이 · 구멍 21)
        hook = os.path.basename(sys.argv[0] or "?")
        sess = "-"
        f = sys._getframe(1)
        while f is not None:                # 훅이 읽은 입력(data · session_id)을 부른 쪽 지역 변수에서 — 환경에는 없다(qa 시뮬 12-08)
            d = f.f_locals.get("data")
            if isinstance(d, dict) and d.get("session_id"):
                sess = str(d["session_id"])[:8]
                break
            f = f.f_back
        line = "%s\t%s\t%s\t%s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), hook, sess,
                                     " ".join(str(reason).split())[:80])
        logs = os.environ["KJC_IDLE_LOGDIR"] if root is None else os.path.join(root, "logs")
        os.makedirs(logs, exist_ok=True)
        with open(os.path.join(logs, "hook-blocks.log"), "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def where(reason):
    """막는 글이 「…」 로 가리킨 절이 룰북(.claude/playbook/*.md)에 있으면 그 자리 한 줄 — 루트엔 제목 · 쉬운 말뿐이라
    걸린 순간 본문을 열게(2026-12-08 「저장해서 거기를 바라보게」 뒤 작업우선순위 짚음 — 가리킴만이면 안 읽는다). 못 찾으면 빈 글."""
    try:
        import glob, os, re
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        heads = []      # (찾을 글, 파일, 그 글을 품은 절 제목) — 절 제목과 절 안 굵은 줄(「주소는 백틱으로 감싼다」 같은 · qa 18:11 짚음) 둘 다
        norm = lambda t: t.strip().replace("`", "").replace("**", "")
        for f in sorted(glob.glob(os.path.join(here, ".claude", "playbook", "*.md"))) + sorted(glob.glob(os.path.join(here, ".claude", "rules", "*.md"))):   # 총칙 표 둘이 경로 룰로 감(12-08 18:15)
            rel, sec = os.path.relpath(f, here), ""
            for ln in open(f, encoding="utf-8"):
                if ln.startswith("#"):
                    sec = norm(ln.lstrip("#"))
                    heads.append((sec, rel, sec))
                elif ln.startswith("**") and sec:
                    heads.append((norm(ln), rel, sec))
        out = []
        for q in re.findall(r"「([^」]{4,})」", reason):
            q = q.replace("`", "").strip()
            for h, f, sec in heads:
                name = sec if h != sec else q
                if h.startswith(q) and (f, name) not in out:
                    out.append((f, name))
                    break
        return "".join("\n본문 — `%s` 「%s」 를 읽기 도구(Read)로 여십시오." % (f, q) for f, q in out[:2])
    except Exception:
        return ""


def add(reason):
    log_block(reason)
    try:                                   # 룰 글 속 열쇠를 지금 이름으로(담당 이름 읽기 fill · 이름 열쇠 계획 끼우는 자리 3)
        import seat_names
        reason = seat_names.fill(reason)
    except Exception:          # 안내 글 재료라 막지 않음
        pass
    return reason + where(reason) + NOTE
