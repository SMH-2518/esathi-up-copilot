// Run immediately after <body> so the saved palette is in place before the page is painted.
(() => {
  const key = "esathi_theme";
  function apply(dark) {
    document.body.classList.toggle("dark-mode", dark);
    document.documentElement.style.colorScheme = dark ? "dark" : "light";
    document.querySelectorAll("[data-theme-toggle]").forEach(button => {
      button.setAttribute("aria-pressed", String(dark));
    });
  }
  function restore() {
    try { apply(localStorage.getItem(key) === "dark"); }
    catch { apply(document.body.classList.contains("dark-mode")); }
  }
  restore();
  document.addEventListener("DOMContentLoaded", () => {
    apply(document.body.classList.contains("dark-mode"));
    document.querySelectorAll("[data-theme-toggle]").forEach(button => {
      button.addEventListener("click", () => {
        const dark = !document.body.classList.contains("dark-mode");
        apply(dark);
        try { localStorage.setItem(key, dark ? "dark" : "light"); } catch { /* session only */ }
      });
    });
  });
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === null) restore();
  });
})();
