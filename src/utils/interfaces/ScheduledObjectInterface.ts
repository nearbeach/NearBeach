export type ScheduledObjectType = "project" | "task" | "kanban_card";

export interface KanbanCardSetupInterface {
	kanban_board: number;
	kanban_column: number;
	kanban_level: number;
}

export interface FrequencyAttributeInterface {
	days_of_the_week?: string[];
	day_of_the_week?: string;
	days_before?: number;
}

/** The body the scheduled object endpoints accept */
export interface ScheduledObjectPayloadInterface {
	title: string;
	description: string;
	object_type: ScheduledObjectType;
	object_start_date: string;
	object_end_date: string;
	kanban_card_setup: KanbanCardSetupInterface | null;
	group_list: number[];
	frequency: string;
	frequency_attribute: FrequencyAttributeInterface;
	start_date: string;
	end_date: string | null;
	number_of_repeats: number;
	is_active: boolean;
}

/** What the scheduled object detail endpoint returns */
export interface ScheduledObjectInterface extends ScheduledObjectPayloadInterface {
	id: number;
	run_count: number;
	last_run: string | null;
	date_created: string;
	date_modified: string;
}
