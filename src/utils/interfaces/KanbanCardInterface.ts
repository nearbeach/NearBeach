import type {KanbanCardPriorityInterface} from "@/utils/interfaces/stores/KanbanCardPriorityInterface.ts";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";

export interface KanbanCardInterface {
    id: number,
    date_created: string | null,
    description: string,
    priority: KanbanCardPriorityInterface,
    sort_number: number,
    kanban_column: KanbanColumnLevelInterface,
    kanban_level: KanbanColumnLevelInterface,
    project: number | null,
    task: number | null,
    title: string,
    requirement: number | null,
    requirement_item: number | null,
}
