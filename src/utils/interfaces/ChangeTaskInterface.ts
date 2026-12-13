import type {UserInterface} from "@/utils/interfaces/stores/UserInterface.ts";
import type {GroupInterface} from "@/utils/interfaces/stores/GroupInterface.ts";
import type {RfcEnumInterface} from "@/utils/interfaces/RequestForChangeInterface.ts";

export interface ChangeTaskBlockerInterface {
    id: number,
    title: string,
    status: RfcEnumInterface,
}

export interface ChangeTaskInterface {
    id: number,
    title: string,
    description: string,
    start_date: string,
    end_date: string,
    seconds: number,
    assigned_user: UserInterface,
    qa_user: UserInterface,
    required_by: string,
    status: RfcEnumInterface,
    is_downtime: boolean,
    is_blocked: boolean,
    blocked_by: ChangeTaskBlockerInterface[],
    request_for_change: number,
    parent_group_list?: GroupInterface[],
}
