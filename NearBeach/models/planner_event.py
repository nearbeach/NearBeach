"""Module providing the PlannerEvent table for NearBeach's My Planner calendar."""

from django.conf import settings
from django.db import models

from NearBeach.models.abstraction.common_abstractions import CommonInfo
from NearBeach.models.project import Project
from NearBeach.models.requirement.requirement import Requirement
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.task import Task


class PlannerEvent(CommonInfo):
    """A block of time a user has booked to work on one project, task, requirement or requirement item."""

    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=255)
    notes = models.TextField(
        blank=True,
        default="",
    )
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    all_day = models.BooleanField(default=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="planner_event_owner",
    )
    # Exactly one of these four is set - enforced by the serializer
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    requirement = models.ForeignKey(
        Requirement,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    requirement_item = models.ForeignKey(
        RequirementItem,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    invitees = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="planner_event_invitee",
        blank=True,
    )
    send_invite = models.BooleanField(default=False)

    def __str__(self) -> str:
        return str(self.title)

    class Meta:
        """Meta definition for PlannerEvent."""

        verbose_name_plural = "Planner Events"
        ordering = ["start_date", "id"]
