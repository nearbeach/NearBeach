import type {UserInterface} from "@/utils/interfaces/stores/UserInterface.ts";
import type {GroupInterface} from "@/utils/interfaces/stores/GroupInterface.ts";
import type {PriorityInterface} from "@/utils/interfaces/stores/PriorityInterface.ts";
import type {StatusInterface} from "@/utils/interfaces/stores/StatusInterface.ts";
import type {OrganisationInterface} from "@/utils/interfaces/stores/OrganisationInterface.ts";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";
import type {KanbanStatusInterface} from "@/utils/interfaces/stores/KanbanStatusInterface.ts";
import type {ObjectTypeEnums} from "whelk-ui";

export interface ObjectInterface {
	id: number,
	title: string,
	description: string,
	organisation: OrganisationInterface,
	status: StatusInterface | KanbanStatusInterface,
	parent_destination: string,
	parent_id: number,
	priority: PriorityInterface,
	story_point: number,
	start_date: string,
	end_date: string,
	group_list: GroupInterface[],
	parent_group_list: GroupInterface[],
	user_list: UserInterface[],
	date_created: string,
	date_modified: string,
	destination: string,
	is_loaded: boolean,
	kanban_column: KanbanColumnLevelInterface[],
	kanban_level: KanbanColumnLevelInterface[],
	object_type: ObjectTypeEnums | null,
}