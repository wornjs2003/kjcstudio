/* ==========================================================================
   KJC Studio · 프로젝트 보드 — 설정
   ── 칼럼, 카테고리, 기본 할 일 세트를 여기서 고칩니다.
   ── 저장 후 브라우저 새로고침하면 바로 반영됩니다.

   주의: id 는 저장 키로 쓰입니다.
         기존 id 를 바꾸면 그 칼럼/카테고리에 있던 카드가 갈 곳을 잃습니다.
         새로 만들 때는 새 id 를 쓰세요.
   ========================================================================== */

/* 보드 칼럼 — 왼쪽부터 순서대로 놓입니다
   tone : 제목을 감싸는 배지 색 (neutral 회색 · accent 파랑 · warn 주황 · done 초록)
          색 자체는 theme.css 에서 고칩니다 */
const COLUMNS = [
  { id: "todo",   label: "할 일",  tone: "neutral" },
  { id: "doing",  label: "진행중", tone: "accent"  },
  { id: "review", label: "검수중", tone: "warn"    },
  { id: "done",   label: "완료",   tone: "done"    }
];
/* 「검수중」 은 2026-09-30 지시로 넣었습니다 — "완료 앞에 검수라고 하나 더",
   그 뒤 "검수중 창하나만 더 넣고하면 댈듯" 으로 이름이 정해졌습니다.
   **`id` 는 `review` 그대로입니다** — 데이터의 `column` 값이 그것을 씁니다.
   「주식 작업은 두 세션이 검수한다」 가 룰인데 보드에 그 자리가 없었습니다.

   `tone` 은 **주황(`warn`)** 입니다 (2026-10-03 재권님 「응 해줘」 · 개발1 시안).
   전에는 「할 일」 과 같은 `neutral` 이라 두 칸이 같아 보였습니다. 색은
   `theme.css` 에 이미 있던 `--pj-warn` · `--pj-warn-faint` 를 써서 그 파일은
   건드리지 않았습니다.

   ⚠️ 칼럼을 더하면 요약의 「진행중」 에 들어갑니다 — `updateSummary()` 가
   「가운데 칸들」 을 세기 때문이고, 주석에 그렇게 적혀 있어 의도대로입니다. */

/* 작업 카테고리 — 카드 위쪽 색 띠로 표시됩니다
   색은 theme.css 에 정의된 값을 가져다 씁니다 (색 자체는 theme.css 에서 고치세요) */
const CATEGORIES = [
  { id: "3d-modeling",     label: "3D Modeling",       color: "var(--pj-cat-3d)" },
  { id: "ai-work",         label: "AI Work",           color: "var(--pj-cat-ai)" },
  { id: "web-interactive", label: "Web · Interactive", color: "var(--pj-cat-web)" },
  { id: "branding",        label: "Branding",          color: "var(--pj-cat-branding)" },
  { id: "etc",             label: "기타",               color: "var(--pj-cat-etc)" }
];

/* 업무 분류 — 카드 맨 위의 **글자 없는 색 막대**로 나옵니다 (2026-09-30 지시)
     "라벨 위에 약간 색이 있어서 잡고 이동가능하는 느낌과 거기에 누가하는지
      어떤일인지 넣을수 있는거"

   지금은 카드 글의 **첫 대괄호**에서 읽습니다 — `[백엔드] [주식] …` 의 앞엣것.
   `개념정의` 가 나중에 그것을 필드로 옮기기로 되어 있고, 그때 이 표는 그대로
   쓰입니다.

   ⚠️ **색 이름이 뜻과 안 맞습니다.** `--pj-cat-3d` 는 원래 3D 모델링 자리이고
   `--pj-cat-etc` 는 「기타」 자리입니다. `theme.css` 는 **네 구역이 함께 쓰는
   파일**이라 중립 이름(`--pj-tag-*`)을 새로 만들려면 먼저 알려야 합니다.
   그래서 **지금은 있는 값을 가져다 씁니다** — 색을 직접 박지는 않았습니다.

   **여섯째(「도구」)는 2026-10-03 에 옅은 파랑으로 정했습니다**(아래 줄 주석).
   ⚠️ **일곱째가 생기면 색이 정말 모자랍니다** — 그때는 `theme.css` 에 중립 이름
   (`--pj-tag-*`)을 만드는 것부터 여쭙니다. */
const WORK_TAGS = [
  { id: "백엔드",    color: "var(--pj-cat-3d)"       },
  { id: "룰·문서",   color: "var(--pj-cat-ai)"       },
  { id: "차트·모달", color: "var(--pj-cat-web)"      },
  { id: "화면",      color: "var(--pj-cat-branding)" },
  { id: "보드",      color: "var(--pj-cat-etc)"      },
  /* 여섯째 (2026-10-03) — 재권님 「니가 하고싶은 색으로 해」 → 창구가 옅은 파랑을 골랐다.
     `--pj-cat-*` 다섯을 다 써서 남은 값 중 고름 — 빨강은 「아직 안 정해진 자리」 표시와
     겹치고, 새 색은 `theme.css`(네 구역 공용)를 건드려야 해서 뺐다. 「백엔드」 의 진한
     파랑과는 밝기로 갈린다. */
  { id: "도구",      color: "var(--pj-accent-light)" }
];

/* 담당 — 카드 오른쪽 아래의 **한 글자 동그라미**로 나옵니다.
   카드 글의 **둘째 대괄호**에서 읽습니다.

   **목록을 여기 두지 않습니다.** 세션 이름을 적으면 `CLAUDE.md` 의 「세션 역할
   분담」 표와 **복제**가 되어, 세션이 바뀔 때 두 곳을 고쳐야 합니다
   (「같은 값은 한 곳에만 둔다」). 대신 **이름에서 색을 계산**합니다 — 같은
   이름이면 늘 같은 색이고 목록이 필요 없습니다.

   한 글자는 **끝이 숫자면 그 숫자**, 아니면 첫 글자입니다 —
   `개발1` → `1` · `개념정의` → `개`. 2026-09-30 기준 주·개·재·1·미 다섯이
   안 겹칩니다. ⚠️ 세션이 늘면 겹칠 수 있고, 그때 재권님이 정하실 자리입니다. */
const WHO_COLORS = [
  "var(--pj-accent)", "var(--pj-done)", "var(--pj-danger)",
  "var(--pj-cat-ai)", "var(--pj-cat-branding)"
];

/* 기본 작업 세트 — 프로젝트에서 "기본 세트" 를 누르면 할 일 칸에 한 번에 들어갑니다 */
const TODO_TEMPLATE = [
  "레퍼런스 정리",
  "견적 발송",
  "1차 시안 작업",
  "클라이언트 피드백 반영",
  "최종 납품"
];

/* 마감 임박 기준 (일) — 이 안에 들면 주황색으로 표시됩니다 */
const DUE_SOON_DAYS = 7;

/* 룰 책 — 왼쪽 프로젝트 갈래(카테고리) 나무 (2026-12-04 재권님 「우선 페이지랑 카토고리만 먼저 만들라고해」 · projects/rules.html 이 읽는다)
   이름 · 차례는 재권님이 정하신 그대로다(개념정의 시안 temp/개념정의-룰책보드.html · 12-03 「응 이렇게 해줘」) — 바꿀 일은 재권님께 여쭌다.
   parent 가 있으면 그 갈래의 아래 줄이다. id 는 뒤 카드(업무 카드 잇기)가 열쇠로 쓴다 — 바꾸면 잇기가 끊긴다.
   어느 업무 · 룰이 어느 갈래에 드는지(경로 · 낱말)는 아직 여기 없다 — 뒤 카드 몫. */
const RULEBOOK_PROJECTS = [
  { id: "base",        parent: null,   title: "총칙" },   /* 전체의 가장 기본 md 가 드는 곳(재권님 12-04 11:2x 「홈페이지 로그인 위로 하나 더」 · 이름은 재권님 「니가정해」 → 개념정의가 정함) */
  /* 총칙 아래 기둥 넷 — 차례는 재권님이 정하신 그대로(12-04 토론 창 「총칙 아래 첫 갈래가 보고」 · 틀은 「틀부터 만들어서 넣어」).
     doc 는 그 갈래가 보여 줄 룰 문서(CLAUDE.md) 절 제목이다 — 글은 여기 베끼지 않는다. null 이면 아직 문안이 없는 기둥. */
  { id: "base-report", parent: "base", title: "보고",      doc: "총칙 — 보고" },
  { id: "base-code",   parent: "base", title: "코딩 기본", doc: "총칙 — 코딩 기본" },
  { id: "base-screen", parent: "base", title: "화면",      doc: "총칙 — 화면" },
  { id: "base-plan",   parent: "base", title: "기획",      doc: null },
  { id: "base-org",    parent: "base", title: "조직도",    doc: "총칙 — 조직도" },
  { id: "base-ref",    parent: "base", title: "참고",      doc: "총칙 — 참고 · 더김장철 업무 가이드라인 · 더김장철 하네스" },
  { id: "login",      parent: null,   title: "홈페이지 로그인" },
  { id: "hold",        parent: null,   title: "Holdings" },
  { id: "hold-home",   parent: "hold", title: "홈 — 차트 · 순위 · 지도" },
  { id: "hold-stock",  parent: "hold", title: "종목 · 모달" },
  { id: "hold-daily",  parent: "hold", title: "데일리 분석" },
  { id: "hold-news",   parent: "hold", title: "종목 뉴스 · 공시" },
  { id: "hold-review", parent: "hold", title: "주식 회고" },
  { id: "ins",         parent: null,   title: "Insight" },
  { id: "ins-strat",   parent: "ins",  title: "투자전략 · 단타 판" },
  { id: "ins-market",  parent: "ins",  title: "시황" },
  { id: "ins-news",    parent: "ins",  title: "뉴스 분석" },
  { id: "ins-ind",     parent: "ins",  title: "산업 분석" },
  { id: "ins-stock",   parent: "ins",  title: "종목분석 · 리포트" },
  { id: "home",        parent: null,   title: "첫 화면 — KJC 메인" },
  { id: "proj",        parent: null,   title: "Projects 보드" },
  { id: "api",         parent: null,   title: "API 보드" },
  { id: "dbg",         parent: null,   title: "Debugging" },
  { id: "aiw",         parent: null,   title: "AI Work" },
  { id: "srv",         parent: null,   title: "서버 — 받기 · 알림" },
  { id: "tool",        parent: null,   title: "도구 · 훅 · 룰" },
  /* 맨 아래 — 룰이 아니라 룰을 만들 때 대 본 문서(재권님 12-08 09:40 「룰책 맨 하위에 참고 라고 만들고 거기에 이거 넣어놔」).
     목록은 data/rulebook-refs.json 한 곳 → RULEBOOK_DOCS.referenceDocs 로 뽑혀 온다. 여기 베끼지 않는다. */
  { id: "ref",         parent: null,   title: "참고",  refs: true }
];
