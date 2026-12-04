(() => {
  const form = document.getElementById('history-filters');
  if (!form) return;
  form.hidden = false;
  const items = Array.from(document.querySelectorAll('.history-item'));
  const empty = document.getElementById('history-no-results');

  function norm(v) {
    return (v || '').trim();
  }

  function matches(item, key, value) {
    if (!value) return true;
    const raw = norm(item.dataset[key]);
    if (!raw) return false;
    if (key === 'languages') return raw.split('|').includes(value);
    if (key === 'organization' || key === 'occupation') return raw.split(/\s+/).includes(value);
    if (key === 'year') {
      const y = Number(value);
      const start = Number(item.dataset.start || y);
      const end = Number(item.dataset.end || start);
      return y >= start && y <= end;
    }
    return raw === value;
  }

  function apply() {
    const data = new FormData(form);
    let visibleProjects = 0;
    for (const item of items) {
      const ok = ['year', 'organization', 'occupation', 'language', 'difficulty', 'pride'].every((k) => matches(item, k, norm(data.get(k))));
      item.hidden = !ok;
      if (ok && item.dataset.kind === 'project') visibleProjects += 1;
    }
    if (empty) empty.hidden = visibleProjects !== 0;
  }

  form.addEventListener('input', apply);
  form.addEventListener('change', apply);
  form.addEventListener('reset', () => {
    window.requestAnimationFrame(apply);
  });
  apply();
})();
