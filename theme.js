(() => {
  const root = document.documentElement;
  const key = "homepage-theme";
  const light = "light";
  const dark = "dark";

  try {
    const stored = localStorage.getItem(key);
    if (stored === light || stored === dark) root.dataset.theme = stored;
  } catch (_) {
    // The switch remains usable when browser storage is disabled.
  }

  const button = document.querySelector("[data-theme-toggle]");
  if (!button) return;

  const sunIcon = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/></svg>';
  const moonIcon = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20.2 15.1A8.5 8.5 0 0 1 8.9 3.8 8.6 8.6 0 1 0 20.2 15.1Z"/></svg>';

  function updateButton() {
    const isDark = root.dataset.theme === dark;
    button.innerHTML = isDark ? sunIcon : moonIcon;
    button.setAttribute("aria-label", `Switch to ${isDark ? "light" : "dark"} theme`);
    button.setAttribute("aria-pressed", String(isDark));
    const themeColor = document.querySelector('meta[name="theme-color"]');
    if (themeColor) themeColor.content = isDark ? "#17231f" : "#faf6eb";
  }

  button.addEventListener("click", () => {
    const next = root.dataset.theme === dark ? light : dark;
    root.dataset.theme = next;
    try { localStorage.setItem(key, next); } catch (_) { /* no-op */ }
    updateButton();
  });
  updateButton();
})();
