"""Service for the GDPR wizard - find the person or organisation, show everything that would go, and erase them

Erasure is permanent (the database rows really are deleted) and only superusers can reach it. It follows what 0.31
did, with the things it missed added:

* **Customer** - the organisation's objects that mention them get the name/email overwritten (the ones the
  administrator ticked), their links are removed, the customer is deleted.
* **Organisation** - deleted together with everything that belongs to it (projects, tasks, requirements, customers,
  documents, notes ...) - the preview lists all of it first.
* **User** - every "created by / changed by" is re-pointed to the administrator doing it, their assignments are removed,
  and the user is deleted (which removes their tokens, devices, settings and group memberships).

Whatever the type: files kept in the file storage for the erased people are deleted too, their old audit entries lose
their values, and the erasure is recorded in the audit log without any personal data.
"""
import logging
import re
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple

from django.contrib.auth.models import User
from django.db import models, transaction
from django.db.models import Q, QuerySet
from django.db.models.deletion import Collector
from rest_framework import status

from NearBeach.models.audit_log import AuditLog
from NearBeach.models.customer import Customer
from NearBeach.models.document.document import Document
from NearBeach.models.document.document_permission import DocumentPermission
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.organisation import Organisation
from NearBeach.models.project import Project
from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.models.request_for_change.request_for_change import RequestForChange
from NearBeach.models.requirement.requirement import Requirement
from NearBeach.models.requirement.requirement_item import RequirementItem
from NearBeach.models.task import Task
from NearBeach.models.user import UserGroup
from NearBeach.serializers.administration.gdpr_serializer import (
    GdprEraseSerializer,
    GdprObjectSerializer,
    GdprSearchSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest, ServiceResponse
from NearBeach.services.document.file_handler.HandleDocumentPermissions import FILE_HANDLER
from NearBeach.utils.enums.audit_enums import AuditAction
from NearBeach.utils.django_models import default_manager, model_meta

logger = logging.getLogger(__name__)

SEARCH_LIMIT = 25
# Names shorter than this match inside too many ordinary words ("Al" in "also") to be worth offering
MINIMUM_TERM_LENGTH = 2

OBJECT_TYPES = ("project", "requirement", "requirement_item", "task")
MODELS: Dict[str, Any] = {
    "project": Project,
    "requirement": Requirement,
    "requirement_item": RequirementItem,
    "task": Task,
}
# Where names and email addresses end up in free text
TEXT_FIELDS = ("title", "description")
# The audit log files each of these under the name used by its destination
AUDIT_DESTINATIONS = {
    Project: "project",
    Requirement: "requirement",
    RequirementItem: "requirement_item",
    Task: "task",
    Customer: "customer",
    Organisation: "organisation",
}


def _empty_groups() -> Dict[str, List[Dict[str, Any]]]:
    return {kind: [] for kind in OBJECT_TYPES}


def _summary(queryset: QuerySet) -> List[Dict[str, Any]]:
    """
    The id, title and status of each object - what a person needs to recognise it. `parent_id` is the requirement a
    requirement item belongs to (its page is under it), and None for everything else.
    """
    return [
        {"id": row.pk, "title": row.title, "status": row.status.status, "parent_id": getattr(row, "requirement_id", None)}
        for row in queryset.select_related("status").order_by("pk")
    ]


class GdprService:
    """Search, preview and erase for the GDPR wizard"""

    # --- searching ---------------------------------------------------------------------------------------------

    @staticmethod
    def search(request: AuthenticatedRequest) -> ServiceResponse:
        serializer = GdprSearchSerializer(data=request.query_params)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        words = serializer.validated_data["search"].split()
        kind = serializer.validated_data["type"]
        results: List[Dict[str, Any]] = []

        if kind == "customer":
            customers = Customer.objects.select_related("organisation")
            for word in words:
                customers = customers.filter(
                    Q(first_name__icontains=word) | Q(last_name__icontains=word) | Q(email__icontains=word)
                    | Q(pk=int(word) if word.isdigit() else None)
                )
            for customer in customers.order_by("last_name", "first_name", "pk")[:SEARCH_LIMIT]:
                organisation = customer.organisation.name if customer.organisation_id else "-"
                deleted = " (deleted)" if customer.is_deleted else ""
                results.append({
                    "value": customer.pk,
                    "label": f"{customer.first_name} {customer.last_name} - {customer.email} - {organisation}{deleted}",
                })
        elif kind == "organisation":
            organisations = Organisation.objects.all()
            for word in words:
                organisations = organisations.filter(
                    Q(name__icontains=word) | Q(email__icontains=word) | Q(pk=int(word) if word.isdigit() else None)
                )
            for organisation in organisations.order_by("name", "pk")[:SEARCH_LIMIT]:
                deleted = " (deleted)" if organisation.is_deleted else ""
                results.append({"value": organisation.pk, "label": f"{organisation.name} - {organisation.id}{deleted}"})
        else:
            users = User.objects.exclude(pk=request.user.pk)  # Nobody erases themselves
            for word in words:
                users = users.filter(
                    Q(username__icontains=word) | Q(first_name__icontains=word) | Q(last_name__icontains=word)
                    | Q(email__icontains=word) | Q(pk=int(word) if word.isdigit() else None)
                )
            for person in users.order_by("username")[:SEARCH_LIMIT]:
                results.append({
                    "value": person.pk,
                    "label": f"{person.username} - {person.first_name} {person.last_name} - {person.email}".strip(),
                })

        return results, status.HTTP_200_OK

    # --- the preview -------------------------------------------------------------------------------------------

    @classmethod
    def preview(cls, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = GdprObjectSerializer(data=request.query_params)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        kind, object_id = serializer.validated_data["type"], serializer.validated_data["id"]
        refused = cls._refuse(request, kind, object_id)
        if refused is not None:
            return refused

        if kind == "customer":
            customer = Customer.objects.get(pk=object_id)
            return {
                "type": kind,
                "id": object_id,
                "user_action_required": cls._serialize_groups(cls._customer_candidates(customer)),
                "data_to_be_deleted": cls._assigned_objects(Q(customer_id=object_id)),
                "will_also_delete": cls._collector_summary([customer]),
            }, status.HTTP_200_OK

        if kind == "organisation":
            organisation = Organisation.objects.get(pk=object_id)
            return {
                "type": kind,
                "id": object_id,
                "user_action_required": _empty_groups(),
                "data_to_be_deleted": cls._serialize_groups(cls._organisation_objects(organisation)),
                "will_also_delete": cls._collector_summary([organisation]),
            }, status.HTTP_200_OK

        person = User.objects.get(pk=object_id)
        return {
            "type": kind,
            "id": object_id,
            "user_action_required": cls._serialize_groups(cls._user_candidates(person)),
            "data_to_be_deleted": cls._assigned_objects(Q(assigned_user_id=object_id)),
            "will_also_delete": cls._user_summary(person),
            "repointed": cls._repoint_count(person),
        }, status.HTTP_200_OK

    @staticmethod
    def _refuse(request: AuthenticatedRequest, kind: str, object_id: int) -> Optional[ServiceResponse]:
        """The checks every call shares - None when the request may go ahead"""
        model: Any = {"customer": Customer, "organisation": Organisation, "user": User}[kind]
        if not model.objects.filter(pk=object_id).exists():
            return f"{kind.capitalize()} does not exist", status.HTTP_404_NOT_FOUND
        if kind == "user" and object_id == request.user.pk:
            return {"detail": "You can not erase yourself."}, status.HTTP_400_BAD_REQUEST

        return None

    @staticmethod
    def _terms(*values: str) -> List[str]:
        return [value.strip() for value in values if value and len(value.strip()) >= MINIMUM_TERM_LENGTH]

    @classmethod
    def _text_matches(cls, queryset: QuerySet, terms: List[str]) -> QuerySet:
        """The objects whose title or description mention any of the terms"""
        if not terms:
            return queryset.none()

        condition = Q()
        for term in terms:
            for field in TEXT_FIELDS:
                condition |= Q(**{f"{field}__icontains": term})

        return queryset.filter(condition).distinct()

    @classmethod
    def _customer_candidates(cls, customer: Customer) -> Dict[str, QuerySet]:
        """Objects of the customer's organisation that might mention them"""
        if customer.organisation_id is None:
            return {kind: MODELS[kind].objects.none() for kind in OBJECT_TYPES}

        scope = {
            "project": Project.objects.filter(organisation_id=customer.organisation_id),
            "requirement": Requirement.objects.filter(organisation_id=customer.organisation_id),
            "requirement_item": RequirementItem.objects.filter(
                requirement__organisation_id=customer.organisation_id
            ),
            "task": Task.objects.filter(organisation_id=customer.organisation_id),
        }
        terms = cls._terms(customer.first_name, customer.last_name, customer.email)

        return {kind: cls._text_matches(queryset, terms) for kind, queryset in scope.items()}

    @classmethod
    def _user_candidates(cls, person: User) -> Dict[str, QuerySet]:
        """Objects the user created or changed that might mention them"""
        terms = cls._terms(person.first_name, person.last_name, person.email)
        mine = Q(change_user=person) | Q(creation_user=person)

        return {kind: cls._text_matches(MODELS[kind].objects.filter(mine), terms) for kind in OBJECT_TYPES}

    @staticmethod
    def _organisation_objects(organisation: Organisation) -> Dict[str, QuerySet]:
        return {
            "project": Project.objects.filter(organisation=organisation),
            "requirement": Requirement.objects.filter(organisation=organisation),
            "requirement_item": RequirementItem.objects.filter(requirement__organisation=organisation),
            "task": Task.objects.filter(organisation=organisation),
        }

    @staticmethod
    def _serialize_groups(groups: Dict[str, QuerySet]) -> Dict[str, List[Dict[str, Any]]]:
        return {kind: _summary(queryset) for kind, queryset in groups.items()}

    @staticmethod
    def _assigned_objects(condition: Q) -> Dict[str, List[Dict[str, Any]]]:
        """The objects linked through assignments matching the condition (a customer link, or an assigned user)"""
        assignments = ObjectAssignment.objects.filter(condition)
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for kind in OBJECT_TYPES:
            ids = assignments.filter(**{f"{kind}__isnull": False}).values_list(f"{kind}_id", flat=True)
            groups[kind] = _summary(MODELS[kind].objects.filter(pk__in=ids))

        return groups

    @staticmethod
    def _collector_summary(instances: List[models.Model]) -> List[Dict[str, Any]]:
        """Everything the database would delete along with these rows, counted per kind"""
        collector = Collector(using="default")
        collector.collect(instances)

        counts: Dict[str, int] = {}
        for model, rows in collector.data.items():
            counts[str(model_meta(model).verbose_name_plural)] = counts.get(str(model_meta(model).verbose_name_plural), 0) + len(rows)
        for queryset in collector.fast_deletes:
            name = str(model_meta(queryset.model).verbose_name_plural)
            counts[name] = counts.get(name, 0) + queryset.count()

        return [{"label": label.title(), "count": count} for label, count in sorted(counts.items()) if count > 0]

    @classmethod
    def _user_summary(cls, person: User) -> List[Dict[str, Any]]:
        """What goes with a user. Their created/changed-by marks are re-pointed, not deleted - see `repointed`"""
        rows = (
            ("Group memberships", UserGroup.objects.filter(username=person)),
            ("Assignments to objects", ObjectAssignment.objects.filter(assigned_user=person)),
        )
        summary = [{"label": label, "count": queryset.count()} for label, queryset in rows]

        # Their tokens, devices, settings, jobs, profile picture and sign-in links all go with them
        collector = Collector(using="default")
        collector.collect([person])
        own_data = 0
        for model, instances in collector.data.items():
            if model is User or not any(
                isinstance(field, models.ForeignKey) and field.related_model is User and field.name not in ("change_user", "creation_user")
                for field in model_meta(model).get_fields()
            ):
                continue
            own_data += len(instances)
        summary.append({"label": "Everything else of theirs (tokens, devices, settings, profile picture)", "count": own_data})

        return [row for row in summary if row["count"] > 0]

    @staticmethod
    def _user_fields() -> List[Tuple[Any, str]]:
        """Every (model, field) in NearBeach that records which user created or changed a row"""
        return [
            (relation.related_model, relation.field.name)
            for relation in model_meta(User).related_objects
            if relation.field.name in ("change_user", "creation_user")
            and model_meta(relation.related_model).app_label == "NearBeach"
        ]

    @classmethod
    def _repoint_count(cls, person: User) -> int:
        return sum(default_manager(model).filter(**{field: person}).count() for model, field in cls._user_fields())

    # --- erasing -----------------------------------------------------------------------------------------------

    @classmethod
    def erase(cls, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = GdprEraseSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        data = serializer.validated_data
        kind, object_id = data["type"], data["id"]
        refused = cls._refuse(request, kind, object_id)
        if refused is not None:
            return refused

        # Only objects the preview offered can be overwritten
        offered = cls._candidates_for(kind, object_id)
        chosen: Dict[str, List[Any]] = {}
        for object_type in OBJECT_TYPES:
            wanted = set(data[object_type])
            queryset = offered[object_type] if offered is not None else MODELS[object_type].objects.none()
            if not wanted <= set(queryset.values_list("pk", flat=True)):
                return {"detail": f"A chosen {object_type.replace('_', ' ')} is not one the review offered."}, status.HTTP_400_BAD_REQUEST
            chosen[object_type] = list(queryset.filter(pk__in=wanted)) if wanted else []

        document_ids: Set[Any] = set()
        with transaction.atomic():
            overwritten = cls._overwrite_text(kind, object_id, chosen)
            if kind == "customer":
                document_ids = cls._erase_customer(object_id)
            elif kind == "organisation":
                document_ids = cls._erase_organisation(object_id)
            else:
                document_ids = cls._erase_user(request, object_id)

            # What is left to say about it is that it happened, and when
            AuditLog.objects.create(
                user=request.user,
                username=request.user.get_username(),
                object_type=kind,
                object_id=object_id,
                action=str(AuditAction.ERASE),
                summary="Personal data erased",
                changes={},
                ip_address=AuditService.ip_address(request),
            )

        removed, failed = cls._delete_files(document_ids)

        return {"overwritten": overwritten, "files_deleted": removed, "files_failed": failed}, status.HTTP_200_OK

    @classmethod
    def _candidates_for(cls, kind: str, object_id: int) -> Optional[Dict[str, QuerySet]]:
        if kind == "customer":
            return cls._customer_candidates(Customer.objects.get(pk=object_id))
        if kind == "user":
            return cls._user_candidates(User.objects.get(pk=object_id))

        return None  # Nothing to review for an organisation - the whole thing goes

    @classmethod
    def _overwrite_text(cls, kind: str, object_id: int, chosen: Dict[str, List[Any]]) -> int:
        """Replace the person's name and email in the chosen objects' text with a fresh random id each"""
        if kind == "customer":
            customer = Customer.objects.get(pk=object_id)
            terms = cls._terms(customer.first_name, customer.last_name, customer.email)
        elif kind == "user":
            person = User.objects.get(pk=object_id)
            terms = cls._terms(person.first_name, person.last_name, person.email)
        else:
            return 0

        # Escaped, so a name such as "O'Neil (Jr)" is text and not a pattern
        pattern = re.compile("|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True)), re.IGNORECASE)

        count = 0
        for rows in chosen.values():
            for row in rows:
                replacement = str(uuid.uuid4())
                for field in TEXT_FIELDS:
                    setattr(row, field, pattern.sub(replacement, getattr(row, field) or ""))
                row.save(update_fields=list(TEXT_FIELDS))
                count += 1

        return count

    @staticmethod
    def _document_ids(*conditions: Tuple[str, Any]) -> Set[Any]:
        """Documents attached to the rows - their files have to be removed by hand, the database does not know"""
        ids: Set[Any] = set()
        for field, value in conditions:
            ids |= set(DocumentPermission.objects.filter(**{field: value}).values_list("document_id", flat=True))

        return ids

    @classmethod
    def _erase_customer(cls, customer_id: int) -> Set[Any]:
        customer = Customer.objects.get(pk=customer_id)
        document_ids = cls._document_ids(("customer_id", customer_id))
        if customer.profile_picture_id is not None:
            document_ids.add(customer.profile_picture_id)

        ObjectAssignment.objects.filter(customer_id=customer_id).delete()
        AuditService.scrub_object("customer", customer_id)
        customer.delete()
        Document.objects.filter(pk__in=document_ids).delete()

        return document_ids

    @classmethod
    def _erase_organisation(cls, organisation_id: int) -> Set[Any]:
        organisation = Organisation.objects.get(pk=organisation_id)

        # Everything the delete will take with it - gathered first, as it is gone afterwards
        collector = Collector(using="default")
        collector.collect([organisation])
        document_ids: Set[Any] = set()
        gone: Dict[str, Set[Any]] = {}
        for model, rows in cls._collected(collector).items():
            if model in AUDIT_DESTINATIONS:
                gone.setdefault(AUDIT_DESTINATIONS[model], set()).update(cls._values(rows, "pk"))
            if model is DocumentPermission:
                document_ids |= set(cls._values(rows, "document_id"))
            if model in (Organisation, Customer):
                document_ids |= {value for value in cls._values(rows, "profile_picture_id") if value is not None}

        for destination, ids in gone.items():
            for object_id in ids:
                AuditService.scrub_object(destination, object_id)

        organisation.delete()
        Document.objects.filter(pk__in=document_ids).delete()

        return document_ids

    @staticmethod
    def _collected(collector: Collector) -> Dict[Any, List[Any]]:
        """
        Everything a collector found, by model. Rows with nothing hanging off them are "fast deletes" - kept as
        querysets and not in `collector.data` - so both have to be read or some are missed.
        """
        found: Dict[Any, List[Any]] = {}
        for model, rows in collector.data.items():
            found.setdefault(model, []).append(rows)
        for queryset in collector.fast_deletes:
            found.setdefault(queryset.model, []).append(queryset)

        return found

    @staticmethod
    def _values(sources: List[Any], field: str) -> List[Any]:
        """One field from rows that are either model instances or a queryset of them"""
        values: List[Any] = []
        for source in sources:
            if isinstance(source, QuerySet):
                values.extend(source.values_list(field, flat=True))
            else:
                values.extend(getattr(row, field) for row in source)

        return values

    @classmethod
    def _erase_user(cls, request: AuthenticatedRequest, user_id: int) -> Set[Any]:
        person = User.objects.get(pk=user_id)
        operator = request.user

        document_ids = cls._document_ids(("user_id", user_id))
        picture = getattr(person, "userprofilepicture", None)
        if picture is not None:
            document_ids.add(picture.document_id)

        # Deleting the user would delete everything they created or changed, because of the cascade. So all of it
        # is handed to the administrator doing this, which is what 0.31 did
        for model, field in cls._user_fields():
            default_manager(model).filter(**{field: person}).update(**{field: operator})

        # Other places the cascade would take things from other people
        ChangeTask.objects.filter(assigned_user=person).update(assigned_user=operator)
        ChangeTask.objects.filter(qa_user=person).update(qa_user=operator)
        RequestForChange.objects.filter(lead=person).update(lead=operator)
        Task.objects.filter(assigned_to=person).update(assigned_to=None)
        UserGroup.objects.filter(report_to=person).update(report_to=None)
        ObjectAssignment.objects.filter(assigned_user=person).delete()

        AuditService.anonymise_user(person)
        AuditService.scrub_object("user", user_id)
        person.delete()
        Document.objects.filter(pk__in=document_ids).delete()

        return document_ids

    @staticmethod
    def _delete_files(document_ids: Set[Any]) -> Tuple[int, int]:
        """Remove the stored files. Done after the database has committed, and one failing does not stop the rest"""
        removed = failed = 0
        for document_id in document_ids:
            try:
                FILE_HANDLER.delete(document_id)
                removed += 1
            except Exception as error:  # noqa: BLE001 - say how many, keep going
                logger.warning("Could not delete the stored file of document %s: %s", document_id, error)
                failed += 1

        return removed, failed
