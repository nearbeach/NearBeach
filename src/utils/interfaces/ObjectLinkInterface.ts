export interface ObjectLinkInterface {
    object_assignment_id: number;
    object_id: number;
    // Null when the user can not read the linked object (is_restricted)
    object_title: string | null;
    object_status: string | null;
    object_type: string;
    parent_link: string;
    link_relationship: string;
    reverse_relation: boolean;
    // True when the user can not read the linked object - its title and status are withheld
    is_restricted?: boolean;
}
