/** A full page load (not a router push), so the server can redirect the browser on to another site */
export function navigateTo(url: string): void {
    window.location.assign(url);
}
