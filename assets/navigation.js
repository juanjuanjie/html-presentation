/* Hash routes keep Pages deployment simple and preserve in-page manuscript edits. */
(() => {
  const pages = {
    hyperframes: ['HyperFrames 本地视频渲染', 'HTML 提供画面，SRT 对齐时间，MP4 在你的电脑上生成。'],
    studio: ['HTML创作工作台', '从稿件制作演示与视频分镜，在本机将 HTML 演示渲染成视频。'],
    tutorials: ['HTML 系列教程', '从 HTML 演示到视频制作，跟着教程一步步动手。'],
    generator: ['稿件 → HTML', '上课演讲，用逐字稿提炼重点；视频分镜，用导演稿逐镜还原。选择制作模式和模板，复制完整提示词，交给你常用的 AI 生成。'],
    templates: ['模板广场', '先挑选适合内容的视觉风格，预览配色与布局，再回到稿件生成选择模板。'],
    'ui-elements': ['UI素材库', '小元素，随取随用。'],
    readme: ['README', '了解 HTML Presentation 的使用方式、模板结构与项目说明。']
  };
  let current;
  const libraryFrame = document.getElementById('ui-elements-frame');
  const libraryStatus = document.getElementById('ui-elements-status');
  const libraryRetry = document.getElementById('ui-elements-retry');
  const libraryOrigin = location.protocol === 'file:' ? '*' : location.origin;
  let libraryState = 'idle';
  let libraryAttempts = 0;
  let libraryTimeout;
  let viewportUpdate = 0;

  function updateLibraryViewport() {
    if (viewportUpdate || current !== 'ui-elements' || libraryState !== 'ready') return;
    viewportUpdate = requestAnimationFrame(() => {
      viewportUpdate = 0;
      const rect = libraryFrame.getBoundingClientRect();
      const header = document.querySelector('.site-header').getBoundingClientRect();
      const top = Math.max(0, header.bottom - rect.top);
      const bottom = Math.min(rect.height, window.innerHeight - rect.top);
      if (bottom > top) libraryFrame.contentWindow.postMessage({type:'ui-elements-viewport', top, bottom}, libraryOrigin);
    });
  }

  function setLibraryState(state) {
    clearTimeout(libraryTimeout);
    libraryState = state;
    libraryFrame.hidden = state !== 'ready';
    libraryStatus.hidden = state === 'ready' || state === 'idle';
    libraryRetry.hidden = state !== 'error' && state !== 'slow';
    const messages = { loading:'正在加载素材库…', slow:'素材库加载较慢，可以继续等待或重试。', error:'素材库未能加载。' };
    document.getElementById('ui-elements-message').textContent = messages[state] || '';
    if (state === 'ready') updateLibraryViewport();
  }

  function loadLibrary() {
    const url = new URL(libraryFrame.dataset.src, document.baseURI);
    if (libraryAttempts++) url.searchParams.set('retry', Date.now());
    setLibraryState('loading');
    libraryFrame.src = url.href;
    libraryTimeout = setTimeout(() => setLibraryState('slow'), 20000);
  }

  libraryRetry.addEventListener('click', loadLibrary);
  libraryFrame.addEventListener('load', () => {
    if (libraryState === 'idle' || libraryState === 'ready') return;
    // file: frames can be opaque. They report readiness through postMessage.
    const doc = libraryFrame.contentDocument;
    if (!doc || doc.URL !== libraryFrame.src) return;
    setLibraryState(doc.querySelector('.asset-card') ? 'ready' : 'error');
  });
  window.addEventListener('scroll', updateLibraryViewport, {passive:true});
  window.addEventListener('resize', updateLibraryViewport);
  const renderPanel = document.getElementById('hyperframes');
  function showRenderPanel() {
    const headerHeight = document.querySelector('.site-header').offsetHeight;
    renderPanel.style.setProperty('--render-header-offset', (headerHeight + 12) + 'px');
    renderPanel.focus({preventScroll:true});
    renderPanel.scrollIntoView({block:'start', behavior:'instant'});
  }
  function navigate() {
    const hash = location.hash.slice(1);
    if (hash === 'motion') { location.replace('#ui-elements'); return; }
    const next = Object.hasOwn(pages, hash) ? hash : 'studio';
    const activePanel = next === 'studio' ? 'generator' : next;
    const flow = document.getElementById('production-flow');
    flow.hidden = !['studio','generator','hyperframes'].includes(next);
    flow.querySelectorAll('a').forEach(link => {
      if (link.hash === '#' + activePanel) link.setAttribute('aria-current', 'step');
      else link.removeAttribute('aria-current');
    });
    Object.keys(pages).filter(id => id !== 'studio').forEach(id => { document.getElementById(id).hidden = id !== activePanel; });
    document.querySelectorAll('[data-page-link]').forEach(link => {
      if (link.dataset.pageLink === (['generator','hyperframes'].includes(next) ? 'studio' : next)) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    const hero = document.querySelector('.hero');
    hero.hidden = next === 'readme';
    const heroTitle = document.getElementById('hero-title');
    if (next === 'generator') {
      heroTitle.innerHTML = '<span class="hero-title__highlight">稿件</span><span class="hero-title__arrow">→</span><span class="hero-title__highlight">HTML</span>';
    } else {
      heroTitle.textContent = pages[next][0];
    }
    document.querySelector('.hero p').textContent = pages[next][1];
    document.documentElement.dataset.page = next;
    document.title = pages[next][0] + ' · HTML Presentation Studio';
    if (typeof window.setTutorialPageActive === 'function') window.setTutorialPageActive(next === 'tutorials');
    if (next === 'readme' && typeof window.loadReadmePage === 'function') {
      window.loadReadmePage();
    }
    if (next === 'ui-elements') {
      if (libraryState === 'idle' || libraryState === 'error') loadLibrary();
    } else if (current === 'ui-elements' && libraryState !== 'ready') {
      setLibraryState('idle');
      libraryFrame.removeAttribute('src');
    }
    window.fanStudio?.show(next);
    if (next === 'hyperframes' && !window.fanStudio) {
      showRenderPanel();
    } else if (current !== next) {
      window.scrollTo(0, 0);
    }
    current = next;
    if (next === 'ui-elements') updateLibraryViewport();
  }
  window.addEventListener('hashchange', navigate);
  document.querySelector('.flow-action[href="#hyperframes"]')?.addEventListener('click', event => {
    if (location.hash === '#hyperframes' && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      showRenderPanel();
    }
  });
  window.addEventListener('message', event => {
    if (event.source !== libraryFrame.contentWindow || (libraryOrigin !== '*' && event.origin !== libraryOrigin)) return;
    if (event.data?.type === 'ui-elements-ready' && event.data.url === libraryFrame.src) {
      setLibraryState('ready');
    } else if (event.data?.type === 'ui-elements-height') {
      const height = Number(event.data.height);
      if (Number.isFinite(height) && height > 0) libraryFrame.style.height = Math.ceil(height) + 'px';
      updateLibraryViewport();
    }
  });
  navigate();
})();
