(() => {
  let savedLocale = null;
  try {
    savedLocale = localStorage.getItem("polyemergence-locale");
  } catch {
    // Language detection still works when browser storage is unavailable.
  }

  const systemLocale = (navigator.languages?.[0] || navigator.language || "en").toLowerCase();
  const locale = savedLocale === "zh" || savedLocale === "en"
    ? savedLocale
    : systemLocale.startsWith("zh") ? "zh" : "en";

  // The redirect would otherwise replace the external referrer with our root.
  // Only the origin survives, once, in the current tab.
  try {
    sessionStorage.removeItem("polyemergence-entry-origin");
    const entry = new URL(document.referrer);
    if (entry.protocol === "https:" && entry.origin !== location.origin) {
      sessionStorage.setItem("polyemergence-entry-origin", JSON.stringify({
        origin: entry.origin, path: `/${locale}/`, time: Date.now()
      }));
    }
  } catch (_) {}
  location.replace(`/${locale}/${location.search}${location.hash}`);
})();
