import unittest

from sd_metrics_lib.sources.jira.worklog import JiraResolutionTimeTaskTotalSpentTimeExtractor
from sd_metrics_lib.utils.time import Duration, TimeUnit


def create_task(created: str, resolved: str | None) -> dict:
    return {'fields': {'created': created, 'resolutiondate': resolved}}


class JiraResolutionTimeTestCase(unittest.TestCase):

    def test_should_count_one_business_day_when_task_is_resolved_24_hours_after_creation(self) -> None:
        # given
        monday_morning = '2026-11-23T09:00:00.000+0000'
        tuesday_morning = '2026-11-24T09:00:00.000+0000'
        task = create_task(monday_morning, tuesday_morning)

        # when
        spent_time = JiraResolutionTimeTaskTotalSpentTimeExtractor().get_total_spent_time(task)

        # then
        self.assertEqual(Duration.of(8, TimeUnit.HOUR), spent_time)

    def test_should_skip_weekend_when_task_is_resolved_after_weekend(self) -> None:
        # given
        friday_morning = '2026-11-27T09:00:00.000+0000'
        monday_morning = '2026-11-30T09:00:00.000+0000'
        task = create_task(friday_morning, monday_morning)

        # when
        spent_time = JiraResolutionTimeTaskTotalSpentTimeExtractor().get_total_spent_time(task)

        # then
        self.assertEqual(Duration.of(8, TimeUnit.HOUR), spent_time)

    def test_should_give_zero_when_task_is_not_resolved(self) -> None:
        # given
        task = create_task('2026-11-23T09:00:00.000+0000', None)

        # when
        spent_time = JiraResolutionTimeTaskTotalSpentTimeExtractor().get_total_spent_time(task)

        # then
        self.assertTrue(spent_time.is_zero())


if __name__ == '__main__':
    unittest.main()
