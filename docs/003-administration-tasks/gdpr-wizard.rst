.. _gdpr-wizard:

GDPR Wizard
###########

When someone asks to be forgotten, the GDPR wizard removes the data NearBeach holds about them. Only superusers can use it.

.. warning::
    Erasing is **permanent**. The data is deleted from the database, not hidden, and it can not be recovered. Check
    everything on the review step first, and keep a database backup if your policy needs one.

Open **Settings** (the cog in the top navigation) and choose **GDPR wizard**. The wizard has four steps.

1. What to erase
================

Choose **Customer**, **Organisation** or **User**.

2. Find it
==========

Search by name, email or id. Customers and organisations that were already deleted in NearBeach can still be found,
because soft-deleted data still has to be erased. You can not erase yourself.

3. Review
=========

The review shows what will happen, and changes nothing yet.

* **Needs your decision** - objects whose title or description mention the person's name or email. The ticked ones have the
  name and email overwritten with a random id. Some matches can be false (a short name inside another word), so untick
  any you want to leave, or open them in a new tab and edit them by hand.
* **What will be removed** - the objects linked to a customer (they stay, only the link goes), the objects an
  organisation owns (they are deleted with it), or the objects a user is assigned to.
* **Everything else deleted with it** - a count of every other record that goes with it.

What each kind of erasure does:

* **Customer** - the name and email are overwritten where you ticked, their links are removed, and the customer is deleted.
* **Organisation** - the organisation is deleted **together with its projects, tasks, requirements, customers, documents
  and notes**.
* **User** - the user is deleted. Everything they created or changed is handed to you, because deleting the user would
  otherwise delete all of it, so those records will show you as the author. Their assignments, tokens, devices, settings
  and group memberships are removed.

For all three, files stored for them (profile pictures and attached documents) are deleted from the file storage, their
old entries in the audit log lose what was recorded, and the erasure itself is logged without any personal data.

4. Confirm
==========

Type the phrase the page asks for (for example ``Deleting customer``) and click **Erase permanently**. The wizard tells you
how many objects were overwritten and how many stored files were deleted. If some files could not be deleted - for
example the storage was unreachable - it tells you, and you need to remove them by hand.
