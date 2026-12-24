(() => {
  const box = document.querySelector('#issue-search');
  const input = box.querySelector('input');
  const panel = box.querySelector('#matches');
  const status = panel.querySelector('[role=status]');
  const links = panel.querySelector('#result-links');
  const source = new URL(box.dataset.index, document.baseURI);
  const normalize = value => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  let loading = false;
  let entries;

  function search() {
    const query = normalize(input.value.trim());
    panel.hidden = !query;
    links.replaceChildren();
    if (!query) return;
    if (!entries) {
      if (loading) return;
      loading = true;
      status.textContent = 'Loading newsletters…';
      const script = document.createElement('script');
      script.src = source.href;
      script.onload = () => {
        entries = window.newsletterIndex.map(item => ({
          ...item, keywords: normalize([item.title, item.date, item.text].join(' '))
        }));
        if (!panel.hidden) search();
      };
      script.onerror = () => {
        loading = false;
        status.textContent = 'Search unavailable. Try again or browse Archived Issues.';
      };
      document.head.append(script);
      return;
    }
    const terms = query.split(/\s+/);
    const results = entries.filter(item => terms.every(term => item.keywords.includes(term)));
    status.textContent = results.length ? results.length + (results.length === 1 ? ' issue' : ' issues') : 'No matches. Try another word or year.';
    for (const item of results) {
      const link = document.createElement('a');
      link.href = new URL('issues/' + item.id + '.html', source).href;
      const date = document.createElement('small');
      date.textContent = item.date;
      link.append(item.title, date);
      links.append(link);
    }
    panel.scrollTop = 0;
  }

  input.addEventListener('input', search);
  input.addEventListener('focus', search);
  input.addEventListener('click', search);
  box.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault();
      input.focus();
      panel.hidden = true;
    } else if (event.target === input && ['ArrowDown', 'Enter'].includes(event.key)) {
      event.preventDefault();
      if (panel.hidden) search();
      links.firstElementChild?.focus();
    }
  });
  document.addEventListener('pointerdown', event => {
    if (!box.contains(event.target)) panel.hidden = true;
  });
  box.addEventListener('focusout', event => {
    if (event.relatedTarget && !box.contains(event.relatedTarget)) panel.hidden = true;
  });
})();
