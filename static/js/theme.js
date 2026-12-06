(() => { try { document.documentElement.dataset.theme = localStorage.getItem('medistaff-theme') || 'light'; } catch (_) {} })();
