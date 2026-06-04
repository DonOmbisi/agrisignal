import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from jobs.daily_fetch_job import run_daily_fetch
from jobs.regression_job import run_regression_job

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def start_scheduler() -> None:
    if scheduler.running:
        logger.info("APScheduler already running")
        return

    scheduler.add_job(
        run_daily_fetch,
        CronTrigger(hour=3, minute=0),
        id="daily_weather_fetch",
        replace_existing=True,
    )
    scheduler.add_job(
        run_regression_job,
        CronTrigger(day_of_week="sun", hour=2, minute=0),
        id="weekly_regression",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("APScheduler started: daily fetch 03:00 UTC, regression Sun 02:00 UTC")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
