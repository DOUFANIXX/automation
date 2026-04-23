from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

from flask import current_app

from app.services import audit_service, jobs_service
from app.services.cambium_service import run_scan as run_cambium_scan
from app.services.inventory_service import upsert_devices
from app.services.scan_target_service import load_targets
from app.services.ubiquiti_service import run_scan as run_ubiquiti_scan


class JobManager:
    def __init__(self, app):
        self.app = app
        self.executor = ThreadPoolExecutor(max_workers=app.config["JOB_MAX_WORKERS"])
        self.lock = threading.Lock()
        self.running_vendors: set[str] = set()

    def enqueue_scan(self, vendor: str, requested_by: int | None, trigger_source: str = "manual") -> tuple[bool, int]:
        with self.app.app_context():
            if jobs_service.is_scan_running(vendor):
                existing = jobs_service.list_recent_jobs(limit=1)
                return False, existing[0]["id"] if existing else 0
            job_id = jobs_service.create_job("scan", vendor, trigger_source, requested_by)
            self.app.logger.info(
                "Queued scan job #%s for vendor=%s trigger=%s requested_by=%s",
                job_id,
                vendor,
                trigger_source,
                requested_by or "system",
            )

        self.executor.submit(self._run_scan_job, job_id, vendor)
        return True, job_id

    def _run_scan_job(self, job_id: int, vendor: str) -> None:
        with self.lock:
            self.running_vendors.add(vendor)

        with self.app.app_context():
            jobs_service.mark_job_running(job_id)
            targets = load_targets(self.app.config["SCAN_TARGETS_FILE"]).get(vendor, [])
            self.app.logger.info(
                "Starting scan job #%s for vendor=%s target_count=%s",
                job_id,
                vendor,
                len(targets),
            )
            try:
                if vendor == "cambium":
                    scan_result = run_cambium_scan(self.app.config, targets)
                else:
                    scan_result = run_ubiquiti_scan(self.app.config, targets)
                processed = upsert_devices(vendor, scan_result.devices)
                meta = {
                    "processed": processed,
                    "targets": len(targets),
                    "successful_targets": scan_result.successful_targets,
                    "failed_targets": len(scan_result.failed_targets),
                    "failure_samples": scan_result.failed_targets[: self.app.config["JOB_FAILURE_SAMPLE_LIMIT"]],
                }
                jobs_service.mark_job_finished(
                    job_id,
                    status="success",
                    message=_success_message(vendor, processed, scan_result.failed_targets),
                    meta=meta,
                )
                self.app.logger.info(
                    "Completed scan job #%s for vendor=%s processed=%s successful_targets=%s failed_targets=%s",
                    job_id,
                    vendor,
                    processed,
                    scan_result.successful_targets,
                    len(scan_result.failed_targets),
                )
                audit_service.log_event(
                    action="scan.completed",
                    resource_type="job",
                    resource_id=str(job_id),
                    details={
                        "vendor": vendor,
                        "processed": processed,
                        "targets": len(targets),
                        "successful_targets": scan_result.successful_targets,
                        "failed_targets": len(scan_result.failed_targets),
                        "summary": _success_message(vendor, processed, scan_result.failed_targets),
                        "outcome": "success",
                    },
                )
            except Exception as exc:
                current_app.logger.exception("Background scan failed for %s", vendor)
                failure_message = _failure_message(vendor, exc)
                jobs_service.mark_job_finished(
                    job_id,
                    status="failed",
                    message=failure_message,
                    meta={
                        "targets": len(targets),
                        "error_class": exc.__class__.__name__,
                    },
                )
                audit_service.log_event(
                    action="scan.failed",
                    resource_type="job",
                    resource_id=str(job_id),
                    details={
                        "vendor": vendor,
                        "targets": len(targets),
                        "outcome": "failed",
                        "summary": failure_message,
                        "error_class": exc.__class__.__name__,
                    },
                )
        with self.lock:
            self.running_vendors.discard(vendor)


def scan_ready(app, vendor: str) -> bool:
    return scan_readiness(app, vendor)["ready"]


def scan_readiness(app, vendor: str) -> dict:
    targets = load_targets(app.config["SCAN_TARGETS_FILE"]).get(vendor, [])
    running = jobs_service.is_scan_running(vendor)
    if vendor == "cambium":
        credentials_configured = bool(app.config["CAMBIUM_USERNAME"] and app.config["CAMBIUM_PASSWORD"])
    else:
        credentials_configured = bool(app.config["UBIQUITI_USERNAME"] and app.config["UBIQUITI_PASSWORD"])

    ready = bool(targets) and credentials_configured and not running
    if running:
        reason = f"A {vendor} scan is already queued or running."
    elif not targets:
        reason = f"No {vendor} scan targets are configured."
    elif not credentials_configured:
        reason = f"{vendor.title()} scan credentials are missing from the runtime configuration."
    else:
        reason = f"{vendor.title()} manual scan is ready."

    return {
        "vendor": vendor,
        "ready": ready,
        "running": running,
        "reason": reason,
        "targets": len(targets),
        "credentials_configured": credentials_configured,
    }


def _success_message(vendor: str, processed: int, failed_targets: list[dict]) -> str:
    if failed_targets:
        return (
            f"{vendor.title()} scan finished with partial coverage: {processed} rows imported and "
            f"{len(failed_targets)} target failures."
        )
    return f"{vendor.title()} scan completed successfully with {processed} imported rows."


def _failure_message(vendor: str, exc: Exception) -> str:
    return f"{vendor.title()} scan failed before import completed: {exc}"


class SchedulerThread(threading.Thread):
    def __init__(self, app, manager: JobManager):
        super().__init__(daemon=True)
        self.app = app
        self.manager = manager
        self.stop_event = threading.Event()

    def run(self) -> None:
        while not self.stop_event.is_set():
            with self.app.app_context():
                if self.app.config["SCHEDULER_ENABLED"]:
                    if scan_ready(self.app, "cambium") and jobs_service.should_schedule(
                        "cambium", self.app.config["CAMBIUM_SCAN_INTERVAL_MINUTES"]
                    ):
                        self.manager.enqueue_scan("cambium", None, trigger_source="scheduler")
                    if scan_ready(self.app, "ubiquiti") and jobs_service.should_schedule(
                        "ubiquiti", self.app.config["UBIQUITI_SCAN_INTERVAL_MINUTES"]
                    ):
                        self.manager.enqueue_scan("ubiquiti", None, trigger_source="scheduler")
            self.stop_event.wait(self.app.config["SCHEDULER_TICK_SECONDS"])

    def stop(self) -> None:
        self.stop_event.set()
