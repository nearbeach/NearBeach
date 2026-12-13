// composable/useTheme

export type ThemeName = "light" | "dark";

/** Light unless the value is exactly "dark" - so an unknown or missing theme never breaks the page */
export function normaliseTheme(theme: unknown): ThemeName {
    return theme === "dark" ? "dark" : "light";
}

/** Switch the whole app between the light and dark colour variables (the `.dark` class in the stylesheet) */
export function applyTheme(theme: unknown): ThemeName {
    const name = normaliseTheme(theme);
    document.documentElement.classList.toggle("dark", name === "dark");
    document.documentElement.style.colorScheme = name;

    return name;
}
