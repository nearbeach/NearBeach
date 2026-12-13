// stores/change_task/change_task.ts
import {defineStore} from "pinia";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import type {ChangeTaskInterface} from "@/utils/interfaces/ChangeTaskInterface.ts";

export interface ChangeTaskActionResult {
    status: number,
    // The parsed body when there was one (field errors on a 400)
    data: Record<string, string[]> | null,
}

export const useChangeTaskStore = defineStore("change_task", {
    state: () => ({
        is_loaded: false,
        parent_id: 0,
        task: null as ChangeTaskInterface | null,
    }),
    getters: {
        statusValue: (state): number => state.task?.status.value ?? 0,
    },
    actions: {
        _url(path: string = ""): string {
            return `/api/v1/request_for_change/${this.parent_id}/change_task/${this.task?.id}/${path}`;
        },
        async _send(path: string, method: string, body?: object): Promise<ChangeTaskActionResult> {
            const response = await safeFetch(
                this._url(path),
                {
                    method,
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFTOKEN": getCsrfToken(),
                    },
                    body: body === undefined ? undefined : JSON.stringify(body),
                },
            );

            let data: Record<string, string[]> | null = null;
            if (response.status === 400 || response.status === 423) {
                try {
                    data = await response.json();
                } catch {
                    data = null;
                }
            }

            return {status: response.status, data};
        },
        async load(parentId: number, id: number): Promise<number> {
            this.$reset();
            this.parent_id = parentId;

            const response = await safeFetch(`/api/v1/request_for_change/${parentId}/change_task/${id}/`);
            if (response.status === 200) {
                this.task = await response.json();
                this.is_loaded = true;
            }

            return response.status;
        },
        async patch(body: object): Promise<ChangeTaskActionResult> {
            return await this._write("", "PATCH", body);
        },
        async changeStatus(status: number): Promise<ChangeTaskActionResult> {
            return await this._write("status/", "POST", {status});
        },
        async addBlock(blockedBy: number): Promise<ChangeTaskActionResult> {
            return await this._write("block/", "POST", {blocked_by: blockedBy});
        },
        async removeBlock(blockerId: number): Promise<ChangeTaskActionResult> {
            return await this._write(`block/${blockerId}/`, "DELETE");
        },
        async remove(): Promise<ChangeTaskActionResult> {
            return await this._send("", "DELETE");
        },
        // Every change can move the status, the blocks and the seconds - so the task is re-read afterwards
        async _write(path: string, method: string, body?: object): Promise<ChangeTaskActionResult> {
            const result = await this._send(path, method, body);
            if (result.status >= 200 && result.status < 300) {
                const response = await safeFetch(this._url());
                if (response.status === 200) {
                    this.task = await response.json();
                }
            }
            return result;
        },
    },
});
