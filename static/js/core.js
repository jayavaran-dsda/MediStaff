(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.lucide?.createIcons();
  document.querySelectorAll('.theme-toggle').forEach(button => button.addEventListener('click', () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('medistaff-theme', theme); } catch (_) {}
    window.dispatchEvent(new CustomEvent('medistaff:theme'));
  }));
  document.querySelectorAll('.toast-close').forEach(button => button.addEventListener('click', () => button.closest('.app-toast').remove()));
  document.querySelectorAll('.password-toggle').forEach(button => button.addEventListener('click', () => {
    const input = button.parentElement.querySelector('input');
    input.type = input.type === 'password' ? 'text' : 'password';
    button.setAttribute('aria-label', input.type === 'password' ? 'Show password' : 'Hide password');
    button.setAttribute('aria-pressed', String(input.type === 'text'));
  }));
  document.querySelectorAll('.submit-form').forEach(form => form.addEventListener('submit', () => {
    const button = form.querySelector('button[type="submit"]');
    if (button && form.checkValidity()) { button.disabled = true; button.dataset.original = button.textContent; button.textContent = 'Please wait…'; }
  }));
  window.addEventListener('pageshow', () => document.querySelectorAll('button[data-original]').forEach(button => { button.disabled = false; button.textContent = button.dataset.original; }));
  if (!reduced && window.gsap) {
    if(document.querySelector('.login-form-wrap')) gsap.from('.login-form-wrap, .login-story', {y:25, opacity:0, duration:.85, stagger:.14, ease:'power3.out', clearProps:'all'});
    document.addEventListener('click', event => {
      const link = event.target.closest('a[href]');
      if (!link || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0 || link.target || link.download) return;
      const url = new URL(link.href, location.href);
      if (url.origin !== location.origin || url.hash || url.pathname === location.pathname || url.search.includes('export=') || url.pathname.startsWith('/system-admin/')) return;
      event.preventDefault();
      gsap.to('.page-veil', {y:'0%',duration:.18,ease:'power2.in',onComplete:()=>location.assign(url.href)});
    });
    window.addEventListener('pageshow', () => gsap.set('.page-veil', {y:'100%'}));
  }
})();
