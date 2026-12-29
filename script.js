document.querySelector('.theme-toggle').addEventListener('click', () => {
  const root = document.documentElement;
  const light = root.dataset.theme !== 'light';
  if (light) root.dataset.theme = 'light';
  else delete root.dataset.theme;
  try { localStorage.theme = light ? 'light' : 'dark'; } catch (e) { /* storage blocked */ }
});
