from django.core.management.base import BaseCommand

from NearBeach.services.calendar_sync.CalendarSyncService import CalendarSyncService


class Command(BaseCommand):
    help = (
        "Retry planner events that have not reached the user's calendar yet (failed pushes back off, up to 5 tries). "
        "Run it from cron every 15 minutes; updatecrontab installs the entry."
    )

    def handle(self, *args, **kwargs):
        sync_ids = CalendarSyncService.due_for_retry()
        CalendarSyncService.push_many(sync_ids)
        self.stdout.write(f"Calendar sync: {len(sync_ids)} retried")
