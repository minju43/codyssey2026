# 개발자 포트폴리오 웹사이트

외부 프레임워크나 라이브러리 없이 순수 HTML5, CSS3, JavaScript(ES6+)만으로 구현한 반응형 포트폴리오 웹사이트입니다.  
**"사용자 이벤트 → 상태 변경 → DOM 렌더링"** 흐름을 명확히 설계하고, GitHub API 비동기 호출 시 발생하는 로딩·성공·에러·빈 상태를 직접 처리하는 데 초점을 맞추었습니다.

## 배포 URL
- **GitHub Pages:** [https://minju43.github.io/codyssey2026/portfolio/](https://minju43.github.io/codyssey2026/portfolio/)

## 사용 기술
- **Markup:** HTML5 (Semantic Tags, ARIA 접근성)
- **Style:** CSS3 (CSS Variables, Flexbox, Grid, Mobile-First Responsive)
- **Script:** Vanilla JavaScript (ES6+, Fetch API, Intersection Observer, LocalStorage)
- **External:** GitHub REST API, Formspree, Font Awesome, Google Fonts

---

## 폴더 구조 및 파일별 역할
```text
portfolio/
├── index.html          # 시맨틱 마크업 기반 페이지 구조 및 접근성(ARIA, label) 정의
├── README.md           # 프로젝트 설계 의도, 기준값, 스크린샷 문서화
├── css/
│   └── style.css       # CSS 변수 토큰, 모바일 퍼스트 반응형 레이아웃, 다크모드 스타일링
├── js/
│   └── main.js         # 중앙 상태(state) 관리, 이벤트 위임, GitHub API 비동기 통신 및 DOM 렌더링
└── images/             # 프로필 사진 및 데스크톱/모바일/다크모드 스크린샷 리소스
```

---

## 설계 의도 및 핵심 구현 내용

### 1. 시맨틱 태그 선택 기준 (HTML)

| 태그 | 적용 영역 | 선택 이유 |
| :--- | :--- | :--- |
| `<header>` | 상단 고정 바 | 페이지의 도입부이자 로고·네비게이션을 담는 대표 헤더 영역 명시 |
| `<nav>` | 메인 메뉴 | 주요 섹션으로 이동하는 앵커 링크 집합임을 보조기기에 전달 |
| `<main>` | 전체 본문 | 페이지의 핵심 콘텐츠 영역을 1회만 감싸 헤더·푸터와 명확히 구분 |
| `<section>` | Hero, About, Skills, Projects, Contact | 각기 독립된 주제(제목 `<h2>` 포함)를 가진 논리적 구획 분리 |
| `<article>` | 기술 스택 카드, GitHub 프로젝트 카드 | 개별적으로 떼어내도 하나의 완결된 정보 단위가 되는 카드 콘텐츠 표현 |
| `<footer>` | 하단 바 | 저작권 표시 및 외부 소셜(GitHub) 링크 등 문서 하단 메타 정보 영역 |

### 2. CSS 설계: 모바일 퍼스트, 변수 토큰, Flexbox vs Grid
* **모바일 퍼스트 선택 이유:** 모바일 환경을 기본 스타일로 먼저 정의하고 `min-width` 미디어 쿼리로 확장함으로써, 저사양 모바일 기기가 불필요한 데스크톱 스타일을 덮어쓰는 비용을 줄이고 점진적 향상(Progressive Enhancement)을 구현했습니다.
* **브레이크포인트별 레이아웃 변화:**

| 구간 | 기준 너비 | 주요 레이아웃 변화 |
| :--- | :--- | :--- |
| **모바일 (기본)** | `~ 767px` | 햄버거 버튼 노출, 네비게이션 세로 드롭다운, About 1단 배치, Footer 세로 정렬 |
| **태블릿** | `768px ~ 1023px` | 햄버거 버튼 숨김 및 가로 네비게이션 전환, About 2단(`240px 1fr`) 배치, Footer 가로 정렬 |
| **데스크톱** | `1024px ~` | 섹션 상하 여백(`6rem`) 및 Hero/섹션 타이틀 폰트 크기 확대 |

* **CSS 변수 토큰 분류 (`:root` / `[data-theme="dark"]`):**
  * **색상(Color):** `--bg-primary`, `--bg-secondary`, `--bg-card`, `--text-primary`, `--text-secondary`, `--accent`, `--border-color`, `--error-color`, `--success-color`
  * **공간·형태(Spacing & Radius):** `--space-sm`, `--space-md`, `--space-lg`, `--radius`, `--shadow`, `--transition`
  * **타이포그래피(Typography):** `--font-main`
* **Flexbox vs Grid 선택 기준:**
  * **Flexbox (1차원 배치):** 로고와 메뉴를 양끝 정렬하는 **네비게이션(`.nav`)**, 버튼 그룹(`.hero-buttons`, `.filter-buttons`), 기술 태그 목록(`.skill-list`), 카드 내부 상하 정렬에 사용
  * **Grid (2차원 배치):** 화면 크기에 따라 열 개수가 자동 조절되어야 하는 **Projects 카드(`.projects-grid`: `repeat(auto-fit, minmax(280px, 1fr))`)**, Skills 카드, About 2단 레이아웃에 사용

### 3. `addEventListener` 및 이벤트 위임 사용 이유 (JavaScript)
* **인라인 이벤트(`onclick`) 회피 및 관심사 분리:** HTML에 동작 코드를 섞지 않고 구조(HTML)와 동작(JS)을 완전히 분리해 유지보수성과 가독성을 높였습니다.
* **다중 리스너 등록 및 확장성:** 동일 요소에 여러 이벤트 핸들러를 충돌 없이 등록할 수 있으며, `event.preventDefault()` 등 이벤트 객체 제어가 명확합니다.
* **이벤트 위임(Event Delegation):** GitHub API 응답 후 동적으로 생성되는 언어 필터 버튼(`.filter-btn`)에 개별 리스너를 붙이지 않고, 상위 컨테이너(`#filter-buttons`)에 단일 리스너를 등록해 `event.target.closest('.filter-btn')`로 처리함으로써 메모리 사용을 줄이고 동적 렌더링 시 리스너 유실을 방지했습니다.

### 4. 상태 → 렌더링(State → Render) 흐름
중앙 `state` 객체를 두고, 사용자 이벤트가 발생하면 **상태를 먼저 변경한 뒤 해당 렌더 함수를 호출**해 화면을 갱신합니다.

| 사용자 이벤트 | 변경되는 상태 (`state`) | 실행되는 렌더 함수 / 화면 변화 |
| :--- | :--- | :--- |
| 다크 모드 버튼 클릭 | `state.theme` (`'light'` ↔ `'dark'`) | `renderTheme()` → `data-theme` 속성 및 아이콘 교체 + `localStorage` 저장 |
| 페이지 최초 로드 / 재시도 클릭 | `state.status`, `state.repos`, `state.errorMessage` | `renderFilterButtons()`, `renderProjects()` → 로딩/성공/에러/빈 상태 UI 전환 |
| 언어 필터 버튼 클릭 | `state.selectedLang` | `renderFilterButtons()`, `renderProjects()` → 선택 언어 강조 및 카드 목록 재렌더링 |
| 폼 입력(`input`) / 제출(`submit`) | `state.formErrors` (`name`, `email`, `message`) | `renderFormErrors()` → 필드별 에러 문구 및 `.invalid` 테두리 표시/숨김 |

* **다크 모드 초기 판별 우선순위:** `localStorage.getItem('theme')` 저장값 → 없을 경우 `window.matchMedia('(prefers-color-scheme: dark)').matches` 시스템 설정 → 기본값 `'light'` 순으로 적용됩니다.

### 5. 스크롤 인터랙션 트리거 기준값
* **네비게이션 스타일 변경:** `window.scrollY >= 60` (`SCROLL_HEADER_THRESHOLD = 60`) 시 `.scrolled` 클래스 추가
* **스크롤 탑 버튼 노출:** `window.scrollY >= 300` (`SCROLL_TOP_THRESHOLD = 300`) 시 `.visible` 클래스 추가
* **스크롤 애니메이션 (`Intersection Observer`):** 요소가 뷰포트에 20% 이상 노출(`threshold: 0.2`)될 때 `.show` 클래스 추가 후 `unobserve()`로 1회만 실행

### 6. GitHub API 비동기 처리 및 배열 메서드(`filter` / `map`)
* **오류 분기 기준:** `try/catch`로 네트워크 오류(오프라인, DNS 실패 등)를 포착하고, `response.ok` 검사로 HTTP 오류(`403` 레이트 리밋, `404` 등)를 명시적으로 `throw`하여 분기 처리합니다.
* **데이터 변환 파이프라인:** `state.repos`에서 `Array.filter()`로 선택된 언어의 저장소만 걸러낸 뒤, 구조분해 할당과 `Array.map()` + 템플릿 리터럴로 `<article class="project-card">` HTML 문자열을 생성해 렌더링합니다.

| API 상태 (`state.status`) | 발생 조건 | 화면 표시 UI / 안내 문구 |
| :--- | :--- | :--- |
| `loading` | `fetch` 요청 직전 | 스피너 애니메이션 + `"GitHub 프로젝트를 불러오는 중..."` |
| `success` | 응답 성공 및 데이터 1건 이상 | 언어별 필터 버튼 + 프로젝트 카드 그리드 렌더링 |
| `empty` | 저장소 0건 또는 필터 결과 0건 | `"표시할 프로젝트가 없습니다."` |
| `error` (HTTP 403) | GitHub 미인증 시간당 60회 초과 | `"프로젝트를 불러올 수 없습니다. (GitHub API 요청 한도(시간당 60회)를 초과했습니다.)"` + 재시도 버튼 |
| `error` (기타 HTTP/네트워크) | 404/500 응답 또는 네트워크 단절 | `"프로젝트를 불러올 수 없습니다. (HTTP 오류 / 에러 메시지)"` + 재시도 버튼 |

### 7. Contact 폼 필드별 검증 규칙
* **이름(`name`):** 앞뒤 공백 제거(`trim()`) 후 빈 값 불가 → `"이름을 입력해주세요."`
* **이메일(`email`):** 빈 값 불가 + 정규표현식(`/^[^\s@]+@[^\s@]+\.[^\s@]+$/`) 형식 검증 → `"이메일을 입력해주세요."` / `"올바른 이메일 형식이 아닙니다."`
* **메시지(`message`):** 공백 제거 후 빈 값 불가 → `"메시지를 입력해주세요."`
* **제출 처리:** `event.preventDefault()`로 기본 새로고침을 막고, 모든 필드 통과 시 **Formspree**로 비동기 `POST` 전송 후 성공/실패 상태 메시지를 표시합니다.

---

## 스크린샷
| 데스크톱 | 모바일 | 다크 모드 |
| :---: | :---: | :---: |
| <img src="./image/desktop.png" alt="데스크톱" width="300" /> | <img src="./image/mobile.png" alt="모바일" width="150" /> | <img src="./image/darkmode.png" alt="다크모드" width="300" /> |
