# 개발자 포트폴리오 웹사이트

외부 프레임워크나 라이브러리 없이 순수 HTML5, CSS3, JavaScript(ES6+)만으로 구현한 반응형 포트폴리오 웹사이트입니다.  
**"사용자 이벤트 → 상태 변경 → DOM 렌더링"** 흐름을 명확히 설계하고, GitHub API 비동기 호출 시 발생하는 로딩·성공·에러·빈 상태를 직접 처리하는 데 초점을 맞추었습니다.

## 배포 URL
- **GitHub Pages:** https://minju43.github.io/codyssey2026/portfolio/

## 사용 기술
- **Markup:** HTML5 (Semantic Tags, ARIA 접근성)
- **Style:** CSS3 (CSS Variables, Flexbox, Grid, Mobile-First Responsive)
- **Script:** Vanilla JavaScript (ES6+, Fetch API, Intersection Observer, LocalStorage)
- **External:** GitHub REST API, Formspree, Font Awesome, Google Fonts

## 주요 기능 및 구현 기준값

### 1. 반응형 레이아웃 (모바일 퍼스트)
- **네비게이션:** Flexbox로 로고와 메뉴 배치, 모바일 환경에서는 햄버거 메뉴 토글(`classList.toggle('active')`) 적용
- **프로젝트 카드:** CSS Grid(`repeat(auto-fit, minmax(280px, 1fr))`)로 화면 크기에 맞춰 자동 배치
- **브레이크포인트:** `768px`(태블릿), `1024px`(데스크톱)

### 2. 스크롤 인터랙션 기준값
- **네비게이션 배경 스타일 변경:** 스크롤 `60px` 이상
- **스크롤 탑(맨 위로) 버튼 노출:** 스크롤 `300px` 이상
- **스크롤 애니메이션 (`Intersection Observer`):** `threshold: 0.2`

### 3. 상태 → 렌더링 흐름
- **다크 모드:** 시스템 테마(`prefers-color-scheme`) 초기 감지 + 토글 시 상태 변경 → `data-theme` 속성 업데이트 및 `localStorage` 저장
- **GitHub API 연동:** `fetch` + `async/await` + `try/catch`로 저장소 목록 조회 → 로딩(스피너) / 성공(카드 렌더링) / 에러(403 레이트 리밋 포함 + 재시도 버튼) / 빈 상태 UI 전환
- **언어별 프로젝트 필터링:** 필터 버튼 클릭 → 선택 언어 상태 변경 → `Array.filter()`로 카드 목록 재렌더링
- **Contact 폼 UX:** 실시간 `input` 및 `submit` 이벤트로 필수값·이메일 형식 검증 → 유효성 상태에 따라 에러 메시지 표시/숨김 및 **Formspree**를 통한 실제 메일 전송
- **Hero 타이핑 효과:** 메인 타이틀 텍스트가 한 글자씩 입력·삭제되는 타자기 애니메이션 구현

## 폴더 구조
```text
portfolio/
├── index.html
├── README.md
├── css/
│   └── style.css
├── js/
│   └── main.js
└── images/
    ├── profile.jpg
    ├── desktop.png
    ├── mobile.png
    └── darkmode.png
```
## 스크린샷
| 데스크톱 | 모바일 | 다크 모드 |
| :---: | :---: | :---: |
| <img src="./portfolio/image/desktop.png" alt="데스크톱" width="300" /> | <img src="./portfolio/image/mobile.png" alt="모바일" width="150" /> | <img src="./portfolio/image/darkmode.png" alt="다크모드" width="300" /> |
