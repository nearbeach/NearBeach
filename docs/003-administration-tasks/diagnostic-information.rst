.. _diagnostic-information:

Diagnostic Information
######################

The diagnostic page helps you find out why something is not working - for example why email is not arriving, or why
documents will not upload. Only superusers can open it.

Open **Settings** (the cog in the top navigation) and choose **Diagnostic information**.

Configuration
=============

The page lists the settings NearBeach reads from your Django settings file, and whether each one is filled in:

* **File storage** - which storage documents go to (the server's private folder, S3 / R2 / MinIO, or Azure), and the
  settings for S3 and Azure. Ignore the one you do not use.
* **Email** - the email backend, host, port, user, password and "from" address.
* **Allowed hosts and trusted origins** - ``ALLOWED_HOSTS`` and ``CSRF_TRUSTED_ORIGINS``.

Values that could be secrets - keys, passwords, connection strings - are never shown. Only "Yes" or "No" is.

If ``DEBUG`` is switched on, the page warns you. It should be off on a live system.

File storage test
=================

Click **Run test**. NearBeach uploads a small file to your file storage, downloads it, compares it with what it sent, and
removes it again. Each step shows OK or Failed, and a failed step shows what the storage said - for example an
access denied for a bucket. Nothing is left behind.

Email test
==========

Click **Send email** to send a test email to your own address. If you have no email address on your account the page
tells you. If the mail server refuses the email, the page shows its answer. If it says it sent but nothing arrives,
check your spam folder, and the email credentials in your settings.
