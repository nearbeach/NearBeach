from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter
from NearBeach.views.api_v1 import (
    administration_api_view,
    change_task_api_view,
    coffee_api_view,
    customer_api_view,
    diagnostic_api_view,
    gdpr_admin_api_view,
    kanban_board_api_view,
    kanban_card_api_view,
    kanban_property_api_view,
    object_status_admin_api_view,
    notification_api_view,
    organisation_api_view,
    planner_event_api_view,
    project_api_view,
    sprint_api_view,
    public_link_api_view,
    request_for_change_api_view,
    requirement_api_view,
    requirement_item_api_view,
    scheduled_object_api_view,
    task_api_view,
)
from NearBeach.views.api_v1.search import (
    potential_object_links,
)

# Create the router for our view sets
router = SimpleRouter()
router.register(r'administration/diagnostic', diagnostic_api_view.DiagnosticViewSet, basename='administration_diagnostic')
router.register(r'administration/gdpr', gdpr_admin_api_view.GdprAdminViewSet, basename='administration_gdpr')
router.register(r'administration/group', administration_api_view.GroupAdminViewSet, basename='administration_group')
router.register(r'administration/object_status/(?P<destination>project|requirement_item|requirement|task)', object_status_admin_api_view.ObjectStatusAdminViewSet, basename='administration_object_status')
router.register(r'administration/permission_set', administration_api_view.PermissionSetAdminViewSet, basename='administration_permission_set')
router.register(r'administration/user_group', administration_api_view.UserGroupAdminViewSet, basename='administration_user_group')
router.register(r'administration/user', administration_api_view.UserAdminViewSet, basename='administration_user')
router.register(r'coffee', coffee_api_view.CoffeeViewSet, basename='coffee')
router.register(r'data/potential_object_links', potential_object_links.PotentialObjectLinksViewSet, basename='potential_object_links')
router.register(r'kanban_board/(?P<kanban_board_id>\d+)/kanban_column', kanban_property_api_view.KanbanColumnViewSet, basename='kanban_column')
router.register(r'kanban_board/(?P<kanban_board_id>\d+)/kanban_level', kanban_property_api_view.KanbanLevelViewSet, basename='kanban_level')
router.register(r'kanban_board/(?P<kanban_board_id>\d+)/kanban_card', kanban_card_api_view.KanbanCardViewSet, basename='kanban_card')
router.register(r'kanban_board', kanban_board_api_view.KanbanBoardViewSet, basename="kanban_board")
router.register(r'notification', notification_api_view.NotificationViewSet, basename='notification')
router.register(r'organisation/(?P<organisation_id>\d+)/customer', customer_api_view.CustomerViewSet, basename='customer')
router.register(r'organisation', organisation_api_view.OrganisationViewSet, basename='organisation')
router.register(r'planner_event', planner_event_api_view.PlannerEventViewSet, basename='planner_event')
router.register(r'project', project_api_view.ProjectViewSet, basename='project')
router.register(r'sprint', sprint_api_view.SprintViewSet, basename='sprint')
router.register(r'public_link', public_link_api_view.PublicLinkViewSet, basename='public_link')
router.register(r'request_for_change/(?P<request_for_change_id>\d+)/change_task', change_task_api_view.ChangeTaskViewSet, basename='change_task')
router.register(r'request_for_change', request_for_change_api_view.RequestForChangeViewSet, basename='request_for_change')
router.register(r'requirement/(?P<requirement_id>\d+)/requirement_item', requirement_item_api_view.RequirementItemViewSet, basename='requirement_item')
router.register(r'requirement', requirement_api_view.RequirementViewSet, basename='requirement')
router.register(r'scheduled_object', scheduled_object_api_view.ScheduledObjectViewSet, basename='scheduled_object')
router.register(r'task', task_api_view.TaskViewSet, basename='task')

urlpatterns = [
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('', include(router.urls)),
]