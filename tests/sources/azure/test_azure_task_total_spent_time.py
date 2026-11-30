import unittest
from types import SimpleNamespace

from sd_metrics_lib.sources.azure.worklog import AzureTaskTotalSpentTimeExtractor
from sd_metrics_lib.utils.time import Duration, TimeUnit


def create_work_item(created: str, closed: str | None) -> SimpleNamespace:
    return SimpleNamespace(fields={'System.CreatedDate': created, 'Microsoft.VSTS.Common.ClosedDate': closed})


class AzureTaskTotalSpentTimeTestCase(unittest.TestCase):

    def test_should_count_one_business_day_when_work_item_is_closed_24_hours_after_creation(self) -> None:
        # given
        monday_morning = '2026-11-23T09:00:00.000+0000'
        tuesday_morning = '2026-11-24T09:00:00+0000'
        work_item = create_work_item(monday_morning, tuesday_morning)

        # when
        spent_time = AzureTaskTotalSpentTimeExtractor().get_total_spent_time(work_item)

        # then
        self.assertEqual(Duration.of(8, TimeUnit.HOUR), spent_time)

    def test_should_give_zero_when_work_item_is_not_closed(self) -> None:
        # given
        work_item = create_work_item('2026-11-23T09:00:00.000+0000', None)

        # when
        spent_time = AzureTaskTotalSpentTimeExtractor().get_total_spent_time(work_item)

        # then
        self.assertTrue(spent_time.is_zero())


if __name__ == '__main__':
    unittest.main()
