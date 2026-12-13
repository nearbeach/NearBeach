// stores/request_for_change/request_for_change.ts
import {defineStore} from "pinia";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import type {RequestForChangeInterface, RfcApprovalInterface} from "@/utils/interfaces/RequestForChangeInterface.ts";

export interface RfcActionResult {
    status: number,
    // The parsed body when there was one (field errors on a 400)
    data: Record<string, string[]> | null,
}

export const useRequestForChangeStore = defineStore("request_for_change", {
    state: () => ({
        approvals: [] as RfcApprovalInterface[],
        is_loaded: false,
        rfc: null as RequestForChangeInterface | null,
    }),
    getters: {
        canApprove: (state): boolean => state.approvals.some((row) => row.can_approve),
        statusValue: (state): number => state.rfc?.status.value ?? 0,
    },
    actions: {
        async _send(path: string, method: string, body?: object): Promise<RfcActionResult> {
            const response = await safeFetch(
                `/api/v1/request_for_change/${this.rfc?.id}/${path}`,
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
            if (response.status === 400) {
                try {
                    data = await response.json();
                } catch {
                    data = null;
                }
            }

            return {status: response.status, data};
        },
        async load(id: number): Promise<number> {
            this.$reset();

            const response = await safeFetch(`/api/v1/request_for_change/${id}/`);
            if (response.status === 200) {
                this.rfc = await response.json();
                this.is_loaded = true;
                await this.loadApprovals();
            }

            return response.status;
        },
        async loadApprovals(): Promise<void> {
            const response = await safeFetch(`/api/v1/request_for_change/${this.rfc?.id}/approvals/`);
            if (response.status === 200) {
                this.approvals = await response.json();
            }
        },
        async patch(body: object): Promise<RfcActionResult> {
            const result = await this._send("", "PATCH", body);
            if (result.status === 200) {
                await this._refresh();
            }
            return result;
        },
        // Submit, approve, reject and the status moves all change the status - so everything is re-read afterwards
        async submit(): Promise<RfcActionResult> {
            return await this._transition("submit/", {});
        },
        async approve(): Promise<RfcActionResult> {
            return await this._transition("approve/", {});
        },
        async reject(): Promise<RfcActionResult> {
            return await this._transition("reject/", {});
        },
        async changeStatus(status: number): Promise<RfcActionResult> {
            return await this._transition("status/", {status});
        },
        async _transition(path: string, body: object): Promise<RfcActionResult> {
            const result = await this._send(path, "POST", body);
            if (result.status === 200) {
                await this._refresh();
            }
            return result;
        },
        async _refresh(): Promise<void> {
            const response = await safeFetch(`/api/v1/request_for_change/${this.rfc?.id}/`);
            if (response.status === 200) {
                this.rfc = await response.json();
            }
            await this.loadApprovals();
        },
    },
});
