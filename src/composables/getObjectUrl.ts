// composable/getObjectUrl

import {useObjectStore} from "@/stores/object/object.ts";

// Define overload functions
export function getObjectUrl(suffix_folder: string) : string;
export function getObjectUrl(suffix_folder: string, suffix_id: number | string) : string;
export function getObjectUrl(suffix_folder: string, suffix_id: number | string, query_string: string) : string;

export function getObjectUrl(suffix_folder: string, suffix_id?: number | string, query_string? : string) : string {
    // Access the object store for the information we require
    const objectStore = useObjectStore();

    // Set each url part
    const parent_url = objectStore.parent_id === 0 ? "" : `${objectStore.parent_destination}/${objectStore.parent_id}/`;
    const destination_url = `${objectStore.destination}/${objectStore.id}/`;

    // Construct the suffix url
    let suffix_url = suffix_folder === "" ? "" : `${suffix_folder}/`;
    suffix_url += suffix_id === undefined || suffix_id === ""
        ? ""
        : `${suffix_id}/`;
    suffix_url += query_string === undefined ? "" : `${query_string}`;

    // Return the full url
    return `/api/v1/${parent_url}${destination_url}${suffix_url}`;
}