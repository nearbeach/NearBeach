from rest_framework import viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from NearBeach.api_docs import apply_schema
from NearBeach.api_docs.api_v1.planner_event_docs import PLANNER_EVENT_SCHEMA
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.serializers.planner_event_serializer import PlannerEventSerializer
from NearBeach.services.PlannerEventService import PlannerEventService


@apply_schema(PLANNER_EVENT_SCHEMA)
class PlannerEventViewSet(viewsets.ModelViewSet):
    """
    The logged-in user's own planner events. There is no object permission decorator because an event is
    private to its owner - the service filters every query by `owner=request.user`, and the serializer checks
    the user can read the object an event is linked to.
    """

    queryset = PlannerEvent.objects.filter(is_deleted=False)
    serializer_class = PlannerEventSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    parser_classes = (MultiPartParser, JSONParser, FormParser)
    pagination_class = None

    def create(self, request, *args, **kwargs) -> Response:
        data, http_status = PlannerEventService(destination="planner_event", location_id=0).create(request)
        return Response(data=data, status=http_status)

    def destroy(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = PlannerEventService(destination="planner_event", location_id=pk).delete(request)
        return Response(data=data, status=http_status)

    def list(self, request, *args, **kwargs) -> Response:
        data, http_status = PlannerEventService(destination="planner_event", location_id=0).get_list(request)
        return Response(data=data, status=http_status)

    def partial_update(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = PlannerEventService(destination="planner_event", location_id=pk).update(request)
        return Response(data=data, status=http_status)

    def retrieve(self, request, pk, *args, **kwargs) -> Response:
        data, http_status = PlannerEventService(destination="planner_event", location_id=pk).retrieve(request)
        return Response(data=data, status=http_status)
