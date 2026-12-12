.. _manage-users:

Managing Users
##############

Create New Users
================

1. Log into NearBeach as an administrator

2. Choose "Settings" (the cog in the top navigation) and select "Users"

3. The user search page will load

4. Click "Add new user"

5. Fill out the username, email and a password (it has to pass the password rules - not too short, too common or all numbers), then click "Create new user"

.. note::
    A new user can only sign in once they are in a group. Add them to a group straight after creating them (see below).

.. note::
    Only a superuser can make someone a superuser, and only a superuser can change, deactivate or reset the password of a superuser. You can not deactivate your own account or remove your own superuser status.


Assigning Permissions and Groups to Users
=========================================

1. Log into NearBeach as an administrator

2. Choose "Settings" (the cog in the top navigation) and select "Users"

3. The user search page will load

4. Search for the user

5. Click on the appropriate user

6. User information page will load

7. Scroll to the "Groups and permission sets" section

8. In "Add people", tick the groups and permission sets to give them, then click "Add". Every group ticked is combined with every permission set ticked


.. note::
    To annotate that the user is a team leader for that group - tick the "Group leader" checkbox on that group's row


Resetting a Password
====================

Open the user, click "Reset password", and type the new password twice. The password has to pass the same rules as a new user's. The password is never shown or logged - the audit log only records that it changed, and the user is signed out of their other sessions.

Removing User from system
=========================

1. Log into NearBeach as an administrator

2. Choose "Settings" (the cog in the top navigation) and select "Users"

3. The user search page will load

4. Search for the user

5. Click on the appropriate user

6. User information page will load

7. Scroll to the "Groups and permission sets" section

8. Click "Remove" on every row. This will effectively remove them from the system. They will not be able to log into NearBeach

9. Switch "Active" to "No" and then click "Update user"

NearBeach does not recommend deleting users. As a delete command will cause a cascade of deletes, and will delete any object that has been modified by the user, or created by them. This will result in data loss.

If the user will need to go through a deletion process, brought on by GDPR (General Data Protection Regulation), we are currently writing functionality to tackle this. The functionality will;

#. Rename the user - and remove any credentials, and reset user's password.

#. Profile pictures will be delete from the blob storage

#. The system will remove any object assignments to the user

#. The system will migrate any "Change User" or "Creation user" records to a user id of choice.

The user is essentially dead information at this point, without the need of a destructive delete.