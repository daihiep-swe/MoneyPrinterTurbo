import os
import shutil
from typing import Iterable

from loguru import logger

from app.config import config
from app.models import const
from app.services import state as sm
from app.utils import file_security, utils


def _config_bool(key: str, default: bool = False) -> bool:
    value = config.app.get(key, default)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def cleanup_after_publish_enabled() -> bool:
    return _config_bool("storage_cleanup_after_publish", False)


def _has_other_processing_tasks(current_task_id: str) -> bool:
    try:
        tasks, _ = sm.state.get_all_tasks(page=1, page_size=10000)
    except Exception as exc:
        logger.warning(f"failed to inspect running tasks before cleanup: {str(exc)}")
        return True

    for task in tasks:
        if task.get("task_id") == current_task_id:
            continue
        if task.get("state") == const.TASK_STATE_PROCESSING:
            return True
    return False


def _safe_remove_directory(base_dir: str, target_dir: str) -> bool:
    try:
        resolved_target = file_security.resolve_path_within_directory(
            base_dir, target_dir, require_file=False
        )
    except ValueError as exc:
        logger.warning(
            f"skip cleanup outside allowed directory: {target_dir}, error: {str(exc)}"
        )
        return False

    if not os.path.isdir(resolved_target):
        return False

    shutil.rmtree(resolved_target, ignore_errors=True)
    logger.info(f"storage cleanup removed directory: {resolved_target}")
    return True


def cleanup_task_outputs(task_id: str) -> dict:
    storage_dir = utils.storage_dir(create=True)
    tasks_dir = utils.task_dir()
    task_dir = utils.task_dir(task_id)
    removed = []
    skipped = []

    if _safe_remove_directory(tasks_dir, task_dir):
        removed.append(task_dir)
    else:
        skipped.append(task_dir)

    if _config_bool("storage_cleanup_remove_cache_videos", True):
        cache_dir = utils.storage_dir("cache_videos", create=True)
        if _has_other_processing_tasks(task_id):
            skipped.append(cache_dir)
            logger.info(
                "storage cleanup skipped cache_videos because another task is processing"
            )
        elif _safe_remove_directory(storage_dir, cache_dir):
            removed.append(cache_dir)
            os.makedirs(cache_dir, exist_ok=True)
        else:
            skipped.append(cache_dir)

    if _config_bool("storage_cleanup_remove_temp", True):
        temp_dir = utils.storage_dir("temp", create=True)
        if _has_other_processing_tasks(task_id):
            skipped.append(temp_dir)
        elif _safe_remove_directory(storage_dir, temp_dir):
            removed.append(temp_dir)
            os.makedirs(temp_dir, exist_ok=True)

    return {"removed": removed, "skipped": skipped}


def publish_results_are_complete(results: Iterable[dict]) -> bool:
    results = list(results or [])
    if not results:
        return False

    telegram_required = _config_bool("telegram_enabled", False)
    for item in results:
        r2_result = item.get("r2") or {}
        telegram_result = item.get("telegram") or {}
        if not r2_result.get("success"):
            return False
        if telegram_required and not telegram_result.get("success"):
            return False
    return True


def public_video_urls(results: Iterable[dict]) -> list[str]:
    urls = []
    for item in results or []:
        url = (item.get("r2") or {}).get("url")
        if url:
            urls.append(url)
    return urls
