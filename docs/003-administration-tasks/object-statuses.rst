.. _object-statuses:

Object Statuses
###############

Projects, tasks, requirements and requirement items each have their own list of statuses. Only superusers can change them.

Open **Settings** (the cog in the top navigation), choose **Object statuses**, and pick the kind of object.

Adding and editing a status
===========================

* Click **New status** to add one. It goes to the end of the list.
* Click **Edit** on a status to change its name or its higher order status.
* A name can only be used once in a list (capital letters do not matter). Requirements and requirement items allow
  50 characters, projects and tasks 100.

The **higher order status** groups statuses for the rest of NearBeach: Backlog, Normal, Blocked or Closed. A Closed status
marks an object as finished, and moving an object into one is recorded as closing it in the audit log.

Putting statuses in order
=========================

Drag a status to move it, or use its up and down arrows. **New objects start in the first status**, so keep a Backlog or
Normal status first.

Deleting a status
=================

Each status shows how many objects are in it. Click **Delete** on a status - the dialog repeats the count - and choose the status everything in it moves to. NearBeach moves the objects first, records the
change in each object's history, and then removes the status. This can not be undone. The last status can not be deleted -
objects always need somewhere to be.
