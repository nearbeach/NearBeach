.. _request_for_change:

Request For Change
##################

.. image:: request-for-change-screenshot.png
    :width: 600
    :alt: Screenshot of the Request for Change Wizard


Request for changes are used to notify all stakeholders of a deployment and it's processes. These are usually
managed by the "Change Advisory Board" and should detail out which responsibilities falls on which users. Exactly
what time a task will be implemented and how long it will take.

Create New Request For Change
=============================

#. In the navigation menu at the top of the page. Click on the option "New Object"

#. In the dropdown, click on the option "New Request for Change"

#. Give the request for change a title and choose the group it belongs to, then click "Create". Nothing else is
   needed at this point - you are taken straight to the new draft.

#. Fill out the rest of the draft. Each section saves on its own:

    #. **General details** - the title and the description

    #. **Change details** - type, version number, change lead, priority, risk, impact and the implementation start,
       end and release dates. The change lead has to belong to one of the groups of the request for change.

    #. **Plans** (tabs) - the risk and impact analysis, the implementation plan, the back out plan and the test plan

    #. **Run sheet** (tab) - the change tasks (see below). The start, end and release dates follow the change tasks
       as they are added.

#. Once everything is filled out, click "Submit for approval" (see "Starting Request For Change").

.. note:: Only a draft can be edited. After it has been submitted only the change lead can be changed.

Search for Request For Change
=============================

#. In the navigation menu at the top of the page. Click on the option "Find Objects"

#. In the dropdown, click on the option "List all Objects"

#. The "Search" page will load. Use the search field to search for your required request for change.

.. note:: Spaces are considered wildcards in this search.

Update Request For Change
=========================

#. Use the method above to find the appropriate Request for Change you wish to edit.

#. Edit the fields while the request for change is a draft. Click the "Update" button under each section to save it.

Create Change Tasks
===================

.. image:: run-sheet-screenshot.png
    :width: 600
    :alt: Screenshot of the Run Sheet under the Request for Change

**Assumption:** You are currently on a draft of a Request for Change

#. Open the "Run sheet" tab and click on "New change task"

#. Fill out the title, the start and end date, the assigned user and the QA user. Only members of the groups of the
   request for change can be chosen.

#. Click "Create". You are taken to the new change task, which also appears on the run sheet.

Update Change Tasks
===================

.. image:: run-sheet-list-screenshot.png
    :width: 600
    :alt: Screenshot of the run sheet list

#. Find the Change Task you would like to edit on the run sheet, and click on it

#. Edit the title, description, dates, people, "required by" and downtime, then save

#. The "Blocks" tab defines which change tasks have to finish before this one can start. A change task can not block
   itself, and two change tasks can not wait on each other.

#. The "Activity" tab lists every change that was made to the change task

#. To delete the change task (draft only, full permission needed) click "Delete change task" and confirm

#. To navigate back to the Request for Change, click on the "Back to the request for change" link at the top of the page

.. note:: The run sheet can only be changed while the request for change is a draft.

Starting Request For Change").

.. note:: Only a draft can be edited. After it has been submitted only the change lead can be changed.

Search for Request For Change
=============================

#. In the navigation menu at the top of the page. Click on the option "Find Objects"

#. In the dropdown, click on the option "List all Objects"

#. The "Search" page will load. Use the search field to search for your required request for change.

.. note:: Spaces are considered wildcards in this search.

Update Request For Change
=========================

#. Use the method above to find the appropriate Request for Change you wish to edit.

#. Edit the Request for change, and once completed click on the "Update Request for Change" button

Create Change Tasks
===================

.. image:: run-sheet-screenshot.png
    :width: 600
    :alt: Screenshot of the Run Sheet under the Request for Change

**Assumption:** You are currently on a draft of a Request for Change

#. Under the "Run Sheet" section, click on the "New Change Item"

#. The "Change Task" wizard will appear

    .. image:: change-task-wizard-screenshot.png
        :width: 600
        :alt: Screenshot of the Change task wizard

#. Fill out the form appropriately. Please note the datetime should reflect the start and end date of this particular task.

#. Click either of the "Add" buttons to add the change task. The newly created change task will appear in the list.


Update Change Tasks
===================

.. image:: run-sheet-list-screenshot.png
    :width: 600
    :alt: Screenshot of the run sheet list

#. Find the Change Task you would like to edit, and click on it

#. Change Task information page will load

#. Edit the fields appropriately and hit the "Save" button to update the change task

#. The following information for the change task is located at the bottom of the page

    #. **Change Task Links** - Defines which changes tasks will be blocking this particular change task

    #. **Description** - Further explaination of the change task (optional)

    #. **Misc** - Defines if there is downtime, or defines who the stakeholders are for this task

#. To navigate back to the Request for Change, click on the "Go Back" link at the top of the page

Starting Request For Change
===========================

**Assumption:** You are currently on a draft of a Request for Change

#. To start a RFC, click on the "Submit RFC for Approval".

#. The RFC is sent to all Team Leaders within the assigned groups.

#. At least one team leader from each group has to approve with no rejections

#. If there are no team leaders for the groups, an auto approval process will occur

#. Every group that has a group leader has to approve. A group leader sees "Approve" and "Reject" buttons while the
   request for change is waiting. Any rejection rejects the whole request for change.

#. Once every group has approved, the request for change and all its change tasks become "Approved"

Running The Request For Change
==============================

#. An approved request for change is started with the "Start / resume" button. A waiting or rejected request for
   change can be sent "Back to draft" to be changed and submitted again.

#. While it is started, the request for change can be paused, sent to QA, finished or failed.

#. While it is started, each change task on the run sheet can be started, paused, sent to QA, finished or failed.
   Finishing or failing a change task has to be confirmed. A change task that is blocked by a change task that has not
   finished can not be started.

#. A request for change can only be finished once every change task is finished, rejected or failed.
