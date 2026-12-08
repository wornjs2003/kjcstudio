#!/usr/bin/env python3
# 우리말 이름: 지도 뽑기
"""룰 · 플레이북 md 파일 머리에 절 목록(지도)을 뽑아 넣는다 — 재권님 「플레이북이나 md 파일은 지도화 해야해」 · (가) 「가로 하고」(2026-12-08 18:1x).

    python3 tools/rule_map.py <파일> …              지도를 뽑아 넣는다(있으면 바꾼다)
    python3 tools/rule_map.py --check <파일> …      지도가 본문과 같은가 — 0 같음 · 1 낡음 · 2 못 읽음 · 지도 없음(처음엔 알리기만 · 막기는 qa 시뮬 뒤)
    python3 tools/rule_map.py --section "<절 제목 일부>" <파일>   그 절의 offset · limit — 읽기 도구(Read)에 그대로 넣는다
    python3 tools/rule_map.py --list <파일>         뽑힌 절 목록과 쉬운 말 줄 · 「쉬운 말로」 가 없어 굵은 줄로 대신한 절 수

같은 값 한 곳의 예외 — 지도 안 제목 · 쉬운 말 줄은 본문의 복제다. 이 도구만 쓰고 --check 가 어긋남을 잡으므로 둔다.
지도 안은 본문이 아니다 — 룰 문서 훅 · 문장 대조 · 룰 책 뽑기 · 절 찾기는 MAP_START ~ MAP_END 사이를 건너뛴다(strip_map 하나를 부른다).
절 경계는 한 셈이다 — 「##~#### 머리줄부터 같거나 높은 머리줄 앞까지」(코드 울타리 안 · 지도 안은 머리줄로 안 셈). 쪼갤 때(나)도 이 셈 그대로 자른다.
"""
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAP_START = "<!-- 지도 시작 · tools/rule_map.py 가 뽑는다 — 손으로 고치지 않는다 -->"
MAP_END = "<!-- 지도 끝 -->"
HEAD_RE = re.compile(r"^(#{2,4}) (.+?)\s*$")
PLAIN_MARK = "**쉬운 말로"
PLAIN_MAX = 120  # 지도 한 줄에 싣는 쉬운 말 글자 수 상한
REGEN_HINT = "python3 tools/rule_map.py {path} 로 다시 뽑으십시오"


def strip_map(lines):
    """지도 덩어리(표지 포함)를 뺀 줄 목록과, 빠진 자리(시작 줄 번호 · 빠진 줄 수)를 돌려준다."""
    if MAP_START not in lines:
        return list(lines), None
    a = lines.index(MAP_START)
    b = lines.index(MAP_END, a) if MAP_END in lines[a:] else a
    if b + 1 < len(lines) and not lines[b + 1].strip():
        b += 1  # 지도 뒤 빈 줄 하나도 지도 몫(render 가 넣는다)
    return lines[:a] + lines[b + 1:], (a, b - a + 1)


PLAIN_SCAN = 12  # 쉬운 말 줄은 절 머리(첫 번호 줄 앞 · 이 줄 수 안)에서만 찾는다 — 더 아래 것은 그 절 안 다른 룰 것이다(qa 18:4x)


def _plain(body):
    for k, x in enumerate(body):
        if k >= PLAIN_SCAN or re.match(r"^\d+(?:-\d+)?\.\s", x):
            break
        if x.startswith(PLAIN_MARK):
            return x.replace("**", "").split("—", 1)[-1].strip(), True
    return "", False  # 「쉬운 말로」 줄이 없으면 제목만 — 다른 굵은 줄로 대신하면 뜻 없는 줄이 뽑힌다(12-08 재권님 물음 뒤)


def sections(lines):
    """지도 밖 본문에서 절을 센다 — [(제목, 단, 시작 줄 0부터, 끝 줄 다음, 쉬운 말, 쉬운 말로 줄이었나)]."""
    heads, fence, in_map = [], False, False
    for i, x in enumerate(lines):
        if x == MAP_START:
            in_map = True
        if in_map:
            in_map = x != MAP_END
            continue
        if x.startswith("```"):
            fence = not fence
            continue
        m = None if fence else HEAD_RE.match(x)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    out = []
    for k, (i, lv, title) in enumerate(heads):
        j = next((a for a, b, _ in heads[k + 1:] if b <= lv), len(lines))
        sub = next((a for a, _, _ in heads[k + 1:]), j)
        plain, real = _plain(lines[i + 1:sub])
        out.append((title, lv, i, j, plain, real))
    return out


def _insert_at(lines):
    """지도 넣을 자리 — 첫 # 머리줄 다음 첫 빈 줄 뒤(머리 문단 뒤). 없으면 맨 위."""
    if not lines or not lines[0].startswith("# "):
        return 0
    for i in range(1, len(lines)):
        if not lines[i].strip():
            nxt = next((j for j in range(i + 1, len(lines)) if not lines[j].strip()), None)
            if i + 1 < len(lines) and not lines[i + 1].startswith("#") and nxt:
                return nxt + 1  # 머리 문단이 둘이면(옮김 출처 줄) 그 뒤
            return i + 1
    return len(lines)


def render(lines):
    """지도를 넣은 새 줄 목록. 줄 자리는 지도를 넣은 뒤의 줄 번호(1부터)다."""
    body, _ = strip_map(lines)
    at = _insert_at(body)
    secs = sections(body)
    if not secs:
        return body  # 절이 없으면 지도도 없다
    size = len(secs) + 3  # 표지 둘 + 빈 줄 하나
    block = [MAP_START]
    for title, lv, i, j, plain, _ in secs:
        a, b = i, j
        a += size if a >= at else 0
        b += size if b > at else 0
        pad = "  " * (lv - 2)
        tail = f" — {plain[:PLAIN_MAX]}" if plain else ""
        block.append(f"{pad}- {title} · 줄 {a + 1}~{b}{tail}")
    block += [MAP_END, ""]
    return body[:at] + block + body[at:]


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def _write(path, lines):
    import os
    tmp = path + ".rule_map.tmp"  # 통째로 쓸 때는 임시 파일 + os.replace(기억 「io.open 이 검사 전에 파일을 비운다」)
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    os.replace(tmp, path)


def find_section(lines, needle):
    """제목 일부로 절을 찾아 (offset 1부터, limit) — 없으면 None · 여럿이면 첫 것."""
    for title, _, i, j, _, _ in sections(lines):
        if needle in title:
            return i + 1, j - i
    return None


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    mode = argv[0] if argv[0].startswith("--") else "--write"
    args = argv[1:] if mode != "--write" else argv
    if mode == "--section":
        needle, path = args[0], args[1]
        hit = find_section(_read(path), needle)
        if not hit:
            print(f"못 찾음 — {path} 에 「{needle}」 든 절 제목 없음")
            return 1
        print(f"offset {hit[0]} limit {hit[1]}")
        return 0
    rc = 0
    for path in args:
        try:
            lines = _read(path)
        except OSError as e:
            print(f"못 읽음 {path} — {e}")
            rc = 2
            continue
        if mode == "--list":
            secs = sections(lines)
            weak = [s for s in secs if not s[5]]
            for title, lv, i, j, plain, real in secs:
                print(f"{'  ' * (lv - 2)}{title} · 줄 {i + 1}~{j} · {'쉬운 말' if real else ('굵은 줄' if plain else '없음')}: {plain[:60]}")
            print(f"— 절 {len(secs)} · 「쉬운 말로」 없이 대신한 절 {len(weak)}")
        elif mode == "--check":
            if MAP_START not in lines:
                print(f"지도 없음 {path} — 「같음」 이 아니다(못 잼)")
                rc = 2
            elif render(lines) != lines:
                print(f"지도 낡음 {path} — " + REGEN_HINT.format(path=path))
                rc = max(rc, 1)
        else:
            new = render(lines)
            if new != lines:
                _write(path, new)
                print(f"지도 넣음 {path} — 절 {len(sections(new))}")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
