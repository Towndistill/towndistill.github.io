(() => {
  'use strict';

  const STORAGE_KEY = 'towndistill.reading.v1';
  const toastEl = document.getElementById('toast');
  let toastTimer = 0;

  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('visible'), 2200);
  }

  // 1. Copy buttons (code blocks & templates)
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-copy-target], [data-copy-raw]');
    if (!btn) return;
    let text = '';
    if (btn.dataset.copyRaw) {
      const src = document.getElementById(btn.dataset.copyRaw);
      text = src ? src.textContent : '';
    } else if (btn.dataset.copyTarget) {
      const target = document.getElementById(btn.dataset.copyTarget);
      text = target ? target.textContent : '';
    }
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      const prev = btn.textContent;
      btn.textContent = '已复制 ✓';
      showToast('已复制到剪贴板');
      setTimeout(() => { btn.textContent = prev; }, 1600);
    } catch {
      showToast('浏览器未授予剪贴板权限，请手动复制');
    }
  });

  // 2. Accessible Code Tabs (selection follows focus + hidden="until-found" beforematch sync)
  document.querySelectorAll('[data-tabs]').forEach((wrap) => {
    const tabs = Array.from(wrap.querySelectorAll('[role="tab"]'));
    const panels = Array.from(wrap.querySelectorAll('[role="tabpanel"]'));

    function activate(tab, shouldFocus) {
      tabs.forEach((t) => {
        const selected = t === tab;
        t.setAttribute('aria-selected', String(selected));
        t.tabIndex = selected ? 0 : -1;
      });
      panels.forEach((p) => {
        const match = p.getAttribute('aria-labelledby') === tab.id;
        if (match) {
          p.removeAttribute('hidden');
        } else {
          p.setAttribute('hidden', 'until-found');
        }
      });
      if (shouldFocus) {
        tab.focus();
        tab.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      }
    }

    tabs.forEach((tab, idx) => {
      tab.addEventListener('click', () => activate(tab, false));
      tab.addEventListener('keydown', (e) => {
        let next = null;
        if (e.key === 'ArrowRight') next = tabs[(idx + 1) % tabs.length];
        else if (e.key === 'ArrowLeft') next = tabs[(idx - 1 + tabs.length) % tabs.length];
        else if (e.key === 'Home') next = tabs[0];
        else if (e.key === 'End') next = tabs[tabs.length - 1];
        if (next) {
          e.preventDefault();
          activate(next, true);
        }
      });
    });

    panels.forEach((panel) => {
      panel.addEventListener('beforematch', () => {
        const tab = document.getElementById(panel.getAttribute('aria-labelledby'));
        if (tab) activate(tab, false);
      });
    });
  });

  // 3. Homepage Library Filter & Instant Search
  const filterButtons = Array.from(document.querySelectorAll('[data-guide-filter]'));
  const searchInput = document.getElementById('library-search');
  const searchClear = document.getElementById('library-search-clear');
  const searchStatus = document.getElementById('library-search-status');
  const guideCards = Array.from(document.querySelectorAll('[data-guide-card]'));
  const emptyState = document.getElementById('library-empty');

  if (guideCards.length) {
    let activeFilter = 'all';

    function applyFilter() {
      const q = (searchInput ? searchInput.value : '').trim().toLowerCase();
      const terms = q ? q.split(/\s+/).filter(Boolean) : [];
      let shown = 0;

      guideCards.forEach((card) => {
        const kind = card.dataset.guideKind || 'method';
        const hay = (card.dataset.searchText || '').toLowerCase();
        const matchKind = activeFilter === 'all' || kind === activeFilter;
        const matchQuery = terms.every((t) => hay.includes(t));
        const visible = matchKind && matchQuery;
        card.classList.toggle('hidden-by-filter', !visible);
        if (visible) shown += 1;
      });

      if (searchClear) searchClear.classList.toggle('visible', q.length > 0);
      if (emptyState) emptyState.classList.toggle('visible', shown === 0);
      if (searchStatus) {
        if (q) {
          searchStatus.textContent = `匹配 “${searchInput.value.trim()}”：共 ${shown} 篇内容`;
        } else if (activeFilter !== 'all') {
          searchStatus.textContent = `当前分类共 ${shown} 篇内容`;
        } else {
          searchStatus.textContent = '';
        }
      }
    }

    filterButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        activeFilter = btn.dataset.guideFilter;
        filterButtons.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        applyFilter();
      });
    });

    if (searchInput) {
      searchInput.addEventListener('input', applyFilter);
      document.addEventListener('keydown', (e) => {
        if (e.key === '/' && document.activeElement !== searchInput && !/INPUT|TEXTAREA/.test(document.activeElement?.tagName || '')) {
          e.preventDefault();
          searchInput.focus();
        }
      });
    }

    if (searchClear && searchInput) {
      searchClear.addEventListener('click', () => {
        searchInput.value = '';
        activeFilter = 'all';
        filterButtons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.guideFilter === 'all')));
        applyFilter();
        searchInput.focus();
      });
    }

    const resetBtn = document.getElementById('library-reset');
    if (resetBtn && searchInput) {
      resetBtn.addEventListener('click', () => {
        searchInput.value = '';
        activeFilter = 'all';
        filterButtons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.guideFilter === 'all')));
        applyFilter();
      });
    }
  }

  // 4. Local Reading Progress (save on reader page, show Resume banner on homepage)
  function loadReadingState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function saveReadingState(state) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      /* ignore private mode storage errors */
    }
  }

  const resumeBanner = document.getElementById('resume-banner');
  if (resumeBanner) {
    const saved = loadReadingState();
    if (saved && saved.url && saved.title) {
      const label = resumeBanner.querySelector('[data-resume-label]');
      const link = resumeBanner.querySelector('[data-resume-link]');
      if (label) {
        label.textContent = saved.chapter ? `${saved.title} · ${saved.chapter}` : saved.title;
      }
      if (link) {
        link.href = saved.hash ? `${saved.url}#${saved.hash}` : saved.url;
      }
      resumeBanner.classList.add('visible');
    }
  }

  // 5. Reader Page: TOC Highlighting + Progress Saving + Scroll Bar Fallback
  const articleEl = document.querySelector('[data-guide-slug]');
  if (articleEl) {
    const slug = articleEl.dataset.guideSlug;
    const title = articleEl.dataset.guideTitle || document.title;
    const url = `guides/${slug}/`;
    const headings = Array.from(articleEl.querySelectorAll('h2[id]'));
    const tocLinks = Array.from(document.querySelectorAll('.toc-list a[href^="#"]'));

    function markActive(id) {
      tocLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === `#${id}`));
      const h = headings.find((el) => el.id === id);
      saveReadingState({
        slug,
        title,
        url,
        hash: id,
        chapter: h ? h.textContent.trim() : '',
        updatedAt: Date.now()
      });
    }

    if (headings.length) {
      markActive(headings[0].id);
      const observer = new IntersectionObserver((entries) => {
        const visible = entries.filter((en) => en.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible.length) markActive(visible[0].target.id);
      }, { rootMargin: '-90px 0px -65% 0px', threshold: 0 });
      headings.forEach((h) => observer.observe(h));
    } else {
      saveReadingState({ slug, title, url, hash: '', chapter: '', updatedAt: Date.now() });
    }

    // Fallback for browsers without CSS scroll-driven animations
    if (!CSS.supports('animation-timeline', 'scroll()')) {
      const bar = document.querySelector('.read-progress-bar');
      const updateBar = () => {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        const pct = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
        if (bar) bar.style.setProperty('--scroll-progress', String(pct));
      };
      window.addEventListener('scroll', updateBar, { passive: true });
      updateBar();
    }
  }

  // 6. Mount NBS Interactive Blue-Gold Chart on Homepage
  const chartMount = document.getElementById('nbs-chart-mount');
  if (chartMount && window.TownChart) {
    window.TownChart.mount(chartMount);
  }
})();
