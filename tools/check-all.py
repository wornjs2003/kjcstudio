#!/usr/bin/env python3
"""합칠 수 없는 복제를 한 번에 대조한다.

    python tools/check-all.py      전부 맞으면 0, 하나라도 어긋나면 1

같은 값이 두 곳 이상에 적혀 있는데 언어·실행 환경이 달라 합칠 수 없는 것들이
있다. 어긋나도 오류가 안 나고 화면은 멀쩡해 보인다. 값을 고쳤으면 이것을 돌린다.

룰 「같은 값은 한 곳에만 둔다」 참조.
"""
import os
import subprocess
import sys

# 윈도우 콘솔은 기본이 cp949 라 '—' 같은 글자에서 죽는다.
# 출력만 UTF-8 로 바꾼다 (holdings/tools/check-theme-sync.py 와 같은 처리).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))

# 네 도구는 holdings/tools/ 에 있다 (2026-09-17 지시). 보는 대상이 전부
# holdings 안이라 그 구역 세션이 들도록 옮겼다. 훅도 경로로 레인을 가르므로
# 그 자리에 있어야 주식페이지_개발 것으로 잡힌다.
CHECKS = [
    ("색 (theme.css ↔ theme.js)",        "../holdings/tools/check-theme-sync.py"),
    ("관심종목 (세 곳)",                  "../holdings/tools/check-watchlist-sync.py"),
    ("지표 (chart.js ↔ signal_watch.py)", "../holdings/tools/check-indicators.py"),
    ("룰 책 (CLAUDE.md ↔ rulebook-docs.js)", "rulebook-extract.py", "--check"),   # 2026-12-04 — 뽑아 둔 원칙 표가 룰 문서보다 낡았나
]


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import load_gate
    if load_gate.heavy_head("check-all"):
        return 2
    failed = []
    for label, script, *args in CHECKS:
        path = os.path.join(HERE, script)
        print("─" * 62, flush=True)
        print("■ " + label)
        # 자식 출력이 먼저 나와 머리글과 순서가 뒤집힌다. 여기서 흘려보낸다
        sys.stdout.flush()
        if not os.path.exists(path):
            print("  건너뜀 — %s 가 없습니다" % script)
            continue
        r = subprocess.run([sys.executable, path, *args])
        if r.returncode != 0:
            failed.append(label)

    print("─" * 62)
    if failed:
        print("어긋난 곳: " + " · ".join(failed))
        return 1
    print("전부 일치합니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
