import type {UserInterface} from "@/utils/interfaces/stores/UserInterface.ts";
import type {GroupInterface} from "@/utils/interfaces/stores/GroupInterface.ts";

// The enums come back from the API as {value, label}
export interface RfcEnumInterface {
    value: number,
    label: string,
}

export interface RequestForChangeInterface {
    id: number,
    title: string,
    description: string,
    type: RfcEnumInterface | null,
    implementation_start_date: string | null,
    implementation_end_date: string | null,
    implementation_release_date: string | null,
    version_number: string,
    status: RfcEnumInterface,
    lead: UserInterface | null,
    priority: RfcEnumInterface,
    risk: RfcEnumInterface,
    impact: RfcEnumInterface,
    risk_and_impact_analysis: string,
    implementation_plan: string,
    backout_plan: string,
    test_plan: string,
    group_list?: GroupInterface[],
}

export interface RfcApprovalInterface {
    group_approval_id: number,
    group: GroupInterface,
    approval: RfcEnumInterface,
    can_approve: boolean,
}
