#!/usr/bin/env python3
# 우리말 이름: 단타 밤 검증
"""밤 한 번 단타 판 검증 — 그날 메인(main)에 올라간 단타 고침이 있으면 중간서버(8767)에 단타 판 검증 도구를 한 번 돌리고,
끝 한 줄(통과 · 걸림 · 못 잼)을 카드 「단타 판 검증 장치」 에 남긴다. 그날 단타 커밋이 없으면 안 돈다.

    python3 tools/dt30-night.py            그날 단타 커밋이 있으면 돌림
    python3 tools/dt30-night.py --force    커밋이 없어도 돌림(시험)

부르는 손 — 깨우기 주기 작업 once_after(23:00 뒤 그날 한 번 · 밤 창 22:00 ~ 02:30 안 · 02:30 서버 백업과 안 겹침).
부르는 서버 — 8767 하나(8765 · 8764 안 부름). 무거운 일 머리 부하 셈은 검증 도구가 부른다.
낮 단타 고침은 검수로 올리고 밤 검증은 뒤에 본다 · 걸리면 다음 날 고칠 일 — 룰북 자리와서버 「맥미니 부하 기준」 5번.
"""
import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PORT = 8767                       # 중간서버 — 그날 합친 단타 고침이 다 있는 자리
LIMIT_MIN = 180                   # 밤 재생 끝(분) — 23:00 에 띄우면 02:00 안에 끝남(02:30 백업 앞)
GRACE_MIN = 20                    # 검증 도구가 제 끝 시각을 넘길 때 기다려 주는 분 — 그 뒤 끊고 못 잼
CARD = "단타 판 검증 장치"
DT30_PATHS = ["*dt30*", ":(exclude)tools/*"]   # 단타 고침으로 세는 경로 — 셈 파일 · 서버 · 화면(이름에 dt30) · 이 감싸개 같은 도구는 뺌
STAGING_DIR = os.environ.get("KJC_STAGING_DIR", "/Users/kjc/work/kjc-staging")   # 중간서버 폴더 — 루트 「무엇이 어디에 있나」 표 · 8767 이 내는 코드와 같은 자리
CHECK = os.path.join(STAGING_DIR, "company-setup", "tools", "check-dt30-board.py")   # 검증 도구는 메인 홀딩이라 개발 폴더에 없음 — 중간서버 판을 부름


def todays_dt30_commits():
    """그날 main 에 들어온 단타 커밋(해시 줄) · git 을 못 읽으면 None."""
    try:
        r = subprocess.run(["git", "-C", ROOT, "log", "main", "--since=midnight", "--format=%h"] + ["--"] + DT30_PATHS,
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return [x for x in r.stdout.split() if x] if r.returncode == 0 else None


def card_line(text):
    subprocess.run([sys.executable, os.path.join(HERE, "board-card.py"), CARD, text], capture_output=True, text=True, timeout=60)


def main():
    commits = todays_dt30_commits()
    if commits is None:
        card_line("밤 검증 — 못 잼 · 그날 단타 커밋을 못 셈(git)")
        return 2
    if not commits and "--force" not in sys.argv:
        print("밤 검증 — 그날 단타 커밋 0 · 안 돌림")
        return 0
    if not os.path.exists(CHECK):
        card_line("밤 검증(커밋 %s) — 못 잼 · 검증 도구 없음(%s)" % (" ".join(commits) or "없음 · 시험", CHECK))
        return 2
    try:
        r = subprocess.run([sys.executable, CHECK, "--port", str(PORT), "--limit-min", str(LIMIT_MIN),
                            "--out", os.path.join(ROOT, "temp")], capture_output=True, text=True,
                           timeout=(LIMIT_MIN + GRACE_MIN) * 60)
    except subprocess.TimeoutExpired:
        card_line("밤 검증(커밋 %s) — 못 잼 · 검증 도구가 %d분 안에 안 끝남" % (" ".join(commits) or "없음 · 시험", LIMIT_MIN + GRACE_MIN))
        return 2
    out = r.stdout + r.stderr
    one = next((l for l in reversed(out.splitlines()) if l.startswith("단타 판 검증 한 줄")), "단타 판 검증 한 줄 — 못 잼 · 끝 줄 없음")
    where = next((l for l in out.splitlines() if l.startswith("결과 — ")), "")
    card_line("밤 검증(커밋 %s) — %s%s · 종료 %d" % (" ".join(commits) or "없음 · 시험", one.split("—", 1)[-1].strip(),
                                              (" · " + where) if where else "", r.returncode))
    print(one)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
