(() => {
  const root = document.getElementById('search');
  const note = document.getElementById('search-note');
  if (!root || !window.PagefindUI) return;
  if (note) note.hidden = true;
  new window.PagefindUI({
    element: '#search',
    showSubResults: true,
    showImages: false,
    translations: {
      placeholder: root.dataset.placeholder || 'Search'
    }
  });
})();
