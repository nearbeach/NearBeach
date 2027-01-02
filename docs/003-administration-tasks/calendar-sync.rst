.. _calendar-sync:

Calendar Sync (My Planner)
##########################

People can have the time they book in **My Planner** copied into their own calendar. It is one way: changes made in
the calendar do not come back to NearBeach. Each person chooses how in **My Profile > Calendar sync**:

* **Off** - the default.
* **Email .ics invites** - an invite is emailed for every new, changed or removed event. It works with any calendar
  app and only needs email to be set up (see :ref:`system-variables`).
* **Google Calendar** or **Microsoft 365 / Outlook** - NearBeach writes the events straight into that calendar.
  These are only offered once you set up the provider below, and each person connects their own account. This
  connection is separate from :ref:`single-sign-on`.

When someone turns sync on, their events that have not ended yet are copied. When they turn it off or disconnect, the
copies already in their calendar are left there.


Google Calendar
===============

1. In the Google Cloud console, create an OAuth client of type **Web application** and enable the **Google Calendar
   API** for the project.
2. Add the redirect URI ``https://<your NearBeach host>/api/v1/profile/calendar_sync/google/callback/``.
3. On the consent screen, add the scope ``https://www.googleapis.com/auth/calendar.events``.
4. Set ``GOOGLE_CALENDAR_CLIENT_ID`` and ``GOOGLE_CALENDAR_CLIENT_SECRET``.


Microsoft 365 / Outlook
=======================

1. In Microsoft Entra ID, register an application with a **Web** platform.
2. Add the redirect URI ``https://<your NearBeach host>/api/v1/profile/calendar_sync/microsoft/callback/``.
3. Add the delegated Microsoft Graph permissions ``Calendars.ReadWrite``, ``User.Read`` and ``offline_access``, and
   create a client secret.
4. Set ``MICROSOFT_CALENDAR_CLIENT_ID``, ``MICROSOFT_CALENDAR_CLIENT_SECRET`` and, for a single-tenant app,
   ``MICROSOFT_CALENDAR_TENANT`` (default ``common``).


Settings
========

CALENDAR_TOKEN_KEY
------------------

Key used to encrypt the stored calendar tokens. Generate one with
``python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"``. If it is not set, a key
is derived from ``SECRET_KEY``. Changing either key means everyone has to connect their calendar again.

SITE_URL
--------

When set, invites and calendar events link back to the object the time was booked against, and the redirect URIs
above are built from it (useful behind a proxy).


Retrying Failed Syncs
=====================

Events are copied in the background as soon as they are saved. If that fails (the provider is down, email is not
working), NearBeach tries again up to five times. Schedule this command every 15 minutes (``python3 manage.py
updatecrontab`` installs it with the daily scheduler):

* ``python3 manage.py runcalendarsync``

Set ``CRONTAB_CALENDAR_SYNC_TIMESTR`` to change that schedule. People see failed events in My Profile and can try them
again there. If a provider stops accepting someone's connection, they are asked to reconnect.


Limits
======

* Events are sent with their exact start and end times, including all-day events. NearBeach does not know each
  person's time zone, so an all-day date could land on the wrong day.
* Only the owner's own calendar is updated. Invitees are not emailed yet.
