from django.core.management.base import BaseCommand

from NearBeach.services.ScheduledObjectRunService import ScheduledObjectRunService


class Command(BaseCommand):
    help = "Create the objects that are due from NearBeach's scheduled objects. Set up a daily cron job for this."

    def handle(self, *args, **kwargs):
        results = ScheduledObjectRunService.run()
        self.stdout.write(f"Scheduler: {results['created']} created, {results['failed']} failed")
