// =========================================
// 0. 설정 상수 & 중앙 상태 (State)
// =========================================
const GITHUB_USERNAME = 'minju43';
const SCROLL_HEADER_THRESHOLD = 60;
const SCROLL_TOP_THRESHOLD = 300;
const REVEAL_THRESHOLD = 0.2;
const FORMSPREE_ENDPOINT = 'https://formspree.io/f/myejngqy';
const TYPING_PHRASES = [
  '정민주',
  '문제를 코드로 해결합니다.',
  '기초를 중요시합니다.',
];

const state = {
  theme: 'light',
  repos: [],
  status: 'idle', // 'loading' | 'success' | 'error' | 'empty'
  errorMessage: '',
  selectedLang: 'All',
  formErrors: {
    name: '',
    email: '',
    message: '',
  },
};

// =========================================
// 1. DOM 요소 선택
// =========================================
const header = document.querySelector('#header');
const navMenu = document.querySelector('#nav-menu');
const navLinks = document.querySelectorAll('.nav-link');
const hamburgerBtn = document.querySelector('#hamburger-btn');
const themeToggleBtn = document.querySelector('#theme-toggle');
const themeIcon = document.querySelector('#theme-icon');
const scrollTopBtn = document.querySelector('#scroll-top-btn');

const filterButtonsContainer = document.querySelector('#filter-buttons');
const projectsContainer = document.querySelector('#projects-container');

const contactForm = document.querySelector('#contact-form');
const nameInput = document.querySelector('#name');
const emailInput = document.querySelector('#email');
const messageInput = document.querySelector('#message');
const formSuccessMsg = document.querySelector('#form-success');

// =========================================
// 2. 다크 모드 (상태 -> 렌더링 + localStorage)
// =========================================
const initTheme = () => {
  const savedTheme = localStorage.getItem('theme');
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  state.theme = savedTheme || (prefersDark ? 'dark' : 'light');
  renderTheme();
};

const renderTheme = () => {
  document.documentElement.setAttribute('data-theme', state.theme);
  if (state.theme === 'dark') {
    themeIcon.classList.remove('fa-moon');
    themeIcon.classList.add('fa-sun');
  } else {
    themeIcon.classList.remove('fa-sun');
    themeIcon.classList.add('fa-moon');
  }
};

const toggleTheme = () => {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('theme', state.theme);
  renderTheme();
};

// =========================================
// 3. 네비게이션 & 스크롤 인터랙션
// =========================================
const toggleMobileMenu = () => {
  const isOpen = navMenu.classList.toggle('active');
  hamburgerBtn.setAttribute('aria-expanded', String(isOpen));
};

const closeMobileMenu = () => {
  navMenu.classList.remove('active');
  hamburgerBtn.setAttribute('aria-expanded', 'false');
};

const handleScroll = () => {
  const currentScrollY = window.scrollY;

  // 60px 이상 스크롤 시 헤더 배경 변경
  if (currentScrollY >= SCROLL_HEADER_THRESHOLD) {
    header.classList.add('scrolled');
  } else {
    header.classList.remove('scrolled');
  }

  // 300px 이상 스크롤 시 맨 위로 버튼 표시
  if (currentScrollY >= SCROLL_TOP_THRESHOLD) {
    scrollTopBtn.classList.add('visible');
  } else {
    scrollTopBtn.classList.remove('visible');
  }
};

const initScrollReveal = () => {
  const revealElements = document.querySelectorAll('.reveal');
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('show');
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: REVEAL_THRESHOLD }
  );

  revealElements.forEach((el) => observer.observe(el));
};

// =========================================
// 4. GitHub API 연동 & 프로젝트 렌더링
// =========================================
const fetchGitHubRepos = async () => {
  state.status = 'loading';
  state.errorMessage = '';
  renderProjects();

  try {
    const response = await fetch(
      `https://api.github.com/users/${GITHUB_USERNAME}/repos?sort=updated&per_page=12`
    );

    if (!response.ok) {
      if (response.status === 403) {
        throw new Error('GitHub API 요청 한도(시간당 60회)를 초과했습니다.');
      }
      throw new Error(`HTTP 오류: ${response.status}`);
    }

    const data = await response.json();

    if (!Array.isArray(data) || data.length === 0) {
      state.repos = [];
      state.status = 'empty';
    } else {
      state.repos = data;
      state.status = 'success';
    }
  } catch (error) {
    state.status = 'error';
    state.errorMessage = error.message || '프로젝트를 불러올 수 없습니다.';
  }

  renderFilterButtons();
  renderProjects();
};

const renderFilterButtons = () => {
  if (state.status !== 'success') {
    filterButtonsContainer.innerHTML = '';
    return;
  }

  // 사용된 언어 목록 추출 (중복 제거)
  const languages = ['All', ...new Set(state.repos.map(({ language }) => language).filter(Boolean))];

  filterButtonsContainer.innerHTML = languages
    .map(
      (lang) => `
      <button
        type="button"
        class="filter-btn ${state.selectedLang === lang ? 'active' : ''}"
        data-lang="${lang}"
      >
        ${lang}
      </button>
    `
    )
    .join('');
};

const renderProjects = () => {
  // 1) 로딩 상태
  if (state.status === 'loading') {
    projectsContainer.innerHTML = `
      <div class="state-box">
        <div class="spinner" role="status" aria-label="로딩 중"></div>
        <p>GitHub 프로젝트를 불러오는 중...</p>
      </div>
    `;
    return;
  }

  // 2) 에러 상태 + 재시도 버튼
  if (state.status === 'error') {
    projectsContainer.innerHTML = `
      <div class="state-box">
        <p class="error-text">프로젝트를 불러올 수 없습니다. (${state.errorMessage})</p>
        <button type="button" class="btn btn-primary" id="retry-btn">다시 시도</button>
      </div>
    `;
    const retryBtn = document.querySelector('#retry-btn');
    retryBtn.addEventListener('click', fetchGitHubRepos);
    return;
  }

  // 3) 필터링 적용
  const filteredRepos =
    state.selectedLang === 'All'
      ? state.repos
      : state.repos.filter(({ language }) => language === state.selectedLang);

  // 4) 빈 상태
  if (state.status === 'empty' || filteredRepos.length === 0) {
    projectsContainer.innerHTML = `
      <div class="state-box">
        <p>표시할 프로젝트가 없습니다.</p>
      </div>
    `;
    return;
  }

  // 5) 성공 상태 (구조분해 할당 + map + 템플릿 리터럴)
  projectsContainer.innerHTML = filteredRepos
    .map(({ name, description, html_url, language, stargazers_count }) => `
      <article class="project-card">
        <div>
          <h3 class="project-title">${name}</h3>
          <p class="project-desc">${description || '설명이 등록되지 않은 저장소입니다.'}</p>
        </div>
        <div>
          <div class="project-meta">
            <span class="project-lang">${language || 'Etc'}</span>
            <span><i class="fa-regular fa-star"></i> ${stargazers_count}</span>
          </div>
          <a href="${html_url}" target="_blank" rel="noopener noreferrer" class="project-link">
            저장소 보기 <i class="fa-solid fa-arrow-up-right-from-square"></i>
          </a>
        </div>
      </article>
    `)
    .join('');
};

// =========================================
// 5. Contact 폼 유효성 검사 (상태 -> 렌더링)
// =========================================
const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const validateField = (fieldName, value) => {
  const trimmed = value.trim();

  if (fieldName === 'name') {
    state.formErrors.name = trimmed === '' ? '이름을 입력해주세요.' : '';
  } else if (fieldName === 'email') {
    if (trimmed === '') {
      state.formErrors.email = '이메일을 입력해주세요.';
    } else if (!EMAIL_REGEX.test(trimmed)) {
      state.formErrors.email = '올바른 이메일 형식이 아닙니다.';
    } else {
      state.formErrors.email = '';
    }
  } else if (fieldName === 'message') {
    state.formErrors.message = trimmed === '' ? '메시지를 입력해주세요.' : '';
  }

  renderFormErrors();
};

const renderFormErrors = () => {
  const fields = [
    { input: nameInput, errorEl: document.querySelector('#name-error'), key: 'name' },
    { input: emailInput, errorEl: document.querySelector('#email-error'), key: 'email' },
    { input: messageInput, errorEl: document.querySelector('#message-error'), key: 'message' },
  ];

  fields.forEach(({ input, errorEl, key }) => {
    const errorMsg = state.formErrors[key];
    errorEl.textContent = errorMsg;
    if (errorMsg) {
      input.classList.add('invalid');
    } else {
      input.classList.remove('invalid');
    }
  });
};

const handleFormSubmit = async (event) => {
  event.preventDefault();

  validateField('name', nameInput.value);
  validateField('email', emailInput.value);
  validateField('message', messageInput.value);

  const hasError = Object.values(state.formErrors).some((msg) => msg !== '');
  if (hasError) {
    formSuccessMsg.classList.add('hidden');
    return;
  }

  const submitBtn = contactForm.querySelector('button[type="submit"]');
  submitBtn.disabled = true;
  submitBtn.textContent = '전송 중...';

  try {
    const response = await fetch(FORMSPREE_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify({
        name: nameInput.value.trim(),
        email: emailInput.value.trim(),
        message: messageInput.value.trim(),
      }),
    });

    if (!response.ok) {
      throw new Error('전송에 실패했습니다.');
    }

    formSuccessMsg.textContent = '메시지가 성공적으로 전송되었습니다! 확인 후 회신드리겠습니다.';
    formSuccessMsg.classList.remove('hidden');
    contactForm.reset();
  } catch (error) {
    formSuccessMsg.textContent = '전송 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.';
    formSuccessMsg.classList.remove('hidden');
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = '메시지 보내기';
  }
};

// =========================================
// 6. 이벤트 리스너 등록 & 초기화
// =========================================
const bindEvents = () => {
  themeToggleBtn.addEventListener('click', toggleTheme);
  hamburgerBtn.addEventListener('click', toggleMobileMenu);

  // 네비게이션 링크 클릭 시 모바일 메뉴 닫기 + 부드러운 스크롤
  navLinks.forEach((link) => {
    link.addEventListener('click', (event) => {
      event.preventDefault();
      const targetId = link.getAttribute('href');
      const targetSection = document.querySelector(targetId);
      if (targetSection) {
        targetSection.scrollIntoView({ behavior: 'smooth' });
      }
      closeMobileMenu();
    });
  });

  window.addEventListener('scroll', handleScroll);

  scrollTopBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // 언어 필터 버튼 이벤트 위임
  filterButtonsContainer.addEventListener('click', (event) => {
    const btn = event.target.closest('.filter-btn');
    if (!btn) return;
    state.selectedLang = btn.dataset.lang;
    renderFilterButtons();
    renderProjects();
  });

  // 폼 실시간 입력(input) 및 제출(submit) 이벤트
  nameInput.addEventListener('input', (e) => validateField('name', e.target.value));
  emailInput.addEventListener('input', (e) => validateField('email', e.target.value));
  messageInput.addEventListener('input', (e) => validateField('message', e.target.value));
  contactForm.addEventListener('submit', handleFormSubmit);
};
// =========================================
// 보너스: Hero 타이핑 효과
// =========================================
const initTypingEffect = () => {
  const typingEl = document.querySelector('#typing-text');
  if (!typingEl) return;

  let phraseIndex = 0;
  let charIndex = 0;
  let isDeleting = false;

  const type = () => {
    const currentPhrase = TYPING_PHRASES[phraseIndex];

    if (isDeleting) {
      charIndex -= 1;
      typingEl.textContent = currentPhrase.slice(0, charIndex);
    } else {
      charIndex += 1;
      typingEl.textContent = currentPhrase.slice(0, charIndex);
    }

    let delay = isDeleting ? 50 : 100;

    if (!isDeleting && charIndex === currentPhrase.length) {
      delay = 1800; // 문장 완성 후 대기
      isDeleting = true;
    } else if (isDeleting && charIndex === 0) {
      isDeleting = false;
      phraseIndex = (phraseIndex + 1) % TYPING_PHRASES.length;
      delay = 400;
    }

    setTimeout(type, delay);
  };

  type();
};

// 앱 실행
initTheme();
initScrollReveal();
initTypingEffect();
bindEvents();
fetchGitHubRepos();