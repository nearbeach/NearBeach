import datetime

from django.test import SimpleTestCase

from NearBeach.utils.scheduled_object.frequency import is_due, validate_frequency_attribute

D = datetime.date


class ValidateFrequencyAttributeTests(SimpleTestCase):
    def test_valid_attributes_are_cleaned(self):
        cases = [
            ("Set Day of the Week", {"days_of_the_week": ["Friday", "monday", "monday"]},
             {"days_of_the_week": ["monday", "friday"]}),
            ("Weekly", {"day_of_the_week": "Tuesday", "junk": 1}, {"day_of_the_week": "tuesday"}),
            ("Fortnightly", {"day_of_the_week": "sunday"}, {"day_of_the_week": "sunday"}),
            ("X Days before End of the Month", {"days_before": 3}, {"days_before": 3}),
            ("Monthly", {"anything": 1}, {}),
        ]
        for frequency, attribute, expected in cases:
            with self.subTest(frequency):
                self.assertEqual(validate_frequency_attribute(frequency, attribute), (expected, None))

    def test_invalid_attributes_are_rejected(self):
        cases = [
            ("Set Day of the Week", {}), ("Set Day of the Week", {"days_of_the_week": []}),
            ("Set Day of the Week", {"days_of_the_week": ["funday"]}),
            ("Weekly", {"day_of_the_week": "nope"}), ("Fortnightly", None),
            ("X Days before End of the Month", {"days_before": -1}),
            ("X Days before End of the Month", {"days_before": 28}),
            ("X Days before End of the Month", {"days_before": True}),
            ("Weekly", "text"),
        ]
        for frequency, attribute in cases:
            with self.subTest((frequency, attribute)):
                clean, error = validate_frequency_attribute(frequency, attribute)
                self.assertIsNone(clean)
                self.assertTrue(error)


class IsDueTests(SimpleTestCase):
    start = D(2024, 1, 1)

    def due(self, frequency, attribute, today, last_run=None, start=None):
        return is_due(frequency, attribute, start or self.start, last_run, today)

    def test_set_day_of_the_week(self):
        attr = {"days_of_the_week": ["monday", "wednesday"]}
        self.assertTrue(self.due("Set Day of the Week", attr, D(2024, 1, 1)))
        self.assertFalse(self.due("Set Day of the Week", attr, D(2024, 1, 2)))
        self.assertTrue(self.due("Set Day of the Week", attr, D(2024, 1, 3)))

    def test_never_due_twice_in_a_day(self):
        self.assertFalse(self.due("Weekly", {"day_of_the_week": "monday"}, D(2024, 1, 1), last_run=D(2024, 1, 1)))

    def test_weekly(self):
        attr = {"day_of_the_week": "monday"}
        self.assertTrue(self.due("Weekly", attr, D(2024, 1, 8)))
        self.assertFalse(self.due("Weekly", attr, D(2024, 1, 9)))

    def test_fortnightly_waits_fourteen_days(self):
        attr = {"day_of_the_week": "monday"}
        self.assertTrue(self.due("Fortnightly", attr, D(2024, 1, 1)))
        self.assertFalse(self.due("Fortnightly", attr, D(2024, 1, 8), last_run=D(2024, 1, 1)))
        self.assertTrue(self.due("Fortnightly", attr, D(2024, 1, 15), last_run=D(2024, 1, 1)))
        self.assertFalse(self.due("Fortnightly", attr, D(2024, 1, 16), last_run=D(2024, 1, 1)))

    def test_monthly_clamps_to_short_months(self):
        start = D(2024, 1, 31)
        self.assertTrue(self.due("Monthly", {}, D(2024, 3, 31), start=start))
        self.assertTrue(self.due("Monthly", {}, D(2024, 2, 29), start=start))
        self.assertFalse(self.due("Monthly", {}, D(2024, 2, 28), start=start))

    def test_start_and_end_of_the_month(self):
        self.assertTrue(self.due("Start of the Month", {}, D(2024, 2, 1)))
        self.assertFalse(self.due("Start of the Month", {}, D(2024, 2, 2)))
        self.assertTrue(self.due("End of the Month", {}, D(2024, 2, 29)))
        self.assertFalse(self.due("End of the Month", {}, D(2024, 2, 28)))

    def test_x_days_before_end_of_the_month(self):
        attr = {"days_before": 2}
        self.assertTrue(self.due("X Days before End of the Month", attr, D(2024, 2, 27)))
        self.assertTrue(self.due("X Days before End of the Month", attr, D(2024, 1, 29)))
        self.assertFalse(self.due("X Days before End of the Month", attr, D(2024, 1, 30)))

    def test_unknown_frequency_is_never_due(self):
        self.assertFalse(self.due("Whenever", {}, D(2024, 1, 1)))
