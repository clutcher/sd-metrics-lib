import unittest

from sd_metrics_lib.calculators.velocity import UserVelocityCalculator, GeneralizedTeamVelocityCalculator
from sd_metrics_lib.sources.story_points import ConstantStoryPointExtractor
from sd_metrics_lib.sources.tasks import ProxyTaskProvider
from sd_metrics_lib.sources.worklog import FunctionWorklogExtractor, FunctionTotalSpentTimeExtractor
from sd_metrics_lib.utils.time import Duration, TimeUnit, TimePolicy

TEST_USER = 'test_user'
OTHER_USER = 'other_user'


class VelocityTimeUnitsTestCase(unittest.TestCase):

    def test_should_give_one_story_point_per_day_when_user_spends_one_business_day_per_story_point(self) -> None:
        # given
        one_story_point = 1
        one_business_day = Duration.of(1, TimeUnit.DAY)
        calculator = UserVelocityCalculator(ProxyTaskProvider([{'id': 1}, {'id': 2}]),
                                            ConstantStoryPointExtractor(one_story_point),
                                            FunctionWorklogExtractor(lambda task: {TEST_USER: one_business_day}))

        # when
        velocity = calculator.calculate(TimeUnit.DAY)

        # then
        self.assertAlmostEqual(1.0, velocity[TEST_USER])

    def test_should_give_same_velocity_when_worklog_is_in_days_or_in_business_hours(self) -> None:
        # given
        two_business_days_in_hours = Duration.of(16, TimeUnit.HOUR)
        two_business_days = Duration.of(2, TimeUnit.DAY)
        in_hours = UserVelocityCalculator(ProxyTaskProvider([{'id': 1}]),
                                          ConstantStoryPointExtractor(4),
                                          FunctionWorklogExtractor(lambda task: {TEST_USER: two_business_days_in_hours}))
        in_days = UserVelocityCalculator(ProxyTaskProvider([{'id': 1}]),
                                         ConstantStoryPointExtractor(4),
                                         FunctionWorklogExtractor(lambda task: {TEST_USER: two_business_days}))

        # when
        velocity_from_hours = in_hours.calculate(TimeUnit.DAY)
        velocity_from_days = in_days.calculate(TimeUnit.DAY)

        # then
        self.assertAlmostEqual(2.0, velocity_from_hours[TEST_USER])
        self.assertAlmostEqual(2.0, velocity_from_days[TEST_USER])

    def test_should_split_story_points_by_business_time_when_users_log_in_different_units(self) -> None:
        # given
        one_business_day = Duration.of(1, TimeUnit.DAY)
        one_business_day_in_hours = Duration.of(8, TimeUnit.HOUR)
        calculator = UserVelocityCalculator(
            ProxyTaskProvider([{'id': 1}]),
            ConstantStoryPointExtractor(4),
            FunctionWorklogExtractor(lambda task: {TEST_USER: one_business_day, OTHER_USER: one_business_day_in_hours}))

        # when
        calculator.calculate(TimeUnit.DAY)

        # then
        self.assertAlmostEqual(2.0, calculator.get_story_points()[TEST_USER])
        self.assertAlmostEqual(2.0, calculator.get_story_points()[OTHER_USER])

    def test_should_use_policy_of_each_call_when_calculate_is_called_twice(self) -> None:
        # given
        one_day = Duration.of(1, TimeUnit.DAY)
        calculator = UserVelocityCalculator(ProxyTaskProvider([{'id': 1}]),
                                            ConstantStoryPointExtractor(1),
                                            FunctionWorklogExtractor(lambda task: {TEST_USER: one_day}))

        # when
        business_velocity = calculator.calculate(TimeUnit.HOUR, TimePolicy.BUSINESS_HOURS)
        calendar_velocity = calculator.calculate(TimeUnit.HOUR, TimePolicy.ALL_HOURS)

        # then
        self.assertAlmostEqual(1 / 8, business_velocity[TEST_USER])
        self.assertAlmostEqual(1 / 24, calendar_velocity[TEST_USER])

    def test_should_give_one_story_point_per_day_when_team_spends_one_business_day_per_story_point(self) -> None:
        # given
        one_story_point = 1
        one_business_day = Duration.of(1, TimeUnit.DAY)
        calculator = GeneralizedTeamVelocityCalculator(ProxyTaskProvider([{'id': 1}, {'id': 2}]),
                                                       ConstantStoryPointExtractor(one_story_point),
                                                       FunctionTotalSpentTimeExtractor(lambda task: one_business_day))

        # when
        velocity = calculator.calculate(TimeUnit.DAY)

        # then
        self.assertAlmostEqual(1.0, velocity)


if __name__ == '__main__':
    unittest.main()
