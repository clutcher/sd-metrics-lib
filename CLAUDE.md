# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- Install for development with both provider extras: `pip install -e '.[jira,azure]'`. Without the `azure` extra, `tests/sources/azure/test_azure_updates_cache.py` and `tests/utils/test_provider_custom_key.py` fail at import with `No module named 'azure.devops'`.
- Run all tests: `python -m pytest tests` (the tests are `unittest.TestCase` classes, so `python -m unittest discover -s tests -t .` also works).
- Run one test: `python -m pytest tests/utils/test_time.py::<TestCaseClass>::<test_method>`.
- Build the sdist and wheel: `python -m build` (setuptools backend, output in `dist/`; the release skill builds into `dist/VERSION`).
- There is no linter, formatter or CI configuration in the repository.

`tests/example/` holds scripts that call real Jira and Azure DevOps APIs with credentials; they are manual integration examples, not unit tests, and pytest does not collect them because their names do not start with `test_`.

## Architecture

The library separates metric calculation from data sourcing. Calculators depend only on abstract interfaces, and vendor packages implement those interfaces.

- `sd_metrics_lib/calculators/`: `velocity.py` holds `AbstractMetricCalculator`, whose `calculate(velocity_time_unit, time_policy)` fetches and extracts task data once (lazily, guarded by `data_fetched`) and then computes the metric, so repeated `calculate()` calls with other units reuse the extracted data. `UserVelocityCalculator` splits each task's story points among users in proportion to their time share; `GeneralizedTeamVelocityCalculator` uses total spent time per task. `story_points.py` holds `ProportionalStoryPointCalculator`.
- `sd_metrics_lib/sources/`: the abstract contracts `TaskProvider.get_tasks()`, `StoryPointExtractor.get_story_points(task)`, `WorklogExtractor.get_work_time_per_user(task) -> Dict[str, Duration]` and `TaskTotalSpentTimeExtractor.get_total_spent_time(task) -> Duration`, plus generic implementations (proxy, function, attribute path, chained). `CachingTaskProvider` wraps any provider; its cache key is built from `provider.query` and `provider.additional_fields`, and it can serve a request from a cached superset of fields (`utils/cache.py`).
- `sd_metrics_lib/sources/abstract_worklog.py`: `AbstractStatusChangeWorklogExtractor` holds the shared algorithm that derives per-user work time from status and assignee change history. The Jira and Azure status-change extractors subclass it and only supply the vendor-specific hooks (how to read changes, users, timestamps, statuses).
- `sd_metrics_lib/sources/jira/` and `sd_metrics_lib/sources/azure/`: each has `query.py` (query builder for JQL or WIQL), `tasks.py` (paginated provider; only the Azure one takes an optional `ThreadPoolExecutor`), `story_points.py` and `worklog.py`. The vendor SDKs are optional extras, so core modules must not import them.
- `sd_metrics_lib/utils/time.py`: all time values are `Duration` objects with a `TimeUnit`; conversion between units goes through a `TimePolicy` (`ALL_HOURS` or `BUSINESS_HOURS`, the default in calculators). Extractors must return `Duration`, never raw numbers. `utils/worktime.py` turns two datetimes into working time (`SimpleWorkTimeExtractor` uses the "ramp then plateau" model introduced in 7.1.0).

The README documents every public class and is written to be read by LLMs as well; keep its API reference, import list and version history in sync with code changes. There are no re-export shims: users import from the physical modules, so moving a class is a breaking change.

## Releases

Commits use conventional prefixes (`feat:`, `fix:`, `refactor:`, `docs:`, `build:`). A release is a separate `build: version X.Y.Z release` commit that bumps `version` in `pyproject.toml` and adds an entry under "Version history" in `README.md`, tagged with `(Feature)`, `(Bug Fix)`, `(Breaking)`, `(Refactor)` or `(Docs)`. The project skill `/release VERSION` (`.claude/skills/release/`) runs the whole release, and `/github-release VERSION` creates only the GitHub release.
