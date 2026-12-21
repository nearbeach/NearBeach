"""Module providing Kanban Board tables for NearBeach"""

from typing import TYPE_CHECKING

from django.db import models

from NearBeach.models.abstraction.common_abstractions import CommonInfo
from NearBeach.models.abstraction.meta_data_abstraction import MetaDataAbstraction
from NearBeach.models.requirement.requirement import RequirementForeignKey
from NearBeach.utils.enums.kanban_board_enums import KanbanBoardStatusChoice
from NearBeach.utils.enums.status_enums import ObjectHigherOrderStatus

if TYPE_CHECKING:
    from django.contrib.auth.models import User
    from django.db.models import QuerySet

    from NearBeach.models.kanban_board.kanban_card import KanbanCard
    from NearBeach.models.user import Group, UserSetting


class KanbanBoard(
    CommonInfo,
    MetaDataAbstraction,
    RequirementForeignKey
):
    """Class containing Kanban Board status choices."""

    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=255)
    status = models.CharField(
        max_length=10,
        choices=KanbanBoardStatusChoice,
        default="Open",
    )

    # Not database columns: KanbanBoardService.retrieve attaches these to the
    # instance for KanbanBoardSerializer. Declared here only so mypy knows them.
    group_list: "QuerySet[Group]"
    user_list: "QuerySet[User]"
    kanban_column: "QuerySet[KanbanColumn]"
    kanban_level: "QuerySet[KanbanLevel]"
    kanban_card: "QuerySet[KanbanCard]"
    user_setting: "UserSetting | None"

    def __str__(self) -> str:
        return str(self.title)

    class Meta:
        """Meta for Kanban Board model."""

        verbose_name_plural = "Kanban Boards"
        ordering = ["-id"]


# ABSTRACTION CLASS
class KanbanBoardForeignKey(models.Model):
    """Class containing abstraction for KanbanBoard Foreign Key"""

    kanban_board = models.ForeignKey(
        KanbanBoard,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )

    class Meta:
        """Meta information for KanbanBoard model"""

        abstract = True


class KanbanColumn(CommonInfo):
    """Class containing Kanban Column fields."""

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    property = models.CharField(
        max_length=10,
        choices=ObjectHigherOrderStatus,
        default="Normal",
    )
    sort_number = models.IntegerField()
    kanban_board = models.ForeignKey(
        KanbanBoard,
        on_delete=models.CASCADE,
    )

    def __str__(self) -> str:
        return str(self.name)

    class Meta:
        """Meta for Kanban Column model."""

        verbose_name_plural = "Kanban Columns"
        ordering = ["sort_number", "id"]


class KanbanLevel(CommonInfo):
    """Class containing Kanban Level fields."""

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    sort_number = models.IntegerField()
    kanban_board = models.ForeignKey(
        "KanbanBoard",
        on_delete=models.CASCADE,
    )

    def __str__(self) -> str:
        return str(self.name)

    class Meta:
        """Meta for Kanban Level model."""

        verbose_name_plural = "Kanban Levels"
        ordering = ["sort_number", "id"]
