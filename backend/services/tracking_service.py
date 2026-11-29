from scrapers.factory import ScraperFactory
from scrapers.ekart import fetch_ekart_batch
from scrapers.bluedart import fetch_bluedart_batch
from datetime import datetime
import asyncio
import gc
import time
import config

RETRYABLE_STATUSES = {"Scrape Failed", "Scrape Error", "Retry Needed (Rate Limit)"}
EKART_BATCH_SIZE = 25
BLUEDART_BATCH_SIZE = 8

def _courier_bucket(courier: str) -> str:
    c = (courier or "").lower()
    if "ekart" in c or "myntra" in c:
        return "ekart"
    if "shadowfax" in c:
        return "shadowfax"
    if "delhivery" in c:
        return "delhivery"
    if "blue" in c:
        return "bluedart"
    if "xpress" in c:
        return "xpressbees"
    return "other"

def is_return_id_only(awb: str, return_id: str = "") -> bool:
    """Return True when AJIO's RT... Return ID was placed into Tracking No instead of an AWB."""
    awb_u = str(awb or "").strip().upper()
    ret_u = str(return_id or "").strip().upper()
    return bool(awb_u.startswith("RT") and ret_u and awb_u == ret_u)

class TrackingService:
    paused_task_ids = set()

    @classmethod
    def request_stop(cls, task_id: str):
        if task_id:
            cls.paused_task_ids.add(task_id)

    @classmethod
    def clear_stop(cls, task_id: str):
        if task_id:
            cls.paused_task_ids.discard(task_id)

    @classmethod
    def is_stopped(cls, task_id: str) -> bool:
        return bool(task_id and task_id in cls.paused_task_ids)

    @staticmethod
    def _create_loop_semaphores(capture_screenshot: bool):
        if capture_screenshot:
            return asyncio.Semaphore(getattr(config, "MAX_GLOBAL_SCREENSHOT_WORKERS", 1)), {}
        global_sem = asyncio.Semaphore(getattr(config, "MAX_GLOBAL_DATA_WORKERS", 8))
        courier_sems = {
            "ekart": asyncio.Semaphore(2),      # 2 parallel batches of 25 = 50 AWBs in flight
            "bluedart": asyncio.Semaphore(2),   # 2 parallel batches of 8 = 16 AWBs in flight
            "shadowfax": asyncio.Semaphore(1),  # 1 worker with gentle pacing prevents HTTP 429
            "delhivery": asyncio.Semaphore(3),
            "xpressbees": asyncio.Semaphore(3),
            "other": asyncio.Semaphore(3),
        }
        return global_sem, courier_sems

    @staticmethod
    def _apply_result_to_group(group, result: dict, last_sync_str: str):
        for s in group:
            s["status"] = result["status"]
            s["last_location"] = result["last_location"]
            s["timestamp"] = result["timestamp"]
            s["last_sync"] = last_sync_str
            s["screenshot"] = result.get("screenshot", "-")
            s["events"] = result.get("events", [])

    @staticmethod
    async def track_shipments(
        shipments,
        task_id,
        progress_callback,
        capture_screenshot: bool = False,
        completed_offset: int = 0,
        grand_total: int = None
    ) -> str:
        TrackingService.clear_stop(task_id)
        total = len(shipments)
        display_total = grand_total if (grand_total and grand_total >= total + completed_offset) else (completed_offset + total)
        if total == 0:
            await progress_callback(
                progress=100,
                current_action="Tracking run completed",
                log_message="No shipments to process.",
                log_level="success",
                skip_shipments_update=True
            )
            return "completed"

        start_time = time.time()
        workers = 1 if capture_screenshot else getattr(config, "MAX_GLOBAL_DATA_WORKERS", 8)
        print(f"\n==================================================")
        print(f"[*] [BATCH TRACKING STARTED] Total AWBs: {total} (Display Total: {display_total}, Offset: {completed_offset})")
        print(f"    Global Workers: {workers} Max Parallel | Image Mode: {capture_screenshot} | Time: {time.strftime('%H:%M:%S')}")
        print(f"==================================================")

        # Group duplicate AWBs so each unique (AWB, courier) is only scraped once
        groups_map = {}
        ordered_groups = []
        for s in shipments:
            awb = str(s.get("tracking_number", "")).strip()
            courier = str(s.get("courier", "")).strip()
            key = (awb.upper(), courier.lower())
            if key not in groups_map:
                grp = [s]
                groups_map[key] = grp
                ordered_groups.append(grp)
            else:
                groups_map[key].append(s)

        completed_count = completed_offset
        lock = asyncio.Lock()
        active_sem, courier_sems = TrackingService._create_loop_semaphores(capture_screenshot)
        retry_groups = []

        def _calc_main_pct() -> int:
            if display_total <= 0:
                return 0
            # Hold at 99% until completion/auto-retry finishes
            return min(99, int((completed_count / display_total) * 100))

        async def process_single_group(group, custom_sem=None, is_retry_pass: bool = False, retry_idx: int = 0, retry_total: int = 0):
            nonlocal completed_count
            if TrackingService.is_stopped(task_id):
                return

            lead = group[0]
            awb = str(lead.get("tracking_number", "")).strip()
            courier = str(lead.get("courier", "")).strip()
            return_id = str(lead.get("return_id", "")).strip()

            if is_return_id_only(awb, return_id):
                last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
                res = {
                    "status": "Return ID Only (No AWB)",
                    "last_location": "No courier AWB generated",
                    "timestamp": "-",
                    "screenshot": "-",
                    "events": []
                }
                TrackingService._apply_result_to_group(group, res, last_sync_str)
                async with lock:
                    completed_count += len(group)
                    pct = _calc_main_pct()
                    await progress_callback(
                        progress=pct,
                        current_action=f"Checked {awb} ({completed_count}/{display_total})",
                        log_message=f"[{completed_count}/{display_total}] {courier} {awb}: Return ID Only (No AWB)",
                        log_level="warning",
                        shipment=lead,
                        record_api=False
                    )
                return

            scraper = ScraperFactory.get_scraper(courier, awb=awb)
            if not scraper:
                last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
                res = {
                    "status": "Scraper Not Implemented",
                    "last_location": "Service pending integration",
                    "timestamp": "-",
                    "screenshot": "-",
                    "events": []
                }
                TrackingService._apply_result_to_group(group, res, last_sync_str)
                async with lock:
                    completed_count += len(group)
                    pct = _calc_main_pct()
                    await progress_callback(
                        progress=pct,
                        current_action=f"Skipped {awb} ({completed_count}/{display_total})",
                        log_message=f"[{completed_count}/{display_total}] Scraper for '{courier}' not implemented. Skipped {awb}.",
                        log_level="warning",
                        shipment=lead,
                        record_api=False
                    )
                return

            sem_outer = custom_sem or active_sem
            bucket = _courier_bucket(courier)
            sem_inner = None if (capture_screenshot or custom_sem) else courier_sems.get(bucket)

            async with sem_outer:
                if TrackingService.is_stopped(task_id):
                    return
                if sem_inner is not None:
                    await sem_inner.acquire()
                try:
                    if TrackingService.is_stopped(task_id):
                        return
                    try:
                        result = await scraper.track(awb, capture_screenshot=capture_screenshot)
                        last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
                        TrackingService._apply_result_to_group(group, result, last_sync_str)

                        is_retryable = bool(result.get("retryable")) or (result.get("status") in RETRYABLE_STATUSES)
                        if is_retryable and not is_retry_pass and not capture_screenshot:
                            async with lock:
                                retry_groups.append(group)

                        status_l = (result.get("status") or "").lower()
                        log_level = "success" if "delivered" in status_l else "info"
                        if "error" in status_l or "invalid" in status_l or "retry needed" in status_l:
                            log_level = "error"

                        async with lock:
                            if not is_retry_pass:
                                completed_count += len(group)
                                pct = _calc_main_pct()
                                action_txt = f"Tracked {awb} ({completed_count}/{display_total})"
                                log_msg = f"[{completed_count}/{display_total}] {courier} {awb}: {result['status']}"
                            else:
                                pct = min(99, 95 + int(((retry_idx + 1) / max(1, retry_total)) * 4))
                                action_txt = f"Retrying ({retry_idx + 1}/{retry_total}): {awb}"
                                log_msg = f"[RETRY {retry_idx + 1}/{retry_total}] {courier} {awb}: {result['status']}"
                            print(log_msg)
                            if not TrackingService.is_stopped(task_id):
                                await progress_callback(
                                    progress=pct,
                                    current_action=action_txt,
                                    log_message=log_msg,
                                    log_level=log_level,
                                    shipment=lead,
                                    record_api=True
                                )
                    except Exception as e:
                        error_msg = str(e) or type(e).__name__
                        last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
                        res = {
                            "status": "Scrape Failed",
                            "last_location": error_msg,
                            "timestamp": "-",
                            "screenshot": "-",
                            "events": []
                        }
                        TrackingService._apply_result_to_group(group, res, last_sync_str)
                        if not is_retry_pass and not capture_screenshot:
                            async with lock:
                                retry_groups.append(group)
                        async with lock:
                            if not is_retry_pass:
                                completed_count += len(group)
                                pct = _calc_main_pct()
                                action_txt = f"Error {awb} ({completed_count}/{display_total})"
                                log_msg = f"[{completed_count}/{display_total}] Error {courier} {awb}: {error_msg}"
                            else:
                                pct = min(99, 95 + int(((retry_idx + 1) / max(1, retry_total)) * 4))
                                action_txt = f"Retry error {awb} ({retry_idx + 1}/{retry_total})"
                                log_msg = f"[RETRY {retry_idx + 1}/{retry_total}] Error {courier} {awb}: {error_msg}"
                            print(log_msg)
                            await progress_callback(
                                progress=pct,
                                current_action=action_txt,
                                log_message=log_msg,
                                log_level="error",
                                shipment=lead,
                                record_api=True
                            )
                finally:
                    if sem_inner is not None:
                        sem_inner.release()

                if TrackingService.is_stopped(task_id):
                    return

                if is_retry_pass:
                    await asyncio.sleep(0.55)
                elif bucket == "shadowfax":
                    await asyncio.sleep(0.45)
                elif not capture_screenshot:
                    await asyncio.sleep(0.05)

        async def process_batch_groups(batch_kind: str, batch_groups):
            nonlocal completed_count
            if TrackingService.is_stopped(task_id) or not batch_groups:
                return

            bucket = "ekart" if batch_kind == "ekart_batch" else "bluedart"
            sem_inner = courier_sems.get(bucket)
            awb_list = [str(g[0].get("tracking_number", "")).strip() for g in batch_groups]

            async with active_sem:
                if TrackingService.is_stopped(task_id):
                    return
                if sem_inner is not None:
                    await sem_inner.acquire()
                try:
                    if TrackingService.is_stopped(task_id):
                        return
                    fetch_fn = fetch_ekart_batch if batch_kind == "ekart_batch" else fetch_bluedart_batch
                    results_map = await asyncio.to_thread(fetch_fn, awb_list)
                    last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

                    leads_updated = []
                    batch_retry = []
                    added_rows = 0
                    for g in batch_groups:
                        awb = str(g[0].get("tracking_number", "")).strip()
                        res = results_map.get(awb) or {
                            "status": "Retry Needed (Rate Limit)",
                            "last_location": f"{bucket.title()} missing batch result",
                            "timestamp": "-",
                            "screenshot": "-",
                            "events": [],
                            "retryable": True
                        }
                        TrackingService._apply_result_to_group(g, res, last_sync_str)
                        leads_updated.append(g[0])
                        added_rows += len(g)
                        if bool(res.get("retryable")) or (res.get("status") in RETRYABLE_STATUSES):
                            batch_retry.append(g)

                    async with lock:
                        completed_count += added_rows
                        if batch_retry:
                            retry_groups.extend(batch_retry)
                        pct = _calc_main_pct()
                        label = "Ekart" if bucket == "ekart" else "BlueDart"
                        msg = f"[{completed_count}/{display_total}] {label} batch ({len(batch_groups)} AWBs) synced"
                        print(msg)
                        if not TrackingService.is_stopped(task_id):
                            await progress_callback(
                                progress=pct,
                                current_action=f"Synced {label} batch ({completed_count}/{display_total})",
                                log_message=msg,
                                log_level="info",
                                shipments_batch=leads_updated,
                                record_api=True
                            )
                except Exception as e:
                    # Fallback gracefully to single-item tracking if unexpected batch exception occurs
                    print(f"[{bucket.upper()} BATCH ERROR] {e} - queueing {len(batch_groups)} groups for single retry")
                    last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
                    leads_updated = []
                    added_rows = 0
                    for g in batch_groups:
                        res = {
                            "status": "Retry Needed (Rate Limit)",
                            "last_location": f"{bucket.title()} batch error: {str(e)[:60]}",
                            "timestamp": "-",
                            "screenshot": "-",
                            "events": [],
                            "retryable": True
                        }
                        TrackingService._apply_result_to_group(g, res, last_sync_str)
                        leads_updated.append(g[0])
                        added_rows += len(g)
                    async with lock:
                        completed_count += added_rows
                        retry_groups.extend(batch_groups)
                        await progress_callback(
                            progress=_calc_main_pct(),
                            current_action=f"Batch error ({completed_count}/{display_total})",
                            log_message=f"[{completed_count}/{display_total}] {bucket.title()} batch fallback queued",
                            log_level="warning",
                            shipments_batch=leads_updated,
                            record_api=True
                        )
                finally:
                    if sem_inner is not None:
                        sem_inner.release()

                await asyncio.sleep(0.05)

        if capture_screenshot:
            chunk_size = 25
            total_chunks = (len(ordered_groups) + chunk_size - 1) // chunk_size
            for chunk_idx in range(total_chunks):
                if TrackingService.is_stopped(task_id):
                    break
                start_i = chunk_idx * chunk_size
                end_i = min(start_i + chunk_size, len(ordered_groups))
                chunk = ordered_groups[start_i:end_i]
                print(f"\n[IMAGE MODE] >>> Starting Batch {chunk_idx + 1}/{total_chunks} (AWBs {start_i + 1} to {end_i})...")
                tasks = [asyncio.create_task(process_single_group(g)) for g in chunk]
                try:
                    await asyncio.gather(*tasks)
                except asyncio.CancelledError:
                    for t in tasks:
                        if not t.done():
                            t.cancel()
                    raise

                try:
                    from browser.playwright_manager import playwright_manager
                    await playwright_manager.close_browser()
                except Exception as b_err:
                    print(f"[TrackingService] Browser cleanup note: {b_err}")
                gc.collect()
        else:
            # Build fast batched work units: Ekart (25/req), BlueDart (8/req), others single
            immediate_groups = []
            ekart_groups = []
            bluedart_groups = []
            single_groups = []

            for g in ordered_groups:
                lead = g[0]
                awb = str(lead.get("tracking_number", "")).strip()
                courier = str(lead.get("courier", "")).strip()
                return_id = str(lead.get("return_id", "")).strip()
                if is_return_id_only(awb, return_id) or not ScraperFactory.get_scraper(courier, awb=awb):
                    immediate_groups.append(g)
                    continue
                bucket = _courier_bucket(courier)
                if bucket == "ekart":
                    ekart_groups.append(g)
                elif bucket == "bluedart":
                    bluedart_groups.append(g)
                else:
                    single_groups.append(g)

            work_coroutines = []
            for g in immediate_groups:
                work_coroutines.append(process_single_group(g))
            for i in range(0, len(ekart_groups), EKART_BATCH_SIZE):
                work_coroutines.append(process_batch_groups("ekart_batch", ekart_groups[i:i + EKART_BATCH_SIZE]))
            for i in range(0, len(bluedart_groups), BLUEDART_BATCH_SIZE):
                work_coroutines.append(process_batch_groups("bluedart_batch", bluedart_groups[i:i + BLUEDART_BATCH_SIZE]))
            for g in single_groups:
                work_coroutines.append(process_single_group(g))

            # Execute in small interruptible chunks so Stop pauses immediately
            unit_chunk_size = 4
            for i in range(0, len(work_coroutines), unit_chunk_size):
                if TrackingService.is_stopped(task_id):
                    break
                coro_slice = work_coroutines[i:i + unit_chunk_size]
                tasks = [asyncio.create_task(c) for c in coro_slice]
                try:
                    done, pending = await asyncio.wait(tasks, timeout=0.8)
                    while pending:
                        if TrackingService.is_stopped(task_id):
                            for p in pending:
                                p.cancel()
                            break
                        done_next, pending = await asyncio.wait(pending, timeout=0.4)
                except asyncio.CancelledError:
                    for t in tasks:
                        if not t.done():
                            t.cancel()
                    raise

            # Automatic slow cooldown retry pass for transient rate-limits / network errors
            if retry_groups and not TrackingService.is_stopped(task_id):
                total_retry = len(retry_groups)
                print(f"\n[AUTO-RETRY] Cooling down 2s before retrying {total_retry} transient failed/throttled AWBs...")
                await asyncio.sleep(2.0)
                if not TrackingService.is_stopped(task_id):
                    retry_sem = asyncio.Semaphore(2)
                    retry_tasks = [
                        asyncio.create_task(
                            process_single_group(
                                g,
                                custom_sem=retry_sem,
                                is_retry_pass=True,
                                retry_idx=idx,
                                retry_total=total_retry
                            )
                        )
                        for idx, g in enumerate(retry_groups)
                    ]
                    try:
                        await asyncio.gather(*retry_tasks)
                    except asyncio.CancelledError:
                        for t in retry_tasks:
                            if not t.done():
                                t.cancel()
                        raise

        if capture_screenshot:
            try:
                from browser.playwright_manager import playwright_manager
                await playwright_manager.close_browser()
            except Exception:
                pass

        was_stopped = TrackingService.is_stopped(task_id)
        TrackingService.clear_stop(task_id)

        elapsed_time = time.time() - start_time
        mins = int(elapsed_time // 60)
        secs = int(elapsed_time % 60)
        time_formatted = f"{mins}m {secs}s" if mins > 0 else f"{elapsed_time:.1f}s"

        if was_stopped:
            pct = min(99, int((completed_count / display_total) * 100)) if display_total > 0 else 0
            pause_msg = f"Paused at {completed_count}/{display_total} ({pct}%)"
            print(f"\n[*] [BATCH TRACKING PAUSED] {pause_msg} after {time_formatted}\n")
            await progress_callback(
                progress=pct,
                current_action=pause_msg,
                log_message=f"[PAUSED] Sync stopped at {completed_count}/{display_total}. Click Start to resume.",
                log_level="warning",
                skip_shipments_update=True
            )
            return "paused"

        avg_speed = elapsed_time / total if total > 0 else 0
        summary_msg = f"[DONE] Batch Finished! Tracked {total} AWBs in {time_formatted} (Avg: {avg_speed:.2f}s/AWB) with {workers} Workers"
        print(f"\n==================================================")
        print(f"[DONE] [BATCH TRACKING COMPLETED]")
        print(f"   Total AWBs  : {total} (Unique: {len(ordered_groups)})")
        print(f"   Total Time  : {time_formatted} ({elapsed_time:.2f} seconds)")
        print(f"   Avg per AWB : {avg_speed:.2f}s")
        print(f"==================================================\n")

        await progress_callback(
            progress=100,
            current_action=f"Completed in {time_formatted}",
            log_message=summary_msg,
            log_level="success",
            skip_shipments_update=True
        )
        return "completed"
