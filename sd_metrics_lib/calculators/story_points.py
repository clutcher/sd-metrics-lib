from typing import Optional

from sd_metrics_lib.utils.time import Duration, TimePolicy


class ProportionalStoryPointCalculator:

    @staticmethod
    def calculate(
        story_points: Optional[float],
        developer_time: Optional[Duration],
        total_time: Optional[Duration],
        time_policy: TimePolicy = TimePolicy.BUSINESS_HOURS
    ) -> Optional[float]:
        if story_points is None:
            return None
        if developer_time is None or total_time is None:
            return None
        if total_time.is_zero():
            return None

        ratio = developer_time.to_seconds(time_policy) / total_time.to_seconds(time_policy)
        return story_points * ratio
