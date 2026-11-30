from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List

from sd_metrics_lib.calculators.metrics import MetricCalculator
from sd_metrics_lib.calculators.story_points import ProportionalStoryPointCalculator
from sd_metrics_lib.utils.time import TimeUnit, Duration, TimePolicy
from sd_metrics_lib.sources.story_points import StoryPointExtractor
from sd_metrics_lib.sources.tasks import TaskProvider
from sd_metrics_lib.sources.worklog import WorklogExtractor, TaskTotalSpentTimeExtractor


class AbstractMetricCalculator(MetricCalculator, ABC):

    def __init__(self) -> None:
        self.data_fetched = False

    def calculate(self, velocity_time_unit: TimeUnit = TimeUnit.DAY, time_policy: TimePolicy | None = None) -> Dict[str, float]:
        policy_used = time_policy or TimePolicy.BUSINESS_HOURS
        if not self.is_data_fetched():
            self._extract_data_from_tasks()
            self.mark_data_fetched()
        self._calculate_metric(velocity_time_unit, time_policy=policy_used)
        return self.get_metric()

    def mark_data_fetched(self):
        self.data_fetched = True

    def is_data_fetched(self):
        return self.data_fetched is True

    @abstractmethod
    def _calculate_metric(self, time_unit: TimeUnit, time_policy: TimePolicy):
        pass

    @abstractmethod
    def _extract_data_from_tasks(self):
        pass

    @abstractmethod
    def get_metric(self):
        pass


@dataclass(frozen=True)
class ResolvedTaskWorklog:
    story_points: float
    work_times_by_user_map: Dict[str, Duration]


@dataclass(frozen=True)
class ResolvedTaskSpentTime:
    story_points: float
    spent_time: Duration


class UserVelocityCalculator(AbstractMetricCalculator):

    def __init__(self, task_provider: TaskProvider,
                 story_point_extractor: StoryPointExtractor,
                 worklog_extractor: WorklogExtractor) -> None:
        super().__init__()
        self.task_provider = task_provider
        self.story_point_extractor = story_point_extractor
        self.worklog_extractor = worklog_extractor

        self.resolved_task_worklogs: List[ResolvedTaskWorklog] = []
        self.velocity_per_user = {}
        self.resolved_story_points_per_user = {}
        self.spent_time_per_user: Dict[str, Duration] = {}

    def _calculate_metric(self, time_unit: TimeUnit, time_policy: TimePolicy):
        self.resolved_story_points_per_user = self._sum_story_points_by_user(self.resolved_task_worklogs, time_policy)
        self.spent_time_per_user = self._sum_spent_time_by_user(self.resolved_task_worklogs, time_policy)
        self.velocity_per_user = self._divide_story_points_by_spent_time(
            self.resolved_story_points_per_user, self.spent_time_per_user, time_unit, time_policy)

    def _extract_data_from_tasks(self):
        tasks = self.task_provider.get_tasks()
        for task in tasks:
            task_story_points = self.story_point_extractor.get_story_points(task)
            if task_story_points is not None and task_story_points > 0:
                work_times_by_user_map = self.worklog_extractor.get_work_time_per_user(task)
                total_work_time = Duration.sum(work_times_by_user_map.values())
                if total_work_time:
                    self.resolved_task_worklogs.append(ResolvedTaskWorklog(task_story_points, work_times_by_user_map))

    def get_metric(self):
        return self.velocity_per_user

    def get_story_points(self):
        return self.resolved_story_points_per_user

    def get_spent_time(self):
        return self.spent_time_per_user

    @staticmethod
    def _sum_story_points_by_user(resolved_task_worklogs: List[ResolvedTaskWorklog],
                                  time_policy: TimePolicy) -> Dict[str, float]:
        story_points_by_user_map: Dict[str, float] = {}
        for task_worklog in resolved_task_worklogs:
            total_spent_time_on_task = Duration.sum(task_worklog.work_times_by_user_map.values(), time_policy)
            for user, user_spent_time_on_task in task_worklog.work_times_by_user_map.items():
                user_story_points = ProportionalStoryPointCalculator.calculate(
                    task_worklog.story_points, user_spent_time_on_task, total_spent_time_on_task, time_policy)
                story_points_by_user_map[user] = story_points_by_user_map.get(user, 0.0) + user_story_points

        return story_points_by_user_map

    @staticmethod
    def _sum_spent_time_by_user(resolved_task_worklogs: List[ResolvedTaskWorklog],
                                time_policy: TimePolicy) -> Dict[str, Duration]:
        spent_time_by_user_map: Dict[str, Duration] = {}
        for task_worklog in resolved_task_worklogs:
            for user, user_spent_time_on_task in task_worklog.work_times_by_user_map.items():
                user_spent_time_so_far = spent_time_by_user_map.get(user, Duration.zero())
                spent_time_by_user_map[user] = user_spent_time_so_far.add(user_spent_time_on_task, time_policy, TimeUnit.SECOND)

        return spent_time_by_user_map

    @staticmethod
    def _divide_story_points_by_spent_time(story_points_by_user_map: Dict[str, float],
                                           spent_time_by_user_map: Dict[str, Duration],
                                           time_unit: TimeUnit,
                                           time_policy: TimePolicy) -> Dict[str, float]:
        velocity_by_user_map: Dict[str, float] = {}
        for user, story_points in story_points_by_user_map.items():
            spent_time_in_unit = spent_time_by_user_map[user].convert(time_unit, time_policy).time_delta
            if spent_time_in_unit == 0:
                continue

            if story_points == 0:
                continue

            velocity_by_user_map[user] = story_points / spent_time_in_unit

        return velocity_by_user_map


class GeneralizedTeamVelocityCalculator(AbstractMetricCalculator):

    def __init__(self, task_provider: TaskProvider,
                 story_point_extractor: StoryPointExtractor,
                 time_extractor: TaskTotalSpentTimeExtractor) -> None:
        super().__init__()
        self.total_resolved_story_points = 0.0
        self.resolved_task_spent_times: List[ResolvedTaskSpentTime] = []
        self.total_spent_time: Duration = Duration.zero()
        self.velocity = None

        self.task_provider = task_provider
        self.story_point_extractor = story_point_extractor
        self.time_extractor = time_extractor

    def _calculate_metric(self, time_unit: TimeUnit, time_policy: TimePolicy):
        resolved_story_points = [task.story_points for task in self.resolved_task_spent_times]
        spent_times = [task.spent_time for task in self.resolved_task_spent_times]
        self.total_resolved_story_points = sum(resolved_story_points)
        self.total_spent_time = Duration.sum(spent_times, time_policy, TimeUnit.SECOND)
        spent_time = self.total_spent_time.convert(time_unit, time_policy).time_delta
        story_points = self.total_resolved_story_points

        if spent_time == 0:
            self.velocity = 0
        else:
            self.velocity = story_points / spent_time

    def _extract_data_from_tasks(self):
        tasks = self.task_provider.get_tasks()
        for task in tasks:
            task_story_points = self.story_point_extractor.get_story_points(task)
            if task_story_points is not None and task_story_points > 0:
                time_spent_on_task = self.time_extractor.get_total_spent_time(task)
                if time_spent_on_task:
                    self.resolved_task_spent_times.append(ResolvedTaskSpentTime(task_story_points, time_spent_on_task))

    def get_metric(self):
        return self.velocity

    def get_story_points(self):
        return self.total_resolved_story_points

    def get_spent_time(self):
        return self.total_spent_time
