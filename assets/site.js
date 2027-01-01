(() => {
  'use strict';

  const STORAGE_KEY = 'towndistill.reading.v1';
  const BOOT_KEY = 'towndistill.booted.v2';
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
  document.documentElement.classList.add('js-ready');

  const toastEl = document.getElementById('toast');
  let toastTimer = 0;

  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('visible'), 2200);
  }

  // 0. Crisp 0.8s Cyber Boot Curtain (GPU transform only; replays via button)
  const bootEl = document.getElementById('boot-loader');
  const bootBar = document.getElementById('boot-bar');
  const bootPct = document.getElementById('boot-pct');

  function runBootLoader(force) {
    if (!bootEl || reduceMotion.matches) {
      if (bootEl) bootEl.classList.add('done');
      return;
    }
    const alreadySeen = sessionStorage.getItem(BOOT_KEY) === '1';
    if (alreadySeen && !force && location.hash) {
      bootEl.classList.add('done');
      return;
    }
    bootEl.classList.remove('done');
    const start = performance.now();
    const duration = force ? 720 : 680;
    function step(now) {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      if (bootBar) bootBar.style.transform = `scaleX(${eased.toFixed(3)})`;
      if (bootPct) bootPct.textContent = String(Math.round(eased * 100)).padStart(3, '0');
      if (t < 1) {
        requestAnimationFrame(step);
      } else {
        sessionStorage.setItem(BOOT_KEY, '1');
        setTimeout(() => bootEl.classList.add('done'), 110);
      }
    }
    requestAnimationFrame(step);
  }
  runBootLoader(false);

  // Replay opening button
  document.querySelectorAll('[data-replay-opening]').forEach((btn) => {
    btn.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: 'instant' });
      runBootLoader(true);
    });
  });

  // 1. 60fps Distillation Flask Scroll Portal (single rAF, GPU transform + opacity only)
  const portalTrack = document.getElementById('portal-track');
  const portalReticle = document.getElementById('portal-reticle');
  const siteHeader = document.querySelector('.site-header');

  if (portalTrack && !reduceMotion.matches) {
    let ticking = false;

    function updatePortal() {
      ticking = false;
      const rect = portalTrack.getBoundingClientRect();
      const scrollable = Math.max(1, portalTrack.offsetHeight - window.innerHeight);
      const raw = -rect.top / scrollable;
      const p = Math.max(0, Math.min(1, raw));

      portalTrack.style.setProperty('--p', p.toFixed(4));

      if (siteHeader) {
        siteHeader.classList.toggle('scrolled', window.scrollY > 40);
      }

      // Reticle fades in smoothly during mid-dive (0.30 -> 0.56) and settles out (0.82 -> 1.0)
      if (portalReticle) {
        let ro = 0;
        if (p > 0.28 && p < 0.56) ro = (p - 0.28) / 0.28;
        else if (p >= 0.56 && p <= 0.84) ro = 1;
        else if (p > 0.84) ro = Math.max(0, 1 - (p - 0.84) / 0.16);
        const rs = 0.88 + ro * 0.12;
        portalReticle.style.opacity = ro.toFixed(3);
        portalReticle.style.transform = `scale3d(${rs.toFixed(3)}, ${rs.toFixed(3)}, 1)`;
      }
    }

    function onScroll() {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(updatePortal);
      }
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    updatePortal();

    // Subtle mouse sheen on desktop fine pointers
    if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
      let sheenRaf = 0;
      portalTrack.addEventListener('pointermove', (e) => {
        if (sheenRaf) return;
        const { clientX, clientY } = e;
        sheenRaf = requestAnimationFrame(() => {
          sheenRaf = 0;
          const r = portalTrack.getBoundingClientRect();
          if (r.bottom < 0) return;
          portalTrack.style.setProperty('--gx', `${((clientX / window.innerWidth) * 100).toFixed(1)}%`);
          portalTrack.style.setProperty('--gy', `${((clientY / window.innerHeight) * 100).toFixed(1)}%`);
        });
      }, { passive: true });
    }
  } else if (siteHeader) {
    siteHeader.classList.add('scrolled');
  }

  // Skip portal button
  const skipBtn = document.getElementById('skip-portal');
  if (skipBtn) {
    skipBtn.addEventListener('click', () => {
      const target = document.getElementById('works');
      if (target) target.scrollIntoView({ behavior: reduceMotion.matches ? 'auto' : 'smooth' });
    });
  }

  // 2. Subtle Cyber Ring Cursor (desktop fine pointers only, 0 layout reads)
  const cursorRing = document.getElementById('cyber-cursor');
  const cursorDot = document.getElementById('cyber-cursor-dot');
  if (cursorRing && cursorDot && matchMedia('(hover: hover) and (pointer: fine)').matches && !reduceMotion.matches) {
    let mx = -100, my = -100, rx = -100, ry = -100, rafId = 0, active = false;

    function animCursor() {
      rx += (mx - rx) * 0.22;
      ry += (my - ry) * 0.22;
      const half = cursorRing.classList.contains('hovering') ? 24 : 17;
      cursorRing.style.transform = `translate3d(${(rx - half).toFixed(1)}px, ${(ry - half).toFixed(1)}px, 0)`;
      cursorDot.style.transform = `translate3d(${(mx - 2.5).toFixed(1)}px, ${(my - 2.5).toFixed(1)}px, 0)`;
      if (Math.abs(mx - rx) > 0.3 || Math.abs(my - ry) > 0.3) {
        rafId = requestAnimationFrame(animCursor);
      } else {
        rafId = 0;
      }
    }

    document.addEventListener('pointermove', (e) => {
      mx = e.clientX;
      my = e.clientY;
      if (!active) {
        active = true;
        rx = mx;
        ry = my;
        cursorRing.classList.add('active');
        cursorDot.classList.add('active');
      }
      const interactive = Boolean(e.target.closest('a, button, input, summary, [role="tab"]'));
      cursorRing.classList.toggle('hovering', interactive);
      cursorDot.classList.toggle('hovering', interactive);
      if (!rafId) rafId = requestAnimationFrame(animCursor);
    }, { passive: true });

    document.addEventListener('pointerleave', () => {
      active = false;
      cursorRing.classList.remove('active');
      cursorDot.classList.remove('active');
    });
  }

  // 3. Tactile Click Ripple on primary buttons
  if (!reduceMotion.matches) {
    document.addEventListener('pointerdown', (e) => {
      const target = e.target.closest('.btn, .filter-pill, .copy-btn');
      if (!target || target.disabled) return;
      target.classList.add('has-ripple');
      const r = target.getBoundingClientRect();
      const dot = document.createElement('span');
      dot.className = 'click-ripple';
      dot.style.left = `${e.clientX - r.left}px`;
      dot.style.top = `${e.clientY - r.top}px`;
      target.append(dot);
      dot.animate(
        [
          { transform: 'translate(-50%,-50%) scale(0)', opacity: 0.45 },
          { transform: 'translate(-50%,-50%) scale(5.5)', opacity: 0 }
        ],
        { duration: 280, easing: 'ease-out' }
      ).finished.catch(() => {}).finally(() => dot.remove());
    });
  }

  // 4. Scroll Reveal Observer (single lightweight observer, unobserving once shown)
  const reveals = Array.from(document.querySelectorAll('.reveal'));
  if (reveals.length && !reduceMotion.matches && 'IntersectionObserver' in window) {
    const revObs = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('in-view');
          revObs.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -60px 0px', threshold: 0.05 });
    reveals.forEach((el) => revObs.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('in-view'));
  }

  // 5. Marquee Pause Toggle (WCAG 2.2.2)
  const marqueeBand = document.getElementById('marquee-band');
  const marqueeToggle = document.getElementById('marquee-toggle');
  if (marqueeBand && marqueeToggle) {
    marqueeToggle.addEventListener('click', () => {
      const paused = marqueeBand.classList.toggle('paused');
      marqueeToggle.textContent = paused ? '继续 ▷' : '暂停 Ⅱ';
    });
  }

  // 6. Copy buttons
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-copy-target], [data-copy-raw]');
    if (!btn) return;
    const id = btn.dataset.copyRaw || btn.dataset.copyTarget;
    const target = id ? document.getElementById(id) : null;
    const text = target ? target.textContent : '';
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

  // 7. Accessible Code Tabs (selection follows focus + hidden="until-found" beforematch sync)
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
        if (match) p.removeAttribute('hidden');
        else p.setAttribute('hidden', 'until-found');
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

  // 8. Homepage Library Filter & Instant Search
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
        if (q) searchStatus.textContent = `MATCH "${searchInput.value.trim()}" // ${shown} RESULTS`;
        else if (activeFilter !== 'all') searchStatus.textContent = `FILTER // ${shown} GUIDES`;
        else searchStatus.textContent = '';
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

    const resetAll = () => {
      if (searchInput) searchInput.value = '';
      activeFilter = 'all';
      filterButtons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.guideFilter === 'all')));
      applyFilter();
    };
    if (searchClear) searchClear.addEventListener('click', () => { resetAll(); searchInput?.focus(); });
    const resetBtn = document.getElementById('library-reset');
    if (resetBtn) resetBtn.addEventListener('click', resetAll);
  }

  // 8b. Signal Source Filter Pills (on /signal/)
  const signalFilterBtns = Array.from(document.querySelectorAll('[data-signal-filter]'));
  const signalRows = Array.from(document.querySelectorAll('[data-signal-row]'));
  const signalGroups = Array.from(document.querySelectorAll('[data-signal-group]'));
  if (signalFilterBtns.length && signalRows.length) {
    signalFilterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const src = btn.dataset.signalFilter;
        signalFilterBtns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        signalRows.forEach((row) => {
          const match = src === 'all' || row.dataset.source === src;
          row.classList.toggle('hidden-by-filter', !match);
        });
        signalGroups.forEach((grp) => {
          const hasVisible = grp.querySelector('[data-signal-row]:not(.hidden-by-filter)');
          grp.classList.toggle('hidden-by-filter', !hasVisible);
        });
      });
    });
  }

  // 9. Local Reading Progress
  function loadReadingState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch { return null; }
  }

  function saveReadingState(state) {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch {}
  }

  const resumeBanner = document.getElementById('resume-banner');
  if (resumeBanner) {
    const saved = loadReadingState();
    if (saved && saved.url && saved.title) {
      const label = resumeBanner.querySelector('[data-resume-label]');
      const link = resumeBanner.querySelector('[data-resume-link]');
      if (label) label.textContent = saved.chapter ? `${saved.title} · ${saved.chapter}` : saved.title;
      if (link) link.href = saved.hash ? `${saved.url}#${saved.hash}` : saved.url;
      resumeBanner.classList.add('visible');
    }
  }

  // 10. Reader Page: TOC Highlighting + Progress Saving + Scroll Bar Fallback
  const articleEl = document.querySelector('[data-guide-slug]');
  if (articleEl) {
    const slug = articleEl.dataset.guideSlug;
    const title = articleEl.dataset.guideTitle || document.title;
    const url = `/guides/${slug}/`;
    const headings = Array.from(articleEl.querySelectorAll('h2[id]'));
    const tocLinks = Array.from(document.querySelectorAll('.toc-list a[href^="#"]'));

    function markActive(id) {
      tocLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === `#${id}`));
      const h = headings.find((el) => el.id === id);
      saveReadingState({ slug, title, url, hash: id, chapter: h ? h.textContent.trim() : '', updatedAt: Date.now() });
    }

    if (headings.length) {
      markActive(headings[0].id);
      const observer = new IntersectionObserver((entries) => {
        const visible = entries.filter((en) => en.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible.length) markActive(visible[0].target.id);
      }, { rootMargin: '-90px 0px -65% 0px', threshold: 0 });
      headings.forEach((h) => observer.observe(h));
    }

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

  // 11. Notes Horizontal Snap Carousel (Prev/Next + Live Status)
  document.querySelectorAll('[data-carousel]').forEach((root) => {
    const track = root.querySelector('[data-carousel-track]');
    const slides = Array.from(root.querySelectorAll('[data-carousel-slide]'));
    const prevBtn = root.querySelector('[data-carousel-prev]');
    const nextBtn = root.querySelector('[data-carousel-next]');
    const statusEl = root.querySelector('[data-carousel-status]');
    if (!track || !slides.length) return;

    function getStep() {
      const first = slides[0];
      const gap = parseFloat(getComputedStyle(track).columnGap || getComputedStyle(track).gap || '20') || 20;
      return first ? first.getBoundingClientRect().width + gap : 340;
    }

    function activeSlideIndex() {
      const mid = track.scrollLeft + track.clientWidth / 2;
      let bestIdx = 0;
      let bestDist = Infinity;
      slides.forEach((s, idx) => {
        const sMid = s.offsetLeft + s.offsetWidth / 2;
        const dist = Math.abs(sMid - mid);
        if (dist < bestDist) {
          bestDist = dist;
          bestIdx = idx;
        }
      });
      return bestIdx;
    }

    function syncCarouselState() {
      const maxScroll = track.scrollWidth - track.clientWidth;
      if (prevBtn) prevBtn.disabled = track.scrollLeft <= 6;
      if (nextBtn) nextBtn.disabled = track.scrollLeft >= maxScroll - 6;
      const idx = activeSlideIndex();
      slides.forEach((s, i) => s.classList.toggle('is-active', i === idx));
      if (statusEl) {
        const title = slides[idx]?.dataset.slideTitle || `第 ${idx + 1} 篇`;
        statusEl.textContent = `当前聚焦第 ${idx + 1} / ${slides.length} 篇：${title}`;
      }
    }

    const scrollBehavior = () => (reduceMotion.matches ? 'auto' : 'smooth');

    if (prevBtn) {
      prevBtn.addEventListener('click', () => {
        track.scrollBy({ left: -getStep(), behavior: scrollBehavior() });
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener('click', () => {
        track.scrollBy({ left: getStep(), behavior: scrollBehavior() });
      });
    }

    let scrollTimer = 0;
    const onScrollSettled = () => {
      clearTimeout(scrollTimer);
      scrollTimer = setTimeout(syncCarouselState, 90);
    };
    track.addEventListener('scroll', onScrollSettled, { passive: true });
    if ('onscrollend' in window) {
      track.addEventListener('scrollend', syncCarouselState, { passive: true });
    }
    window.addEventListener('resize', syncCarouselState, { passive: true });
    syncCarouselState();
  });

  // 12. Releases Platform Filter Pills (on /releases/)
  const relFilterBtns = Array.from(document.querySelectorAll('[data-release-filter]'));
  const relCards = Array.from(document.querySelectorAll('[data-release-card]'));
  if (relFilterBtns.length && relCards.length) {
    relFilterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const plat = btn.dataset.releaseFilter;
        relFilterBtns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        relCards.forEach((card) => {
          const list = (card.dataset.platforms || '').split(',').filter(Boolean);
          card.classList.toggle('hidden-by-filter', plat !== 'all' && !list.includes(plat));
        });
      });
    });
  }
})();
