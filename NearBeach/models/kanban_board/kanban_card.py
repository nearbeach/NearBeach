"""Module providing Kanban Card tables for NearBeach."""

from typing import TYPE_CHECKING

from django.db import models

from NearBeach.models.abstraction.common_abstractions import CommonInfo
from NearBeach.models.abstraction.meta_data_abstraction import MetaDataAbstraction
from NearBeach.models.kanban_board.kanban_board import (
    KanbanBoard,
    KanbanColumn,
    KanbanLevel,
)
from NearBeach.models.project import Project
from NearBeach.models.requirement.requirement import Requirement
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.task import Task
from NearBeach.utils.enums.object_enums import ObjectPriority

if TYPE_CHECKING:
    from django.contrib.auth.models import User
    from django.db.models import QuerySet

    from NearBeach.models.user import Group


class KanbanCard(CommonInfo, MetaDataAbstraction):
    """Class containing Kanban Card fields."""

    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=255)
    description = models.TextField(
        blank=True,
        default="",
    )
    sort_number = models.IntegerField()
    kanban_level = models.ForeignKey(
        KanbanLevel,
        on_delete=models.CASCADE,
    )
    kanban_column = models.ForeignKey(
        KanbanColumn,
        on_delete=models.CASCADE,
    )
    kanban_board = models.ForeignKey(
        KanbanBoard,
        on_delete=models.CASCADE,
    )
    priority = models.IntegerField(
        choices=ObjectPriority,
        default=ObjectPriority.NORMAL,
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    requirement = models.ForeignKey(
        Requirement,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    requirement_item = models.ForeignKey(
        RequirementItem,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    is_archived = models.BooleanField(
        default=False,
    )

    # Not database columns: KanbanCardService.retrieve attaches these to the
    # instance for KanbanCardSerializer. Declared here only so mypy knows them.
    group_list: "QuerySet[Group]"
    user_list: "QuerySet[User]"

    def __str__(self) -> str:
        return str(self.title)

    class Meta:
        """Meta definition for Kanban Card model."""

        verbose_name_plural = "Kanban Cards"
        ordering = ["-id"]


class KanbanCardForeignKey(models.Model):
    """Class containing abstraction for KanbanCard"""

    kanban_card = models.ForeignKey(
        KanbanCard,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )

    class Meta:
        """Meta information for KanbanCard model"""

        abstract = True
