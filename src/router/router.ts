import {createRouter, createWebHistory, type RouteLocationNormalized} from "vue-router";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useObjectMetaDataStore} from "@/stores/object_meta_data/object_meta_data.ts";
import {useUserStore} from "@/stores/user/user.ts";
import {applyTheme} from "@/composables/useTheme.ts";
import {useDocumentationStore} from "@/stores/documentation/documentation.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import BadRequestPage from "@/components/error/BadRequestPage/BadRequestPage.vue";
import ServerErrorPage from "@/components/error/ServerErrorPage/ServerErrorPage.vue";
import ForbiddenPage from "@/components/error/ForbiddenPage/ForbiddenPage.vue";
import {useErrorStore} from "@/stores/error/error.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {
	ADMIN_GROUP,
	ADMIN_PERMISSION_SET,
	ADMIN_USER,
	LEVEL_CREATE,
	LEVEL_VIEW,
	READ_FIELDS,
} from "@/utils/administration.ts";

// Async components
const CustomerPage = () =>
	import("@/components/customer/customer_page/CustomerPage.vue");
const DashboardPage = () =>
	import("@/components/dashboard/dashboard_page/DashboardPage.vue");
const NewNotification = () =>
	import("@/components/notification/new_notification/NewNotification.vue");
const NotificationPage = () =>
	import("@/components/notification/notification_page/NotificationPage.vue");
const SearchNotificationPage = () =>
	import("@/components/notification/search_notification/SearchNotificationPage.vue");
const SettingsPage = () =>
	import("@/components/settings/settings_page/SettingsPage.vue");
const GdprWizardPage = () =>
	import("@/components/administration/gdpr/gdpr_wizard_page/GdprWizardPage.vue");
const ObjectStatusListPage = () =>
	import("@/components/administration/object_status/object_status_list/ObjectStatusListPage.vue");
const ObjectStatusPage = () =>
	import("@/components/administration/object_status/object_status_page/ObjectStatusPage.vue");
const DiagnosticPage = () =>
	import("@/components/administration/diagnostic/diagnostic_page/DiagnosticPage.vue");
const SearchPermissionSetPage = () =>
	import("@/components/administration/permission_set/search_permission_set/SearchPermissionSetPage.vue");
const NewPermissionSet = () =>
	import("@/components/administration/permission_set/new_permission_set/NewPermissionSet.vue");
const PermissionSetPage = () =>
	import("@/components/administration/permission_set/permission_set_page/PermissionSetPage.vue");
const SearchGroupPage = () =>
	import("@/components/administration/group/search_group/SearchGroupPage.vue");
const NewGroup = () =>
	import("@/components/administration/group/new_group/NewGroup.vue");
const GroupPage = () =>
	import("@/components/administration/group/group_page/GroupPage.vue");
const SearchUserPage = () =>
	import("@/components/administration/user/search_user/SearchUserPage.vue");
const NewUser = () =>
	import("@/components/administration/user/new_user/NewUser.vue");
const UserPage = () =>
	import("@/components/administration/user/user_page/UserPage.vue");
const NewObject = () =>
	import("@/components/new_object/NewObject.vue");
const NewOrganisation = () =>
	import("@/components/organisation/new_organisation/NewOrganisation.vue");
const NewCustomer = () =>
	import("@/components/customer/new_customer/NewCustomer.vue");
const PublicLinkPage = () =>
	import("@/components/public_link/PublicLinkPage.vue");
const OrganisationPage = () =>
	import("@/components/organisation/organisation_page/OrganisationPage.vue");
const NotFoundPage = () =>
	import("@/components/error/NotFoundPage/NotFoundPage.vue");
const ProjectPage = () =>
	import("@/components/project/ProjectPage.vue");
const SprintListPage = () => import("@/components/sprint/sprint_list_page/SprintListPage.vue");
const NewSprint = () => import("@/components/sprint/new_sprint/NewSprint.vue");
const SprintPage = () => import("@/components/sprint/sprint_page/SprintPage.vue");
const SearchPage = () => import("@/components/search/SearchPage.vue");
const SearchOrganisationPage = () => import("@/components/organisation/search_organisation/SearchOrganisationPage.vue");
const TaskPage = () => import("@/components/task/TaskPage.vue");
const RequirementPage = () => import("@/components/requirement/RequirementPage.vue");
const RequirementItemPage = () => import("../components/requirement_item/requirement_item_page/RequirementItemPage.vue");
const RequestForChangePage = () => import("@/components/request_for_change/RequestForChange.vue");
const ChangeTaskPage = () => import("@/components/change_task/change_task_page/ChangeTaskPage.vue");
const NewChangeTask = () => import("@/components/change_task/new_change_task/NewChangeTask.vue");
const EditKanbanBoardPage = () => import("@/components/kanban_board/edit_kanban_board/EditKanbanBoardPage.vue");
const KanbanBoardPage = () => import("@/components/kanban_board/KanbanBoardPage.vue");
const ProfilePage = () => import("@/components/profile/profile_page/ProfilePage.vue");
const NewScheduledObject = () => import("@/components/scheduled_object/new_scheduled_object/NewScheduledObject.vue");
const ScheduledObjectPage = () => import("@/components/scheduled_object/scheduled_object_page/ScheduledObjectPage.vue");
const NewRequirementItem = () => import("@/components/requirement_item/new_requirement_item/NewRequirementItem.vue");

// Define functions
async function fetchObjectMetaData(): Promise<boolean> {
	const errorStore = useErrorStore();
	const permissionStore = usePermissionStore();
	const objectMetaDataStore = useObjectMetaDataStore();
	const userStore = useUserStore();

	// Use fetch to get data
	try {
		const response = await fetch(
			"/api/v1/user/initial_data/",
			{
				method: "GET",
				headers: {
					"Content-Type": "application/json",
					"X-CSRFTOKEN": getCsrfToken(),
				},
			}
		);
		if (!response.ok) {
			errorStore.setError(response.statusText);

			// Let the router guard redirect - pushing from inside the guard loops forever
			return false;
		}

		// Fetch data
		const result = await response.json();

		// Update and process permission store
		permissionStore.$patch({
			permissionData: result.permissions,
		});
		permissionStore.processPermissionData();

		// Update object meta data
		objectMetaDataStore.$patch({
			all_groups: result.all_groups,
			object_status: result.object_status,
			object_types: result.object_types,
			tags: result.tags,
			customer_titles: result.customer_titles,
		});

		// Update user
		userStore.$patch({
			id: result.id,
			username: result.username,
			first_name: result.first_name,
			last_name: result.last_name,
			email: result.email,
			is_superuser: result.is_superuser === true,
			profile_picture: result.profile_picture,
			profile_picture_path: result.profile_picture_path,
			theme: result.theme,
		});
		applyTheme(result.theme);

		return true;
	} catch (error) {
		errorStore.setError(error);

		// Let the router guard redirect - pushing from inside the guard loops forever
		return false;
	}
}

// Define the routes
const routes = [
	{
		path: "/",
		component: DashboardPage,
		name: "Dashboard",
		meta: {
			destination: "dashboard",
            title: "Dashboard",
		},
	},
	{
		path: "/project",
		meta: {
			destination: "project",
		},
		children: [
			{
                path: "",
                component: SearchPage,
                name: "SearchProject",
                meta: {title: "Search Projects"}
            },
			{
                path: "new",
                component: NewObject,
                name: "NewProject",
                meta: {title: "New Project"}
            },
			{
				path: ":id",
				component: ProjectPage,
				name: "Project",
				meta: {title: (route: RouteLocationNormalized) => `Project ${route.params.id}`}
			},
		],
	},
	{
		path: "/sprint",
		meta: {
			destination: "sprint",
		},
		children: [
			{
				path: "",
				component: SprintListPage,
				name: "SearchSprint",
				meta: {title: "Search Sprints"}
			},
			{
				path: "new",
				component: NewSprint,
				name: "NewSprint",
				meta: {title: "New Sprint"}
			},
			{
				path: ":id",
				component: SprintPage,
				name: "Sprint",
				meta: {title: (route: RouteLocationNormalized) => `Sprint ${route.params.id}`}
			},
		],
	},
	{
		path: "/public_link",
		meta: {
			destination: "public_link",
		},
		children: [
			{
                path: "",
                component: NotFoundPage,
                name: "NotFound",
                title: "NearBeach - Public Link",
            },
			{
                path: ":id",
                component: PublicLinkPage,
                name: "PublicLink",
                title: "NearBeach - Public Link",
            },
		]
	},
	{
		path: "/organisation",
		meta: {
			destination: "organisation",
		},
		children: [
			{
                path: "",
                component: SearchOrganisationPage,
                name: "SearchOrganisation",
                title: "Search Organisations",
            },
			{
                path: "new",
                component: NewOrganisation,
                name: "NewOrganisation",
                title: "New Organisation",
            },
			{
                path: ":id",
                component: OrganisationPage,
                name: "Organisation",
                props: true,
                title: (router: RouteLocationNormalized) => `Organisation ${router.params.id}`,
            },
			{
                path: ":parentId/customer/new",
                component: NewCustomer,
                name: "NewCustomer",
                props: true,
                title: "New Customer",
            },
			{
                path: ":parentId/customer/:id",
                component: CustomerPage,
                name: "Customer",
                props: true,
                title: (router: RouteLocationNormalized) => `Customer ${router.params.customerId}`,
            },
		]
	},
	{
		// Administration - the hub is open to anyone with an administration permission, each area says who else
		path: "/settings",
		meta: {
			requiresAdministration: true,
		},
		children: [
			{
				path: "",
				component: SettingsPage,
				name: "Settings",
				meta: {title: "Settings"},
			},
			{
				// Whoever can view the area may open it; creating needs more
				path: "permission_set",
				meta: {adminPermission: {fields: READ_FIELDS.permission_set, level: LEVEL_VIEW}},
				children: [
					{
						path: "",
						component: SearchPermissionSetPage,
						name: "SearchPermissionSet",
						meta: {title: "Search Permission Sets"},
					},
					{
						path: "new",
						component: NewPermissionSet,
						name: "NewPermissionSet",
						meta: {
							title: "New Permission Set",
							adminPermission: {fields: [ADMIN_PERMISSION_SET], level: LEVEL_CREATE},
						},
					},
					{
						path: ":id",
						component: PermissionSetPage,
						name: "PermissionSet",
						meta: {title: (route: RouteLocationNormalized) => `Permission Set ${route.params.id}`},
					},
				],
			},
			{
				// Whoever can view the area may open it; creating needs more
				path: "group",
				meta: {adminPermission: {fields: READ_FIELDS.group, level: LEVEL_VIEW}},
				children: [
					{
						path: "",
						component: SearchGroupPage,
						name: "SearchGroup",
						meta: {title: "Search Groups"},
					},
					{
						path: "new",
						component: NewGroup,
						name: "NewGroup",
						meta: {
							title: "New Group",
							adminPermission: {fields: [ADMIN_GROUP], level: LEVEL_CREATE},
						},
					},
					{
						path: ":id",
						component: GroupPage,
						name: "Group",
						meta: {title: (route: RouteLocationNormalized) => `Group ${route.params.id}`},
					},
				],
			},
			{
				// Whoever can view the area may open it; creating needs more
				path: "user",
				meta: {adminPermission: {fields: READ_FIELDS.user, level: LEVEL_VIEW}},
				children: [
					{
						path: "",
						component: SearchUserPage,
						name: "SearchUser",
						meta: {title: "Search Users"},
					},
					{
						path: "new",
						component: NewUser,
						name: "NewUser",
						meta: {
							title: "New User",
							adminPermission: {fields: [ADMIN_USER], level: LEVEL_CREATE},
						},
					},
					{
						path: ":id",
						component: UserPage,
						name: "User",
						meta: {title: (route: RouteLocationNormalized) => `User ${route.params.id}`},
					},
				],
			},
			{
				path: "gdpr",
				component: GdprWizardPage,
				name: "GdprWizard",
				meta: {title: "GDPR Wizard", requiresSuperuser: true},
			},
			{
				path: "object_status",
				meta: {requiresSuperuser: true},
				children: [
					{
						path: "",
						component: ObjectStatusListPage,
						name: "ObjectStatusList",
						meta: {title: "Object Status List"},
					},
					{
						path: ":destination",
						component: ObjectStatusPage,
						name: "ObjectStatus",
						meta: {title: (route: RouteLocationNormalized) => `Status Editor - ${route.params.destination}`},
					},
				],
			},
			{
				path: "diagnostic",
				component: DiagnosticPage,
				name: "Diagnostic",
				meta: {title: "Diagnostic Information", requiresSuperuser: true},
			},
			{
				path: "notification",
				meta: {requiresSuperuser: true},
				children: [
					{
						path: "",
						component: SearchNotificationPage,
						name: "SearchNotification",
						meta: {title: "Search Notifications"},
					},
					{
						path: "new",
						component: NewNotification,
						name: "NewNotification",
						meta: {title: "New Notification"},
					},
					{
						path: ":id",
						component: NotificationPage,
						name: "Notification",
						meta: {title: (route: RouteLocationNormalized) => `Notification ${route.params.id}`},
					},
				],
			},
		],
	},
	{
		path: "/kanban_board",
		meta: {
			destination: "kanban_board",
		},
		children: [
			{
                path: "",
                component: SearchPage,
                name: "SearchKanbanBoard",
                title: "Search Kanban Boards",
            },
			{
                path: "new",
                component: NewObject,
                name: "NewKanbanBoard",
                title: "New Kanban Board",
            },
			{
                path: ":id",
                component: KanbanBoardPage,
                name: "KanbanBoard",
                title: (router: RouteLocationNormalized) => `Kanban Board ${router.params.id}`,
            },
			{
                path: ":id/edit",
                component: EditKanbanBoardPage,
                name: "EditKanbanBoard",
                title: (router: RouteLocationNormalized) => `Edit Kanban Board ${router.params.id}`,
            },
			{
                path: ":parentId/kanban_card/:id",
                component: KanbanBoardPage, // TODO - change this to a separate page for kanban card page
                name: "KanbanCard",
                props: true,
                title: (router: RouteLocationNormalized) => `Kanban Card ${router.params.kanbanCardId}`,
            },
		],
	},
	{
		path: "/requirement",
		meta: {
			destination: "requirement",
		},
		children: [
			{
                path: "",
                component: SearchPage,
                name: "SearchRequirement",
                title: "Search Requirement",
            },
			{
                path: "new",
                component: NewObject,
                name: "NewRequirement",
                title: "New Requirement",
            },
			{
                path: ":id",
                component: RequirementPage,
                name: "Requirement",
                title: (router: RouteLocationNormalized) => `Requirement ${router.params.id}`,
            },
			{
				path: ":parentId/requirement_item/new",
				component: NewRequirementItem,
				name: "NewRequirementItem",
				props: true,
				title: () => 'New Requirement Item'
			},
			{
				path: ":parentId/requirement_item/:id",
				component: RequirementItemPage,
				meta: {
					destination: "requirement_item",
				},
				name: "RequirementItem",
				props: true,
                title: (router: RouteLocationNormalized) => `Requirement Item ${router.params.id}`,
			},
		],
	},
	{
		path: "/task",
		meta: {
			destination: "task",
		},
		children: [
			{
                path: "",
                component: SearchPage,
                name: "SearchTask",
                title: "Search Task",
            },
			{
                path: "new",
                component: NewObject,
                name: "NewTask",
                title: "New Task",
            },
			{
                path: ":id",
                component: TaskPage,
                name: "Task",
                title: (router: RouteLocationNormalized) => `Task ${router.params.id}`,
            },
		],
	},
	{
		path: "/scheduled_object",
		meta: {
			destination: "scheduled_object",
		},
		children: [
			{
				path: "",
				component: SearchPage,
				name: "SearchScheduledObject",
				meta: {title: "Search Scheduled Objects"},
			},
			{
				path: "new",
				component: NewScheduledObject,
				name: "NewScheduledObject",
				meta: {title: "New Scheduled Object"},
			},
			{
				path: ":id",
				component: ScheduledObjectPage,
				name: "ScheduledObject",
				meta: {title: (route: RouteLocationNormalized) => `Scheduled Object ${route.params.id}`},
			},
		],
	},
	{
		path: "/request_for_change",
		meta: {
			destination: "request_for_change",
		},
		children: [
			{
                path: "",
                component: SearchPage,
                name: "SearchRequestForChange",
                meta: {title: "Search Request For Change"},
            },
			{
                path: "new",
                component: NewObject,
                name: "NewRequestForChange",
                meta: {title: "New Request For Change"},
            },
			{
                path: ":id",
                component: RequestForChangePage,
                name: "RequestForChange",
                meta: {title: (route: RouteLocationNormalized) => `Request for Change ${route.params.id}`},
            },
			{
				path: ":parentId/change_task/new",
				component: NewChangeTask,
				name: "NewChangeTask",
				props: true,
				meta: {title: "New Change Task"},
			},
			{
				path: ":parentId/change_task/:id",
				component: ChangeTaskPage,
				meta: {
					destination: "change_task",
					title: (route: RouteLocationNormalized) => `Change Task ${route.params.id}`,
				},
				name: "ChangeTask",
				props: true,
			},
		],
	},
	// Errors
	{
		path: "/bad-request",
		name: "bad-request",
		meta: {
			destination: "bad-request",
            title: "Bad Request",
		},
		component: BadRequestPage,
	},
	{
		path: "/forbidden",
		name: "forbidden",
		meta: {
			destination: "forbidden",
            title: "Forbidden",
		},
		component: ForbiddenPage,
	},
	{
		path: "/not-found",
		name: "not-found",
		meta: {
			destination: "not-found",
            title: "Not Found",
		},
		component: NotFoundPage,
	},
	{
		path: "/server-error",
		name: "server-error",
		meta: {
			destination: "server-error",
            title: "Server Error",
		},
		component: ServerErrorPage,
	},
	{
		// No destination - every signed-in user may edit their own profile
		path: "/profile",
		component: ProfilePage,
		name: "profile",
		meta: {
			title: "My Profile",
		},
	},
	// Fallback page
	{
		path: "/:catchAll(.*)*",
		component: NotFoundPage,
	},
];

// Router setup
const router = createRouter({
	history: createWebHistory(),
	routes,
});

router.beforeEach(async (to) => {
	// Setup store
	const permissionStore = usePermissionStore();
	const destination: string | undefined = to.meta.destination as string | undefined;
	const documentationStore = useDocumentationStore();
	const objectStore = useObjectStore();

	// Check the user permissions have been loaded - skip on error pages, so a
	// failed fetch can redirect to them without fetching again
	const isErrorPage = ["forbidden", "not-found", "server-error"].includes(destination ?? "");
	if (!permissionStore.is_loaded && !isErrorPage) {
		const isLoaded = await fetchObjectMetaData();
		if (!isLoaded) {
			return "/server-error";
		}
	}

	// Clean up store data on route change
	documentationStore.resetDocumentation();
	objectStore.resetObject();

    // Set the title
    const title = to.meta.title ?? "NearBeach";
    document.title = typeof title === "string" ? title : "NearBeach";

    // Move focus to main-title
    const mainTitleElement: HTMLElement | null = document.getElementById("main-title");
    if (mainTitleElement !== null) {
        mainTitleElement.focus();
    }

	// Administration areas - the backend checks again, this only saves the user a page of errors
	const userStore = useUserStore();
	if (to.meta.requiresSuperuser && !userStore.is_superuser) {
		return "/forbidden";
	}
	if (to.meta.requiresAdministration && !userStore.is_superuser && !permissionStore.hasAdministrationPermission) {
		return "/forbidden";
	}

	// Areas guarded by an administration level
	const adminPermission = to.meta.adminPermission as { fields: string[], level: number } | undefined;
	if (
		adminPermission !== undefined
		&& !userStore.is_superuser
		&& !permissionStore.hasAdministrationLevel(adminPermission.fields, adminPermission.level)
	) {
		return "/forbidden";
	}

	// Validated the permissions
	if (destination === undefined) {
		return true;
	} else if (permissionStore.hasPermission(destination)) {
		return true;
	} else {
		return "/forbidden";
	}
});

export {routes};

export default router;
