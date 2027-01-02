from django.core.management.base import BaseCommand
from django.conf import settings
import string
import os
import logging

LINE_COMMAND = "python3 {manage_path} runscheduler 2>&1\n"
LINE_TEMPLATE = "{timestr} {cmd}"
DEFAULT_TIME_STRING = "0 0 * * *"
# (command, setting holding its schedule, default schedule)
CRON_JOBS = (
    ("runscheduler", "CRONTAB_TIMESTR", DEFAULT_TIME_STRING),
    # Retries planner events that failed to reach the user's calendar
    ("runcalendarsync", "CRONTAB_CALENDAR_SYNC_TIMESTR", "*/15 * * * *"),
)
ALLOWED_CHARS = set(string.digits + "/*-, ")
DEFAULT_CRONTAB_PATH = "/etc/crontabs/nearbeach"


class ContabTime:

    _fields = (
        "minutes",
        "hours",
        "day_of_month",
        "month",
        "day_of_week",
    )

    _valid_ranges = (
        (0, 59),
        (0, 23),
        (1, 31),
        (1, 12),
        (0, 6),
    )

    def __init__(self, mins=None, hrs=None, dom=None, month=None, dow=None, *args):
        self._minutes = mins
        self._hours = hrs
        self._day_of_month = dom
        self._month = month
        self._day_of_week = dow
        self._extras = args

    @staticmethod
    def _get_value(x, max_value):
        if x == "*":
            # replace x with a valid value
            return max_value
        return int(x)

    def _get_values(self, x, min_value):
        return [self._get_value(y, min_value) for y in x]

    def _check_list(self, v, min_value, max_value):
        for x in v.split(","):
            if x == "":
                continue
            if not self._check_value(x, min_value, max_value):
                return False
        return True

    def _check_steps(self, v, min_value, max_value):
        if "/" in v:
            num, dom = v.split("/")
            if not self._check_value_in_range(num, min_value, max_value):
                return False
            if not self._check_value_in_range(dom, min_value, max_value):
                return False
        return True

    def _check_range(self, v, min_value, max_value):
        start, end = v.split("-")
        if not self._check_value_in_range(start, min_value, max_value):
            return False

        if "/" in end:
            if not self._check_steps(end, min_value, max_value):
                return False
        elif not self._check_value_in_range(end, min_value, max_value):
            return False
        return True

    def _check_value_in_range(self, v, min_value, max_value):
        value = self._get_value(v, min_value)
        if value < min_value or value > max_value:
            return False
        return True

    def _check_value(self, v, min_value=0, max_value=59):
        try:
            if len(set(v).difference(ALLOWED_CHARS)) > 0:
                return False
            elif "," in v:
                if not self._check_list(v, min_value, max_value):
                    return False
            elif "-" in v:
                if not self._check_range(v, min_value, max_value):
                    return False
            elif "/" in v:
                if not self._check_steps(v, min_value, max_value):
                    return False
            elif not self._check_value_in_range(v, min_value, max_value):
                return False
        except Exception as e:
            logging.error(e)
            return False

        return True

    def validate(self):
        if len(self._extras) != 0 or any(
            getattr(self, "_" + f) is None for f in self._fields
        ):
            raise ValueError("Invalid crontab")

        for f, r in zip(self._fields, self._valid_ranges):
            v = getattr(self, "_" + f)
            x = self._check_value(v, min_value=r[0], max_value=r[1])
            if not x:
                raise ValueError("Invalid crontab")

    @staticmethod
    def from_string(timestr):
        return ContabTime(*timestr.split(" "))

    def __str__(self):
        return " ".join(
            f
            for f in map(lambda x: getattr(self, "_" + x), self._fields)
            if f is not None
        )


class Command(BaseCommand):
    help = "Replaces the crontab entry for nearbeach"

    def handle(self, *args, **kwargs):
        if not hasattr(settings, "BASE_DIR"):
            # Missing base dir :O
            raise ValueError("BASE_DIR not set")

        manage_path = os.path.join(settings.BASE_DIR, "manage.py")
        with open(
            getattr(settings, "CRONTAB_PATH", DEFAULT_CRONTAB_PATH), "r+"
        ) as crontab:
            lines = crontab.readlines()

            for command, setting_name, default_timestr in CRON_JOBS:
                line_command = f"python3 {manage_path} {command} 2>&1\n"
                timestr = getattr(settings, setting_name, default_timestr)
                tab = ContabTime.from_string(timestr)
                tab.validate()

                found_index = -1
                for n, line in enumerate(lines):
                    if line.endswith(line_command):
                        found_index = n
                        break

                write_line = LINE_TEMPLATE.format(
                    timestr=timestr,
                    cmd=line_command,
                )

                if found_index == -1:
                    lines.append(write_line)
                else:
                    lines[found_index] = write_line

            crontab.seek(0)
            crontab.writelines(lines)
            # A shorter schedule string would otherwise leave the old file's tail behind
            crontab.truncate()
