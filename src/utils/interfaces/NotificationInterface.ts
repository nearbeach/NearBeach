export type NotificationLocationType = "all" | "dashboard" | "login";

export interface NotificationInterface {
    id: number,
    header: string,
    message: string,
    start_date: string,
    end_date: string,
    location: NotificationLocationType,
}

// What is shown on the dashboard and login screen
export type ActiveNotificationInterface = Pick<NotificationInterface, "id" | "header" | "message">;

// What the form edits and sends - dates are ISO strings
export type NotificationPayloadInterface = Omit<NotificationInterface, "id">;
