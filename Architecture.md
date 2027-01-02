# NearBeach Architecture

How NearBeach is put together, for human contributors and AI coding agents. This is the single source of truth for the system map; `AGENTS.md` and `CLAUDE.md` summarise it and link here.

- Homepage: https://nearbeach.org
- Docs: https://nearbeach.readthedocs.io
- Community: https://discord.gg/64uhRztS6n

> **Rewrite in progress (branch `0.32-development`).** The frontend moved from Webpack/Vue to Vite + Vue 3 + TypeScript + Pinia, and the backend is moving from function views to DRF viewsets + a service layer. Only **Organisation, Project, Customer, Public Link, Sprint and Request for Change (with its Change Tasks)** are fully on the new stack, along with the user-private Planner, plus the administration areas **Notifications, Diagnostics, Object statuses, GDPR wizard, Permission sets, Groups and Users** (see "Administration areas"). Do not assume other objects (Task, Requirement, Kanban) have API endpoints, services or Vue components yet; their models and fixtures exist.

## 1. Stack at a glance

| Layer | Technology |
|---|---|
| Backend | Django 6, Django REST Framework, drf-spectacular (OpenAPI) |
| Auth | Django sessions, django-axes lockout, django-rest-knox tokens, django-oauth-toolkit (OAuth2), django_otp (2FA), authlib (OIDC SSO) |
| Frontend | Vue 3, vue-router, Pinia, TypeScript, petite-vue-i18n, Vite + django-vite |
| DB | SQLite in dev; MariaDB/MySQL/PostgreSQL/Oracle in production |
| Files | Local, AWS S3 or Azure Blob (`NearBeach/utils/private_media.py`) |
| Tests | Django `APITestCase`, Vitest, Playwright (Python e2e), schemathesis |

## 2. Repository layout

- `NearBeach/` – the single Django app (`NearBeach.apps.NearBeachConfig`)
- `local/` – dev project config: `settings.py`, `urls.py` (`ROOT_URLCONF`), `settings_schemathesis.py`
- `src/` – Vue 3 + TS frontend (entry points `src/main.ts`, `src/login.ts`)
- `e2e/` – Python Playwright tests (need Vite running); see `e2e/README.md`
- `docs/` – Sphinx / Read the Docs manual (RST, numbered folders)
- `swagger/`, `schema.yml` – OpenAPI artefacts
- `scripts/` – benchmarks, locale extraction, schemathesis runner
- `vite.config.ts` – builds to `NearBeach/static/NearBeach/` (`js/[name]-bundle.js`, `css/[name].css`, `manifest.json`)

## 3. Backend (`NearBeach/`)

```
models/      domain tables, split per area
serializers/ DRF serializers (+ available_data, object_data, user, ...)
services/    business logic; one Service class per object
views/       api_v1/ (viewsets), application/, authentication/, private_document/, public_link/, search/
urls/        base.py, api_public.py, api_internal.py, oauth2.py
decorators/  check_user_permissions/ (object_permission, destination_permission)
utils/       enums/, api/ helpers, dicts/, throttle/, oauth2/, django_models.py (`model_meta`/`default_manager`/`base_manager`: the one place that touches Django's underscore-named `_meta` and managers, so pylint W0212 is suppressed once, not at every call site)
api_docs/    drf-spectacular schema constants (XXX_SCHEMA) + @apply_schema
tests/       tests_api, tests_services, tests_views, ...
```

### Models
Every model extends `CommonInfo` (`models/abstraction/common_abstractions.py`): `date_created`, `date_modified`, `creation_user`, `change_user` and a soft-delete flag **`is_deleted`**. Querysets must filter `is_deleted=False`. Primary keys are explicit `BigAutoField`. Enums are `IntegerChoices`/`TextChoices` in `utils/enums/` with `gettext_lazy` labels.

**`meta_data`**: `MetaDataAbstraction` (`models/abstraction/meta_data_abstraction.py`) adds a free-form JSON object `meta_data` (default `{}`) to Organisation, Customer, Project, Task, Requirement, RequirementItem, RequestForChange, ChangeTask, KanbanBoard, KanbanCard and Sprint, intended for integrations/plugins (use one top-level key per plugin; it is readable by anyone who can read the object, so no secrets). The API field comes from `MetaDataSerializerMixin` (`serializers/abstraction/meta_data_serializer_mixin.py`, put first in the serializer bases and add `"meta_data"` to `Meta.fields`). It must be an object, and updates are **merged** (JSON Merge Patch, RFC 7386, `utils/meta_data.py`): sent keys are added/updated, omitted keys are kept, `null` deletes a key, arrays are replaced whole; the saved result is capped at `META_DATA_MAX_BYTES` (64KB). The merge runs under a row lock in the serializer's `update()`. Currently exposed on Organisation, Customer and Project only, and not on the public link payload. Changes are audit-logged like any other field.

Domain areas: Planner (user's own calendar events), Organisation, Customer, Project, Task, Requirement + RequirementItem, RequestForChange + ChangeTask, KanbanBoard + KanbanCard, Sprint, Document/Folder, Note, Tag, Group/PermissionSet/UserGroup, OIDC provider.

### Audit log
`models/audit_log.py` (`AuditLog`) is an append-only record of who changed what: `user` + `username` snapshot, `object_type` (destination string) + `object_id`, `action` (`utils/enums/audit_enums.py`), `changes` JSON `{field: {"old", "new"}}`, `summary`, `ip_address`. It is **not** a `CommonInfo` model and `save()` refuses to rewrite a row.

It is written explicitly from the services through `services/AuditService.py`, not by signals, because soft deletes use `QuerySet.update()` (no signals) and there is no current-user middleware. Pattern, always inside one `transaction.atomic()` with the change itself:
```
before = AuditService.snapshot(obj)          # raw field values, no queries
serializer.save(change_user=request.user)
AuditService.record_update(request, "project", before, obj)   # writes nothing if nothing changed
```
`record_create` / `record_delete` cover the other writes. Every field is logged except the `CommonInfo` bookkeeping ones; names containing password/token/secret are masked; only changed foreign keys cost a lookup (to store a readable label such as the status title). Moving a status whose `higher_order_status` is `Closed` is recorded as `close`. Currently wired into Project, Organisation, Customer, Notification, Permission set, Group, User and User group (who holds what); **every new service must do the same**. Read endpoint: `GET /api/v1/project/{id}/audit/` (read permission, paginated, newest first), shown in the Activity tab (`components/object_components/audit/`).

GDPR: `settings.AUDIT_RETENTION_DAYS` (env var, default 730) + `python3 manage.py prune_audit` run from cron; `AuditService.scrub_object()` and `anonymise_user()` erase personal data for an erasure request while keeping the fact that a change happened.

### My Planner (calendar)
`models/planner_event.py` (`PlannerEvent`) is a block of time a user books to work on one project, task, requirement or requirement item (nullable FK per type, exactly one set; validated in `serializers/planner_event_serializer.py`), with optional `invitees` and a `send_invite` flag. Events are **private to their owner**: `services/PlannerEventService.py` filters every query by `owner=request.user`, so there is no `ObjectAssignment` or `PermissionSet` entry and the viewset (`/api/v1/planner_event/`) uses plain authentication instead of the object permission decorators. The serializer checks the user can read the linked object (`get_parent_object` + `get_object_permission`). List needs `?start=&end=` (ISO 8601) and is not paginated. Writes are audited as `planner_event`. Invites to `invitees` are not sent yet: see the `TODO` in `PlannerEventService.create/update`. Frontend: `components/planner/` (page, hand-rolled month/week calendar, event modal), `stores/planner/`, date helpers in `composables/plannerDates.ts`, and the dashboard widget `components/dashboard/todays_planner/`. There is no invitee picker in the UI yet (no user search endpoint).

**Calendar sync** (one way, owner only; `models/calendar_sync.py`, `services/calendar_sync/`): each user picks a method in My Profile (`CalendarSyncSetting.method`: `off` / `ics` / `google` / `microsoft`, enums in `utils/enums/calendar_sync_enums.py`). `PlannerEventService` calls `CalendarSyncService.event_changed()` inside its transaction; after the commit it queues one `PlannerEventSync` row (per event and target: `external_id`, stable `ics_uid`, `sequence`, `action`, `status`) and pushes it in a background thread (inline when `CALENDAR_SYNC_ASYNC` is False, as under `manage.py test`). `.ics` mails a RFC 5545 `REQUEST`/`CANCEL` built by `IcsBuilder` (same UID, SEQUENCE raised after each sent invite) through `AsyncEmailService.send_now()` with an attachment. Google (Calendar v3) and Microsoft (Graph) are `CalendarProvider` subclasses in `services/calendar_sync/providers/` over `requests`; `CalendarSyncError` stays `pending` and is retried with back-off by `python3 manage.py runcalendarsync` (cron, every 15 minutes via `updatecrontab`) up to `MAX_ATTEMPTS`, `CalendarAuthError` fails at once and sets `CalendarConnection.needs_reconnect`. Accounts are connected with a separate OAuth + PKCE flow (not the SSO login) and the tokens are stored with `EncryptedTextField` (`utils/crypto.py`, Fernet, `CALENDAR_TOKEN_KEY` or a key derived from `SECRET_KEY`). Client ids/secrets come from `GOOGLE_CALENDAR_*` / `MICROSOFT_CALENDAR_*` settings; a provider without both is hidden. Opting in backfills events that have not ended; switching method or disconnecting soft-deletes the sync rows but leaves the copies in the calendar. `PlannerEventSerializer.sync_status` (prefetched as `live_syncs`) drives the note in the event modal. All-day events are sent with their exact times (no user time zone is stored). Admin guide: `docs/003-administration-tasks/calendar-sync.rst`.

### How objects are tied together: `ObjectAssignment`
`models/object_assignment/object_assignment.py` is **one wide table with nullable FKs** to every object type plus `assigned_user` and `group`. It is *not* a Django GenericForeignKey. A row means one of:

1. **Group access**: `group` + one object FK. The group may access the object.
2. **User assignment**: `assigned_user` + one object FK.
3. **Object link**: object FK + `meta_object`, `meta_object_title`, `meta_object_status`, `link_relationship` (block / duplicate / relate / subobject) + `parent_link`.

Fixture conventions: `docs/007-misc/fixtures/fixture-object-assignment.rst`.

**Associated objects** (`services/AssociatedObjectService.py`): the projects, tasks and requirements of an organisation the user can reach through their groups, one `UNION ALL` sorted by title and serialized with `GenericObjectSerializer`. `GET /api/v1/organisation/{id}/associated_objects/` lists all of them; `GET /api/v1/organisation/{org}/customer/{id}/associated_objects/` only those with a live customer-link `ObjectAssignment` row for that customer (404 unless the customer is a live one of that organisation, since the decorator only checks the organisation). Frontend: `components/organisation/organisation_page/associated_objects/`, shared by the organisation and customer pages (the customer page sets `objectStore.destination = "customer"`).

### Scheduled objects
`ScheduledObject` (schedule: frequency, window, repeat limit) points at an `ObjectTemplate` (`type` + `json`: description, organisation, start/end datetimes, `kanban_card_setup`); group access lives on `ObjectTemplateGroup`, not `ObjectAssignment`, so the viewset uses its own `@scheduled_object_permission` (`decorators/check_user_permissions/`) against `PermissionSet.schedule_object`. API: `/api/v1/scheduled_object/` (`ScheduledObjectService`). Due-date rules are pure functions in `utils/scheduled_object/frequency.py`; `python3 manage.py runscheduler` (`ScheduledObjectRunService`) creates today's Project/Task/KanbanCard objects, run it daily from cron (`updatecrontab` installs the entry). Frontend: `components/scheduled_object/` (shared form, new, detail pages; the list reuses `SearchPage`).

### Permissions
- A user belongs to groups via `UserGroup`; each row carries a `PermissionSet`.
- `PermissionSet` holds one integer per area (project, task, requirement, kanban_board, request_for_change, customer, organisation, sprint, document, tag, `administration_*`) using `PermissionLevel`: 0 none, 1 read, 2 edit, 3 add+edit, 4 full.
- Additive permissions (`project_note`, `task_note`, `kanban_note`, ...) extend the base level.
- **Effective access = ObjectAssignment group access ∩ PermissionSet level.** Organisation is exempt from the group filter.
- Child objects (card, change task, ...) resolve to their parent via `utils/api/get_parent_object.py`; `utils/api/object_to_permission_set_mapping.py` maps a destination name to a `PermissionSet` field.
- Enforced with decorators in `decorators/check_user_permissions/`:
  - `@object_permission(min_permission_level=N, additive_permission="...")` – object id is in the URL (404 if missing, `PermissionDenied` if not allowed).
  - `@destination_permission(min_permission_level=N)` – create flows, no id yet.
  - Used together with `@action`. Validate group lists with `check_group_list`.
- **Other objects in a response:** the decorators only check the object in the URL. A list that shows *other* objects beside it (the link list) checks them in bulk with `utils/api/readable_objects.py` (`get_readable_object_ids`, same group ∩ level ≥ 1 rule, children via their parent, superuser reads all). `LinkListService.get_list` keeps the row but nulls `object_title`/`object_status` and sets `is_restricted`; creating a link, or re-pointing one, needs read access to the target.
- **Permission cache** (`utils/permission_cache.py`): both decorators get the user's level through `get_object_permission` / `get_destination_permission`, cached for `PERMISSION_CACHE_TTL` seconds (default 300, 0 = off). Cache keys carry a version token that is replaced on any `UserGroup`, `PermissionSet` or group-access `ObjectAssignment` change: via signals and via `PermissionAwareQuerySet` (`models/abstraction/permission_queryset.py`), which covers the `queryset.update(is_deleted=True)` soft deletes that fire no signal. Never add a permission-affecting write that bypasses those managers (e.g. raw SQL). Object existence is still checked live. Set `REDIS_URL` for a cache shared between workers; the default per-process cache can serve stale grants to other workers until the TTL expires.

### Administration areas
Re-implemented from 0.31 piece by piece. They belong to no group, so the object and destination decorators do not apply.

- **Notifications** (`NotificationViewSet`, `/api/v1/notification/`): superuser only (`permission_classes = [IsSuperUser]`, `utils/api/permissions.py`). They show on the login screen and/or dashboard between `start_date` and `end_date` (`location` is `all`, `dashboard` or `login`). Besides the CRUD routes there are two read-only actions: `active/?location=dashboard` (any logged in user) and `login/` (public, un-throttled, id/header/message only; the login page loads it before anyone is signed in).
- **Diagnostics** (`DiagnosticViewSet`, `/api/v1/administration/diagnostic/`, `DiagnosticService`): superuser only. `GET` reports which settings are filled in (storage, email, hosts; secrets only as filled in or not - never their values), `POST email_test/` emails the signed-in user, and `POST upload_test/` runs the real file handler (`FILE_HANDLER`) through upload, download, compare and clean up with a server-made file, always answering 200 with a result per step (a failing step is the finding). It leaves no `Document` row or file behind. `get_storage_name()` (`services/document/file_handler/GetFileHandler.py`) names the storage the settings select and is what `get_file_handler` uses. Page: `/settings/diagnostic` (`components/administration/diagnostic/`).
- **Object statuses** (`ObjectStatusAdminViewSet`, `/api/v1/administration/object_status/<project|requirement|requirement_item|task>/`, `ObjectStatusService`): superuser only. The four `ListOf*Status` tables share one service and serializer (name length differs: 100 for project/task, 50 for requirement/requirement item). `POST`/`PATCH {id}/` create and edit (names unique per kind among live statuses, case-insensitive), `POST resort/` takes `{"order": [every id]}` (new objects start in the **first** status, so order matters), and `DELETE {id}/?migration_status=<id>` soft-deletes after moving every object (deleted ones too) to the other status and writing an audit row on each live object. The last status can not be deleted. Every status carries `object_count` (live objects in it, one annotated query - `ObjectStatusService._counted`) for the list and the delete dialog. Statuses are audited as `<kind>_status`; writes clear the initial-data cache. The page patches `objectMetaDataStore.object_status` after each change, so the rest of the app sees the new list without a reload. `AuditService.record_update` only treats a `status` change as a status change/close when `status` is a foreign key (the status tables have a text field of that name). Pages: `/settings/object_status[/<kind>]` (`components/administration/object_status/`).
- **GDPR wizard** (`GdprAdminViewSet`, `/api/v1/administration/gdpr/{search,preview,erase}/`, `GdprService`): superuser only, and **permanent** - rows are really deleted, as the one exception to soft delete. Same behaviour as 0.31: a *customer* has their name/email overwritten (a fresh uuid per object, case-insensitive, regex-escaped) in the ticked objects of their organisation, their links removed, and the row deleted; an *organisation* is deleted with everything under it (the preview counts it all with Django's `Collector`, including rows it "fast deletes" without listing them in `collector.data`); a *user* has every `change_user`/`creation_user` re-pointed to the administrator running it (otherwise the cascade would delete everything they touched), their `ObjectAssignment` rows deleted, `Task.assigned_to`/`UserGroup.report_to` cleared, RFC lead and change task users handed over, and then the user deleted (tokens, devices, settings and groups go with the cascade). Nobody erases themselves. Beyond 0.31: only objects the preview offered can be overwritten, the request must carry `confirmation: "Deleting <type>"`, files in the file storage (profile pictures and attached documents) are deleted after the commit and counted (`files_failed` is reported, not fatal), old audit entries for the erased things lose their values (`AuditService.scrub_object`/`anonymise_user`), and the erasure itself is recorded as an `erase` audit row with no personal data. Everything database-side is one `transaction.atomic()`. Page: `/settings/gdpr` (`components/administration/gdpr/`, four steps: what, find, review, confirm).
- **Permission sets, groups, users, and who holds what** (`views/api_v1/administration_api_view.py`, routes under `/api/v1/administration/{permission_set,group,user,user_group}/`; services in `services/administration/`; serializers in `serializers/administration/`): guarded by `@admin_permission(fields, level)` (`decorators/check_user_permissions/admin_permission.py`). A superuser always passes; anyone else needs the level in the `administration_*` fields of their permission sets (levels: 1 view, 2 edit, 3 create, 4 delete). Permission sets use `administration_create_permission_set`, groups `administration_create_group`, users `administration_create_user`, and the `user_group` rows (add/remove/group leader) `administration_assign_user_to_group`. Whoever can assign people can also read the group, permission set and user lists they pick from; the member lists on the group/permission set/user pages are readable with any of the four. Shared rules live in `utils/administration.py`.
  - **Escalation rules** (enforced in the services, so every route gets them): only a superuser can grant or remove superuser, or change, deactivate or reset the password of a superuser; nobody can deactivate or demote themselves; nobody can grant (or give themselves) an administration level above their own, through a permission set or by assigning one; the built-in Administration group and permission set (id 1) can not be edited or deleted, and only a superuser can add or remove people there.
  - Users are never deleted, only deactivated (`change_user` cascades, so a delete would remove everything the user touched). Deleting a group soft-deletes its `ObjectAssignment` and `UserGroup` rows and moves child groups up a level; deleting a permission set soft-deletes the `UserGroup` rows holding it. Group writes clear the initial-data cache (`utils/initial_data_cache.py`) because soft deletes fire no signal. A password reset is audit-logged without the password.
- **Frontend:** `/settings` is the hub (`components/settings/settings_page/`, one card per area the user may use). Pages live in `components/administration/{permission_set,group,user}/` and `components/notification/`, sharing `components/administration/shared/` (`AdminSearchList`, `UserGroupList`, `AddUserGroup`, `ConfirmDeleteModal`). Routes carry `meta.requiresSuperuser`, `meta.requiresAdministration` or `meta.adminPermission = {fields, level}`, checked in the router guard against `is_superuser` (from `user/initial_data/`) and `permissionStore.hasAdministrationLevel`. Hiding the UI is cosmetic - the API enforces it. New admin areas should add a card to the hub. Note `WlkModal` stays hidden until it has the `open` class, and `WlkSwitch` has no `disabled` prop.

### Sprints
`SprintViewSet` (`views/api_v1/sprint_api_view.py`, `/api/v1/sprint/`, `SprintService` + `SprintMemberService` in `services/sprint/`). A sprint belongs to exactly one **project or requirement** and has **no groups and no usable `sprint` permission level of its own**: `get_parent_object` resolves `sprint` to its parent, so `@object_permission` checks the group access and level the user holds on that project/requirement. Create (parent in the body) and list are checked inside the service: create needs level 2 on the parent, the list only shows sprints whose parent the user can read. `PermissionSet.sprint` is not used for access; the frontend derives its sprint nav/guard level as `max(project, requirement)`.

- Status Draft -> Current (`POST start/`) -> Finished (`POST finish/`); a finished sprint is hidden from the list unless `?include_closed=true` and can not be deleted or have members changed. Dates are required and `end >= start`.
- Members (`SprintObjectAssignment`: requirement item, task, project) via `GET/POST member/`, `DELETE member/<assignment id>/` and `GET potential_member/?object_type=&search=`. Members must be reachable by the user, not Closed and not already in the sprint. Story points are derived (`SprintMemberService.recalculate_points`, completed = Closed members) and refreshed on member changes, transitions and retrieve.
- Everything is audited as `sprint` (membership changes as an `update` with a `members` change). The legacy parent-scoped actions (`/project/<id>/sprint/`, `/requirement/<id>/sprint/`, `SprintLinkService`) remain for the "Sprints" widget on those pages.
- Frontend: `components/sprint/` (`sprint_list_page`, `new_sprint`, `sprint_page`, `sprint_gantt`, `sprint_members`), routes `/sprint`, `/sprint/new`, `/sprint/:id`. The Gantt edits the member task/project's own dates through their endpoints. Not carried over from 0.31: nesting of sub-objects under their parent inside the sprint, and drag-to-resize bars.

### Request for Change and Change Tasks
`RequestForChangeViewSet` (`views/api_v1/request_for_change_api_view.py`, `/api/v1/request_for_change/`, `RequestForChangeService`) and the child `ChangeTaskViewSet` (`views/api_v1/change_task_api_view.py`, `/api/v1/request_for_change/<id>/change_task/`, `ChangeTaskService`, both in `services/request_for_change/`). A change task has no groups: `get_parent_object` and `check_child_belongs_to_parent` resolve it to its request for change, so every permission is the user's level on that RFC (read 1, create/edit 2, delete 4).

- **Create** needs only `title` + `group_list` (the "New object" form). `type`, `lead` and the three implementation dates are nullable until submit.
- **Draft only:** `PATCH` of an RFC and create/update/delete of its change tasks and blocks are refused once the status leaves Draft (400). The lead and `meta_data` can still change. `status` is read only everywhere.
- **Workflow** (`STATUS_TRANSITIONS`): `POST submit/` (Draft -> Waiting; every field in `SUBMIT_REQUIRED_FIELDS` must be filled, one `RequestForChangeGroupApproval` per group, groups without a group leader approve themselves, all approved -> Approved), `POST approve/` and `POST reject/` (group leaders only, checked in the service), `POST status/` for the rest (Waiting/Rejected -> Draft, Approved -> Started, Started -> Paused/Ready for QA/Finished/Failed, ...). Finishing needs every change task finished/rejected/failed. Change task statuses cascade on submit/approve/reject/back to draft. Every step writes an audit row (approvals as `approval_<group id>` changes).
- **Change tasks:** `seconds` is derived from the dates; the RFC's start/end follow the first start and last end of its tasks and the release date keeps its gap (`ChangeTaskService._recalculate_rfc_dates`, audited on the RFC). Task status moves (`POST .../status/`) only while the RFC is Started (423 otherwise) and a task blocked by an unfinished task can not start. Blocks use `ChangeTaskBlock` (`POST block/`, `DELETE block/<blocker id>/`), with no self blocks, duplicates or loops. The generic `LinkListService` is not used for change tasks.
- **Frontend:** `components/request_for_change/` (page, `rfc_details`, `rfc_plan`, `rfc_status`; own store `stores/request_for_change`) and `components/change_task/` (`change_task_list` on the RFC "Run sheet" tab, `new_change_task`, `change_task_page`, `change_task_details`, `change_task_blocks`, `change_task_status`; own store `stores/change_task`). Routes `/request_for_change/:id` and `/request_for_change/:parentId/change_task/{new,:id}`. Shared enums and transition tables: `utils/rfc.ts` (mirror the backend). Pages read their own store as well as the shared object store, so the RFC is fetched twice.
- Not carried over from 0.31: the "blocked list" being derived from `ObjectAssignment`, and the RFC dashboard approvals widget.

### Request path
```
browser -> local/urls.py
  -> NearBeach/urls/base.py
       api/v1/  -> api_public.py (SimpleRouter viewsets, schema/, docs/)
                -> api_internal.py (auth, OIDC, user/initial_data/; catch-all JSON 404)
       login / logout / reset-password views
       private/<uuid>/   private documents
       public_link/<uuid>/
       <path:_>  -> ApplicationView -> templates/NearBeach/application.html -> Vue SPA
```

### Layering for an API call
```
ViewSet (views/api_v1/*_api_view.py)
  @apply_schema(X_SCHEMA)            # docs
  @object_permission / @destination_permission
  -> Service (services/XxxService.py, subclass ObjectServiceAbstraction)
        ProjectService(destination="project", location_id=pk)
  -> Serializer (serializers/...)
  <- returns (data, http_status); the view wraps it in Response
```
Ids go into the constructor, not the methods: `create`, `delete`, `get_list`, `update` take only `request`. `location_id` is the object being acted on (0 when there is none). When that object lives inside another (requirement item, kanban card/column/level, change task, customer, note, link, document, group or user assignment, public link, sprint member), `parent_id` is the container and `destination` names the container's type; otherwise `parent_id` stays 0. A list the view paginates itself is `get_object_list` (returns a queryset; `get_list` then raises `NotImplementedError`).
Rate limits for auth endpoints: `utils/throttle/` (`THROTTLE_AUTH_*` env vars). Tests disable them.
Account lockout: `django-axes` locks a username + IP pair after `AXES_FAILURE_LIMIT` (default 5) failed password logins for `AXES_COOLOFF_MINUTES` (default 15). The login view passes `request._request` to `authenticate()`; `utils/axes_lockout.py` turns the lockout into `429 {"status": "locked_out"}`. Axes is disabled under `manage.py test` (tests that need it use `@override_settings(AXES_ENABLED=True)`). SSO/OIDC logins don't go through the password backend and aren't counted. Failed 2FA codes aren't counted either.

### My Profile (`/api/v1/profile/`)
Signed-in-user-only endpoints (`views/api_v1/profile/profile_api_view.py`, session auth + CSRF only, hidden from the OpenAPI schema, routed in `urls/api_internal.py`). Services live in `services/profile/` and always act on `request.user`, never an id from the URL or body: `ProfileService` (names, theme, picture, password), `TwoFactorService` (TOTP, email, static recovery codes via `django_otp`; the QR code is rendered server-side as an SVG data URI), `OAuthApplicationService` (a user's own `oauth2_provider` applications; the secret is shown once). The email address is read-only. Theme is a `UserSetting` (`THEME`, `{"theme": "light"|"dark"}`), returned by `initial_data` and applied as the `.dark` class by `composables/useTheme.ts`. Password changes, code checks and secret generation use `ProfileSensitiveThrottle` (per user; `AuthMinuteThrottle` only covers anonymous requests). Every write is audit-logged against `object_type="user"` (or `oauth_application`). Frontend: `components/profile/` (page + one folder per section), reached from the nav and the header picture. Calendar sync lives at `profile/calendar_sync/` (`GET/PATCH`, `retry/`, `<provider>/` `DELETE`, and the browser-navigated `<provider>/connect/` + `<provider>/callback/`, which redirect back to `/profile?calendar=connected` or `?calendar_error=<code>`), served by `services/profile/CalendarSyncProfileService.py`; method changes, connects and disconnects are audited against `object_type="user"`.

## 4. Frontend (`src/`)

- `main.ts` (app) and `login.ts` (login app); `pages/app/App.vue`, `pages/login_app`.
- `router/router.ts`, `loginRouter.ts`.
- `stores/` (Pinia): documentation, error, nav, object, object_meta_data, permissions, search, user.
- `composables/`: `safeFetch`, `getCsrfToken`, `failedValidation`, `getSafeNextUrl`, `useSsoProviders`.
- `components/<feature>/`: each component folder has `Name.vue`, `Name.spec.ts`, `index.ts`. Shared: `object_components/*`, `prefab/*`.
- i18n: `petite-vue-i18n`; `locales/en.json` is bundled, others (`ja.json`) lazy-load; page language from `<html lang>`. `scripts/extract-locales.mjs` and `locales.spec.ts` keep files in sync.
- Accessibility is first-class (`skip_links`, `styles/_accessibility.css`, axe in `e2e/test_accessibility.py`).
- Dev: Vite on :5173 alongside Django :8000 (`vite_hmr_client` / `vite_asset` template tags). Prod: `npm run build` into `NearBeach/static/NearBeach/`.

## 5. Common tasks

| Task | Command |
|---|---|
| Python env | `python3 -m venv venv && source venv/bin/activate && pip install -r requirements-dev.txt` |
| DB | `python3 manage.py migrate && python3 manage.py createsuperuser` |
| Backend server | `python3 manage.py runserver` |
| Frontend dev | `npm install && npm run dev` (Node ^22.12 or ^24) |
| Backend tests | `python3 manage.py test` |
| Frontend tests | `npm run test:unit` |
| Types / lint | `npm run type-check`, `npm run lint`, `npm run format`, `mypy NearBeach` |
| E2E | `DJANGO_ALLOW_ASYNC_UNSAFE=true python -m pytest -c e2e/pytest.ini e2e/test_project_creation.py --headed -v` |
| API fuzz | `scripts/run_schemathesis.sh` |
| Docs | `cd docs && make html` |

CI: CircleCI (backend on Python 3.12, frontend on Node 23 + Vitest + Playwright) and GitHub Actions (`type-check.yml`, `schemathesis.yml`, `deploy-*.yml`).

## 6. Testing

- Base mixin `NearBeach/tests/utils/BaseApiClass.py` (used as `class XTests(BaseApiClass, APITestCase)`; shared bases stay plain classes so no empty `TestCase` is collected): loads `NearBeach_basic_setup.json`, clears cache, disables auth throttling.
- Other fixtures: `NearBeach_no_setup.json`, `NearBeach_gdpr_setup.json`.
- `tests_api/test_permissions/` has one folder per role: admin, no_group, no_log_in, no_permission, read_only, team_intern, team_leader, team_member. New endpoints need coverage across these roles.
- Seed users in the dev DB: `admin`, `team_leader`, `team_member`, `team_intern`, `read_only`, `read_only_extra`, `team_no_permissions`, `no_group`, `dark_admin`.
- Permission/frontend test matrices: `docs/backend_permission_test_plan.xlsx`, `docs/frontend_unit_test_plan.xlsx`.

## 7. Conventions

- Python: PEP 8, black. New models and services must be fully type-annotated (mypy `disallow_untyped_defs` there). Service files are PascalCase (`ProjectService.py`); API views `*_api_view.py`; viewsets `XxxViewSet`; schema constants `XXX_SCHEMA`; destination strings are lowercase singular (`"project"`).
- Vue: small SFCs, `<script setup lang="ts">` (nearly all components), Pinia for shared state, spec beside component.
- Every user-visible string goes through i18n in **both** `en.json` and `ja.json` (backend: `gettext_lazy as _`).
- Permissions are always enforced server-side; hiding UI is not security.
- Git flow: features branch from `develop`, hotfixes from `main` (`docs/006-procedures/git-flow`).

### Design principles

Short form only; the full justifications and style guide live in the manual (`docs/005-design-decisions/`).

- Viewsets stay thin: schema + permission decorator + delegate to a Service.
- Services return `(data, status)`; errors are HTTP statuses, not exceptions to the client.
- Frontend HTTP always goes through `safeFetch` (never rejects; network failure = synthetic 503) and callers switch on `response.status`.
- Validation fails closed.

## 8. Known gaps and stale items

- `pyproject.toml` still says Django>=3.1 (used mainly for mypy config).
- `views/__pycache__` holds `.pyc` for deleted function views; ignore them.
- No Celery; `services/AsyncEmailService.py` is the only async piece.
- Root `tests/` is empty; backend tests live in `NearBeach/tests/`.
