import datetime
import logging
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

from django.db import transaction
from django.db.models import F, Max, Q, QuerySet
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.misc.misc import ScheduledObject
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.organisation import Organisation
from NearBeach.models.project import ListOfProjectStatus, Project
from NearBeach.models.task import ListOfTaskStatus, Task
from NearBeach.services.AuditService import AuditService
from NearBeach.utils.enums.object_enums import ObjectTemplateType
from NearBeach.utils.scheduled_object.frequency import is_due

_logger = logging.getLogger(__name__)

# object type -> (model, status model, audit destination)
_BASE_OBJECTS: Dict[Any, Any] = {
    ObjectTemplateType.PROJECT: (Project, ListOfProjectStatus, "project"),
    ObjectTemplateType.TASK: (Task, ListOfTaskStatus, "task"),
}
_KANBAN_TITLE_MAX = 255


class ScheduledObjectRunService:
    """Creates the objects that are due today from the active scheduled objects (run daily from cron)"""

    @staticmethod
    def get_candidates(today: datetime.date) -> QuerySet[ScheduledObject]:
        """Active schedules inside their window and repeat limit, and not already run today"""
        return ScheduledObject.objects.select_related(
            "object_template", "creation_user",
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=today),
            Q(last_run__isnull=True) | Q(last_run__lt=today),
            Q(number_of_repeats__lt=0) | Q(run_count__lt=F("number_of_repeats")),
            is_deleted=False,
            is_active=True,
            start_date__lte=today,
        )

    @classmethod
    def get_due(cls, today: Optional[datetime.date] = None) -> List[ScheduledObject]:
        today = today or timezone.localdate()
        return [
            scheduled_object for scheduled_object in cls.get_candidates(today)
            if is_due(
                scheduled_object.frequency,
                scheduled_object.frequency_attribute,
                scheduled_object.start_date,
                scheduled_object.last_run,
                today,
            )
        ]

    @classmethod
    def run(cls, today: Optional[datetime.date] = None) -> Dict[str, int]:
        """Create every due object. One failing schedule is logged and skipped, never stops the rest."""
        today = today or timezone.localdate()
        created = failed = 0

        for scheduled_object in cls.get_due(today):
            try:
                with transaction.atomic():
                    cls.create_object(scheduled_object, today)
                created += 1
            except Exception:  # pylint: disable=broad-except
                _logger.exception("Scheduled object %s failed to run", scheduled_object.pk)
                failed += 1

        return {"created": created, "failed": failed}

    @classmethod
    def create_object(cls, scheduled_object: ScheduledObject, today: datetime.date) -> None:
        template = scheduled_object.object_template
        user = scheduled_object.creation_user
        # Stand-in for a request so the audit log records who the schedule belongs to
        request: Any = SimpleNamespace(user=user, META={})

        if template.type == ObjectTemplateType.KANBAN_CARD:
            created, destination = cls._create_kanban_card(scheduled_object, request, today), "kanban_card"
        else:
            created, destination = cls._create_base_object(scheduled_object, request, today)

        AuditService.record_create(request, destination, created)

        scheduled_object.last_run = today
        scheduled_object.run_count = scheduled_object.run_count + 1
        scheduled_object.save(update_fields=["last_run", "run_count"])

    @staticmethod
    def _object_dates(template_json: Dict[str, Any], today: datetime.date) -> Dict[str, Any]:
        """Start today at the template's time of day, and keep the template's length"""
        start = parse_datetime(template_json["start_date"]) if template_json.get("start_date") else None
        end = parse_datetime(template_json["end_date"]) if template_json.get("end_date") else None
        if start is None:
            return {}

        local_start = timezone.localtime(start) if timezone.is_aware(start) else start
        new_start = datetime.datetime.combine(today, local_start.time().replace(microsecond=0))
        new_start = timezone.make_aware(new_start) if timezone.is_naive(new_start) else new_start
        return {
            "start_date": new_start,
            "end_date": new_start + abs(end - start) if end else None,
        }

    @classmethod
    def _create_base_object(cls, scheduled_object: ScheduledObject, request: Any, today: datetime.date) -> Any:
        template = scheduled_object.object_template
        model, status_model, destination = _BASE_OBJECTS[template.type]

        status = status_model.objects.filter(is_deleted=False).order_by("sort_order").first()
        if status is None:
            raise ValueError(f"No {destination} status to create the object with")

        organisation_id = template.json.get("organisation")
        created = model.objects.create(
            title=scheduled_object.title,
            description=template.json.get("description", ""),
            organisation=Organisation.objects.filter(pk=organisation_id, is_deleted=False).first()
            if organisation_id else None,
            status=status,
            change_user=request.user,
            creation_user=request.user,
            **cls._object_dates(template.json, today),
        )

        for group_id in template.objecttemplategroup_set.filter(is_deleted=False).values_list("group_id", flat=True):
            ObjectAssignment.objects.create(
                group_id=group_id,
                change_user=request.user,
                creation_user=request.user,
                **{destination: created},
            )

        return created, destination

    @staticmethod
    def _create_kanban_card(scheduled_object: ScheduledObject, request: Any, today: datetime.date) -> KanbanCard:
        template = scheduled_object.object_template
        setup = template.json.get("kanban_card_setup") or {}
        placement = {
            "kanban_board_id": setup.get("kanban_board"),
            "kanban_column_id": setup.get("kanban_column"),
            "kanban_level_id": setup.get("kanban_level"),
        }

        # Cards are unique by title on a board - tag a repeat with the date
        title = scheduled_object.title
        if KanbanCard.objects.filter(
            is_deleted=False, is_archived=False, kanban_board_id=placement["kanban_board_id"], title=title,
        ).exists():
            title = f"{title[:_KANBAN_TITLE_MAX - 11]} {today}"

        highest = KanbanCard.objects.filter(
            is_deleted=False, **placement,
        ).aggregate(Max("sort_number"))["sort_number__max"]

        return KanbanCard.objects.create(
            title=title,
            description=template.json.get("description", ""),
            sort_number=0 if highest is None else highest + 1,
            change_user=request.user,
            creation_user=request.user,
            **placement,
        )
