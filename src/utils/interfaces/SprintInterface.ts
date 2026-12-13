export type SprintStatusType = "Draft" | "Current" | "Finished";

export interface SprintMemberInterface {
	sprint_object_assignment_id: number,
	object_type: "requirement_item" | "project" | "task",
	object_id: number,
	title: string,
	status_id: number,
	status: string,
	higher_order_status: string,
	story_point: number,
	start_date: string | null,
	end_date: string | null,
}

export interface SprintParentInterface {
	id: number,
	title: string,
}

export interface SprintInterface {
	id: number,
	title: string,
	status: SprintStatusType,
	total_story_points: number,
	completed_story_points: number,
	start_date: string,
	end_date: string,
	project: SprintParentInterface | null,
	requirement: SprintParentInterface | null,
	members: SprintMemberInterface[],
	/** The user's permission level on the project or requirement that owns the sprint */
	user_level: number,
}

export interface SprintListItemInterface {
	id: number,
	title: string,
	status: SprintStatusType,
	parent_destination: "project" | "requirement",
	parent_id: number,
	parent_title: string,
	total_story_points: number,
	completed_story_points: number,
	start_date: string,
	end_date: string,
}

export interface PotentialSprintMemberInterface {
	object_type: "requirement_item" | "project" | "task",
	object_id: number,
	title: string,
	status: string,
}
