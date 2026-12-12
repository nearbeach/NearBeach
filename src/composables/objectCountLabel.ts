// composable/objectCountLabel

/**
 * "No objects", "1 object" or "5 objects" - petite-vue-i18n has no plural rule in use here, so there is a key for each.
 * Pass the i18n `t` function.
 */
export function objectCountLabel(t: (key: string, values?: Record<string, unknown>) => string, count: number): string {
    if (count === 0) {
        return t("object_status_page.no_objects");
    }

    return count === 1 ? t("object_status_page.one_object") : t("object_status_page.many_objects", {count});
}
