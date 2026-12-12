export interface KanbanColumnLevelInterface {
    id: number,
    name: string,
    sort_number: number,
    // Only columns have a property (Backlog, Normal, Blocked or Closed)
    property?: string,
}
