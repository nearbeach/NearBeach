"""Module providing Request for change tables for NearBeach."""

from typing import TYPE_CHECKING

from django.db import models
from django.conf import settings

from NearBeach.models.abstraction.common_abstractions import CommonInfo
from NearBeach.models.abstraction.meta_data_abstraction import MetaDataAbstraction
from NearBeach.utils.enums.request_for_change_enums import (
    RequestForChangeApproval,
    RequestForChangeStatus,
    RequestForChangeType,
    RequestForChangePriority,
    RequestForChangeRisk,
    RequestForChangeImpact,
)

if TYPE_CHECKING:
    from django.contrib.auth.models import User
    from django.db.models import QuerySet

    from NearBeach.models.permission.group import Group


class RequestForChange(CommonInfo, MetaDataAbstraction):
    """Class containing fields for Request for change tables."""

    id = models.BigAutoField(primary_key=True)
    title = models.CharField(
        max_length=255,
    )
    description = models.TextField(
        blank=True,
        default="",
    )
    # A new request for change only has a title and groups - the rest is filled out before it is submitted
    type = models.IntegerField(
        choices=RequestForChangeType,
        null=True,
        blank=True,
    )
    implementation_start_date = models.DateTimeField(
        null=True,
        blank=True,
    )
    implementation_end_date = models.DateTimeField(
        null=True,
        blank=True,
    )
    implementation_release_date = models.DateTimeField(
        null=True,
        blank=True,
    )
    version_number = models.CharField(
        max_length=25,
        blank=True,
        default="",
    )
    status = models.IntegerField(
        choices=RequestForChangeStatus,
        default=RequestForChangeStatus.DRAFT,
    )
    lead = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="RfcLead",
        null=True,
        blank=True,
    )
    priority = models.IntegerField(
        choices=RequestForChangePriority,
        default=1,
    )
    risk = models.IntegerField(
        choices=RequestForChangeRisk,
        default=1,
    )
    impact = models.IntegerField(
        choices=RequestForChangeImpact,
        default=1,
    )
    risk_and_impact_analysis = models.TextField(
        blank=True,
        default="",
    )
    implementation_plan = models.TextField(
        blank=True,
        default="",
    )
    backout_plan = models.TextField(
        blank=True,
        default="",
    )
    test_plan = models.TextField(
        blank=True,
        default="",
    )

    def __str__(self) -> str:
        return str(self.title)

    # Not database columns: these fields are utilised in a few
    # different services. Declared here only so mypy knows about
    # them
    group_list: "QuerySet[Group]"
    user_list: "QuerySet[User]"

    class Meta:
        """Meta definition for RequestForChange."""

        verbose_name_plural = "Request for changes"
        ordering = ["-id"]


# ABSTRACTION
class RequestForChangeForeignKey(models.Model):
    """Class containing abstraction for RequestForChange"""

    request_for_change = models.ForeignKey(
        RequestForChange,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )

    class Meta:
        """Meta-information for RequestForChange model"""

        abstract = True


class RequestForChangeGroupApproval(CommonInfo):
    """Class containing fields for Request for change group-approval tables."""

    group_approval_id = models.BigAutoField(primary_key=True)
    request_for_change = models.ForeignKey(
        RequestForChange,
        on_delete=models.CASCADE,
    )
    group = models.ForeignKey(
        "Group",
        on_delete=models.CASCADE,
    )
    approval = models.IntegerField(
        choices=RequestForChangeApproval,
        default=RequestForChangeApproval.WAITING,
    )

    def __str__(self) -> str:
        return str(self.approval)

    class Meta:
        """Meta-definition for RequestForChangeGroupApproval."""

        verbose_name_plural = "Request for change group approvals"
