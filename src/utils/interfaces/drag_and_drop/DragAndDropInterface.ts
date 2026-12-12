import type {SourceInterface} from "@/utils/interfaces/drag_and_drop/SourceInterface.ts";

export interface DragAndDropInterface {
	// Tell the code if the item was dragged and dropped within same cell
	same_cell: boolean,

	// The source where the card came from
	source: SourceInterface,

	// The destination where the card went too
	destination: SourceInterface,

	// The object id
	object_id: number,
}