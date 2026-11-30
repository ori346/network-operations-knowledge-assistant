const THEME_STORAGE_KEY = "noka-theme"

export type Theme = "dark" | "light"

/**
 * Runtime theme state. Initial application happens in the pre-paint
 * script in index.html (before the bundle loads, to avoid a flash);
 * these functions own runtime toggling. Dark is the default (NOC
 * context); the class on <html> flips every PatternFly token.
 */
export function getTheme(): Theme {
  return readStoredTheme()
}

export function toggleTheme(): Theme {
  const next: Theme = readStoredTheme() === "dark" ? "light" : "dark"
  applyTheme(next)
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next)
  } catch {
    /* storage unavailable — theme applies for this visit only */
  }
  return next
}

function readStoredTheme(): Theme {
  try {
    return localStorage.getItem(THEME_STORAGE_KEY) === "light" ? "light" : "dark"
  } catch {
    return "dark"
  }
}

function applyTheme(theme: Theme): void {
  document.documentElement.classList.toggle("pf-v6-theme-dark", theme === "dark")
  document.documentElement.style.colorScheme = theme
}
