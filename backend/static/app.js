// UI Controller and State Management for TrackShip

document.addEventListener('DOMContentLoaded', () => {
    // Initialise Lucide icons
    lucide.createIcons();
    
    // UI Elements
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const selectedFileContainer = document.getElementById('selected-file-container');
    const selectedFileName = document.getElementById('selected-file-name');
    const selectedFileSize = document.getElementById('selected-file-size');
    const removeFileBtn = document.getElementById('remove-file-btn');
    const startTrackingBtn = document.getElementById('start-tracking-btn');
    const progressPanel = document.getElementById('progress-panel');
    const progressBarFill = document.getElementById('progress-bar-fill');
    const progressText = document.getElementById('progress-text');
    const progressPercent = document.getElementById('progress-percent');
    const exportBtn = document.getElementById('export-btn');
    const clearAllBtn = document.getElementById('clear-all-btn');
    const stopResumeBtn = document.getElementById('stop-resume-btn');
    const searchInput = document.getElementById('search-input');
    const filterCourier = document.getElementById('filter-courier');
    const filterStatus = document.getElementById('filter-status');
    const tableBody = document.getElementById('table-body');
    
    // Download Images, Sync Selected & Sync Awaiting Elements
    const downloadImagesBtn = document.getElementById('download-images-btn');
    const syncSelectedBtn = document.getElementById('sync-selected-btn');
    const selectedCountSpan = document.getElementById('selected-count');
    const syncPendingBtn = document.getElementById('sync-pending-btn');
    const pendingCountSpan = document.getElementById('pending-count');
    const selectAllCheckbox = document.getElementById('select-all-checkbox');

    // + New Batch, Custom Calendar & Universal Search Elements
    const newBatchBtn = document.getElementById('new-batch-btn');
    const calTriggerBtn = document.getElementById('cal-trigger-btn');
    const calDisplayText = document.getElementById('cal-display-text');
    const customCalPopover = document.getElementById('custom-cal-popover');
    const calMonthLabel = document.getElementById('cal-month-label');
    const calPrevMonthBtn = document.getElementById('cal-prev-month');
    const calNextMonthBtn = document.getElementById('cal-next-month');
    const calDaysGrid = document.getElementById('cal-days-grid');
    const calFromLabel = document.getElementById('cal-from-label');
    const calToLabel = document.getElementById('cal-to-label');
    const calApplyBtn = document.getElementById('cal-apply-btn');
    const univSearchBtn = document.getElementById('universal-search-btn');
    const univModal = document.getElementById('universal-history-modal');
    const univAwbTitle = document.getElementById('univ-awb-title');
    const univCountSubtitle = document.getElementById('univ-count-subtitle');
    const univTableBody = document.getElementById('univ-table-body');
    const univModalClose = document.getElementById('univ-modal-close');

    // TiDB Quota & Usage Pill + Modal Elements
    const tidbQuotaPill = document.getElementById('tidb-quota-pill');
    const statTidbSpace = document.getElementById('stat-tidb-space');
    const statTidbWrites = document.getElementById('stat-tidb-writes');
    const tidbUsageModal = document.getElementById('tidb-usage-modal');
    const tidbModalClose = document.getElementById('tidb-modal-close');
    const tidbModalRefreshBtn = document.getElementById('tidb-modal-refresh-btn');
    const tidbClusterSubtitle = document.getElementById('tidb-cluster-subtitle');
    const tidbUsedLabel = document.getElementById('tidb-used-label');
    const tidbLeftLabel = document.getElementById('tidb-left-label');
    const tidbStorageBar = document.getElementById('tidb-storage-bar');
    const tidbTotalRows = document.getElementById('tidb-total-rows');
    const tidbBillCost = document.getElementById('tidb-bill-cost');
    const tidbRowsWritten = document.getElementById('tidb-rows-written');
    const tidbMbWritten = document.getElementById('tidb-mb-written');
    const tidbRowsRead = document.getElementById('tidb-rows-read');
    const tidbRowsDeleted = document.getElementById('tidb-rows-deleted');
    const tidbDbRequests = document.getElementById('tidb-db-requests');
    const tidbEstRu = document.getElementById('tidb-est-ru');

    // TiDB Date-Wise Delete Elements
    const tidbDeleteBtn = document.getElementById('tidb-delete-btn');
    const tidbDeleteModal = document.getElementById('tidb-delete-modal');
    const tidbDelModalClose = document.getElementById('tidb-del-modal-close');
    const delScopeSelect = document.getElementById('del-scope-select');
    const delCalPrevMonth = document.getElementById('del-cal-prev-month');
    const delCalNextMonth = document.getElementById('del-cal-next-month');
    const delCalMonthLabel = document.getElementById('del-cal-month-label');
    const delCalDaysGrid = document.getElementById('del-cal-days-grid');
    const delSelectedSummary = document.getElementById('del-selected-summary');
    const delFromLabel = document.getElementById('del-from-label');
    const delToLabel = document.getElementById('del-to-label');
    const delSubmitBtn = document.getElementById('del-submit-btn');
    const delModalFooter = document.getElementById('del-modal-footer');
    const delConfirmBox = document.getElementById('del-confirm-box');
    const delConfirmMsg = document.getElementById('del-confirm-msg');
    const delConfirmCancel = document.getElementById('del-confirm-cancel');
    const delConfirmYes = document.getElementById('del-confirm-yes');

    // Bulk Tracking Mode Toggle Elements
    const screenshotToggle = document.getElementById('screenshot-toggle');
    const modeToggleLabel = document.getElementById('mode-toggle-label');

    // Quick Track Mode Toggle Elements
    const quickScreenshotToggle = document.getElementById('quick-screenshot-toggle');
    const quickModeToggleLabel = document.getElementById('quick-mode-toggle-label');
    
    // Pagination Elements
    const prevPageBtn = document.getElementById('prev-page-btn');
    const nextPageBtn = document.getElementById('next-page-btn');
    const firstPageBtn = document.getElementById('first-page-btn');
    const lastPageBtn = document.getElementById('last-page-btn');
    const pagePillsEl = document.getElementById('page-pills');
    const gotoPageInput = document.getElementById('goto-page-input');
    const gotoPageBtn = document.getElementById('goto-page-btn');
    const rowsPerPageSelect = document.getElementById('rows-per-page-select');
    // Legacy refs kept as no-ops so nothing else breaks
    const currentPageNum = { textContent: '' };
    const totalPagesNum  = { textContent: '' };
    
    // Stats elements
    const statTotal = document.getElementById('stat-total');
    const statDelivered = document.getElementById('stat-delivered');
    const statTransit = document.getElementById('stat-transit');
    const statFailed = document.getElementById('stat-failed');
    const statApi = document.getElementById('stat-api');

    // Custom Sync All Completed Modal Elements
    const syncCompleteModal = document.getElementById('sync-complete-modal');
    const syncCompleteCloseX = document.getElementById('sync-complete-close-x');
    const syncCompleteDoneBtn = document.getElementById('sync-complete-done-btn');
    const modalExportExcelBtn = document.getElementById('modal-export-excel-btn');
    const modalStatTotal = document.getElementById('modal-stat-total');
    const modalStatDelivered = document.getElementById('modal-stat-delivered');
    const modalStatTransit = document.getElementById('modal-stat-transit');
    const modalStatFailed = document.getElementById('modal-stat-failed');
    const modalSyncTime = document.getElementById('modal-sync-time');
    const modalSyncHits = document.getElementById('modal-sync-hits');
    let syncStartTime = null;
    let syncInitialCompleted = 0;
    let pollTimer = null;
    let isPollingActive = false;

    // ETA Elements in Header Stats Bar (Pehle wali patti)
    const headerEtaGroup   = document.getElementById('header-eta-group');
    const headerEtaDivider = document.getElementById('header-eta-divider');
    const etaCount         = document.getElementById('eta-count');
    const etaTime          = document.getElementById('eta-time');
    const etaSpeed         = document.getElementById('eta-speed');

    // Timeline Modal Elements
    const timelineModal = document.getElementById('timeline-modal');
    const timelineModalCloseX = document.getElementById('timeline-modal-close-x');
    const timelineModalCloseBtn = document.getElementById('timeline-modal-close-btn');
    const timelineSubtitle = document.getElementById('timeline-subtitle');
    const timelineStatusBadge = document.getElementById('timeline-status-badge');
    const timelineLocation = document.getElementById('timeline-location');
    const timelineTime = document.getElementById('timeline-time');
    const timelineScreenshotBox = document.getElementById('timeline-screenshot-box');
    const timelineScreenshotLink = document.getElementById('timeline-screenshot-link');
    const timelineEventsList = document.getElementById('timeline-events-list');
    const resViewTimelineBtn = document.getElementById('res-view-timeline-btn');
    // Custom Alert Modal Elements & Handler
    const customAlertModal = document.getElementById('custom-alert-modal');
    const alertModalTitle = document.getElementById('alert-modal-title');
    const alertModalMessage = document.getElementById('alert-modal-message');
    const alertIconWrap = document.getElementById('alert-icon-wrap');
    const alertModalOkBtn = document.getElementById('alert-modal-ok-btn');

    function closeCustomAlert() {
        if (customAlertModal) customAlertModal.style.display = 'none';
    }

    if (alertModalOkBtn) alertModalOkBtn.addEventListener('click', closeCustomAlert);
    if (customAlertModal) {
        customAlertModal.addEventListener('click', (e) => {
            if (e.target === customAlertModal) closeCustomAlert();
        });
    }

    document.addEventListener('keydown', (e) => {
        if (customAlertModal && customAlertModal.style.display === 'flex') {
            if (e.key === 'Escape' || e.key === 'Enter') {
                e.preventDefault();
                closeCustomAlert();
            }
        }
    });

    function showAlert(message, type = 'warning', title = '') {
        if (!customAlertModal || !alertModalMessage) {
            console.warn('Alert:', message);
            return;
        }

        if (!title) {
            if (type === 'warning') title = 'Attention';
            else if (type === 'error') title = 'Error';
            else if (type === 'success') title = 'Success';
            else title = 'Information';
        }

        alertModalTitle.textContent = title;
        alertModalMessage.textContent = message;

        if (type === 'warning') {
            alertIconWrap.className = 'alert-icon-container alert-type-warning';
            alertIconWrap.innerHTML = '<i data-lucide="alert-circle"></i>';
        } else if (type === 'error') {
            alertIconWrap.className = 'alert-icon-container alert-type-error';
            alertIconWrap.innerHTML = '<i data-lucide="alert-octagon"></i>';
        } else if (type === 'success') {
            alertIconWrap.className = 'alert-icon-container alert-type-success';
            alertIconWrap.innerHTML = '<i data-lucide="check-circle-2"></i>';
        } else {
            alertIconWrap.className = 'alert-icon-container alert-type-info';
            alertIconWrap.innerHTML = '<i data-lucide="info"></i>';
        }

        if (window.lucide) window.lucide.createIcons();

        customAlertModal.style.display = 'flex';
        if (alertModalOkBtn) alertModalOkBtn.focus();
    }

    // Override native browser alert globally
    window.alert = (msg) => {
        const text = String(msg || '');
        let type = 'warning';
        let title = 'Attention';
        if (text.toLowerCase().includes('error') || text.toLowerCase().includes('failed') || text.toLowerCase().includes('unsupported')) {
            type = 'error';
            title = 'Error';
        } else if (text.toLowerCase().includes('success') || text.toLowerCase().includes('completed')) {
            type = 'success';
            title = 'Success';
        }
        showAlert(text, type, title);
    };

    let currentSingleResult = null;
    const AUTH_KEY = 'trackship_auth_user_v2';
    let currentUser = null;
    try {
        const rawAuth = localStorage.getItem(AUTH_KEY);
        if (rawAuth) currentUser = JSON.parse(rawAuth);
    } catch(e) {
        currentUser = null;
    }

    function getCurrentModule() {
        if (!currentUser) return 'sale';
        if (currentUser.role === 'admin') {
            return state.adminActiveModule || 'sale';
        }
        return currentUser.role; // 'sale' or 'return'
    }

    function getSessionKey() {
        const role = currentUser ? currentUser.role : 'guest';
        const mod = getCurrentModule();
        return `trackship_session_${role}_${mod}`;
    }

    // Application State
    let state = {
        isTracking: false,
        isPaused: false,
        isStopping: false,
        progress: 0,
        taskId: null,
        adminActiveModule: 'sale',
        captureScreenshot: false, // Bulk / Excel Tracking Mode (Default OFF / Fast Track)
        quickCaptureScreenshot: false, // Quick Single Track Mode (Default OFF / Fast Track)
        shipments: [], // Full list of shipments tracked
        filteredShipments: [], // Screen filtered list
        stats: { total: 0, delivered: 0, transit: 0, failed: 0, api_calls: 0 },
        currentPage: 1,
        rowsPerPage: 50,
        historyTotalCount: 0,
        historyFilteredCount: 0,
        historyTotalPages: 1,
        activeColumnFilters: {}, // Excel column filter tracking
        selectedAwbs: new Set(), // Set of selected tracking numbers
        activeSelectedAwbs: null, // Set of AWBs currently being tracked (null if tracking all)
        activeSyncMode: 'all', // 'all', 'selected', or 'awaiting'
        pausedTargetAwbs: null, // Original target AWBs to resume when paused
        pausedTargetTotal: 0,
        pausedSyncMode: 'all',
        runTotal: 0,
        runTargetAwbs: null,
        runDoneSet: new Set(),
        lastSyncedCount: 0, // Number of shipments targeted in last sync action
        isHistoryView: false,
        calTodayStr: '',
        calSelectedStart: '',
        calSelectedEnd: '',
        calDraftStart: '',
        calDraftEnd: '',
        calViewYear: new Date().getFullYear(),
        calViewMonth: new Date().getMonth(),
        calAvailableDates: new Map() // date -> row count
    };

    function updateDownloadImagesVisibility() {
        if (!downloadImagesBtn) return;
        const hasAnyScreenshots = (state.shipments || []).some(s => s.screenshot && s.screenshot !== '-');
        if (state.captureScreenshot || state.quickCaptureScreenshot || hasAnyScreenshots) {
            downloadImagesBtn.style.display = 'inline-flex';
        } else {
            downloadImagesBtn.style.display = 'none';
        }
    }

    function updateBulkModeToggleUI() {
        if (!modeToggleLabel || !screenshotToggle) return;
        screenshotToggle.checked = !!state.captureScreenshot;
        if (state.captureScreenshot) {
            modeToggleLabel.innerHTML = `<span class="image-mode-badge"><img src="/static/image_mode_icon.png?v=3.1.0" class="mode-badge-icon" alt="Image Mode"> Image Mode</span>`;
        } else {
            modeToggleLabel.innerHTML = `<span class="fast-badge"><img src="/static/fast_track_icon.png?v=3.1.0" class="mode-badge-icon" alt="Fast Track"> Fast Track</span>`;
        }
        updateDownloadImagesVisibility();
    }

    function updateQuickModeToggleUI() {
        if (!quickModeToggleLabel || !quickScreenshotToggle) return;
        quickScreenshotToggle.checked = !!state.quickCaptureScreenshot;
        if (state.quickCaptureScreenshot) {
            quickModeToggleLabel.innerHTML = `<span class="image-mode-badge"><img src="/static/image_mode_icon.png?v=3.1.0" class="mode-badge-icon" alt="Image Mode"> Image Mode</span>`;
        } else {
            quickModeToggleLabel.innerHTML = `<span class="fast-badge"><img src="/static/fast_track_icon.png?v=3.1.0" class="mode-badge-icon" alt="Fast Track"> Fast Track</span>`;
        }
        updateDownloadImagesVisibility();
    }

    function updateModeToggleUI() {
        updateBulkModeToggleUI();
        updateQuickModeToggleUI();
    }
    updateModeToggleUI();

    function isShipmentAwaitingScan(s) {
        if (!s) return false;
        const status = (s.status || '').toLowerCase().trim();
        const loc = (s.last_location || '').toLowerCase().trim();
        const lastSync = (s.last_sync || '').trim();

        if (status.includes('no awb') || status.includes('not implemented')) return false;
        if (!lastSync || lastSync === '-' || lastSync === '') return true;
        if (status === 'pending' || status === '' || status.includes('retry needed') || status === 'scrape error' || status === 'scrape failed') return true;
        if (loc === 'awaiting scan' || loc === 'pending scan') return true;
        return false;
    }

    function getUnsyncedOrAwaitingShipments() {
        return (state.shipments || []).filter(s => isShipmentAwaitingScan(s));
    }

    function updateStopResumeButtonUI() {
        if (!stopResumeBtn) return;
        if (state.isStopping) {
            stopResumeBtn.disabled = true;
            stopResumeBtn.className = 'btn btn-stop';
            stopResumeBtn.innerHTML = '<i data-lucide="square"></i> Stopping...';
        } else if (state.isTracking) {
            stopResumeBtn.disabled = false;
            stopResumeBtn.className = 'btn btn-stop';
            stopResumeBtn.innerHTML = '<i data-lucide="square"></i> Stop';
        } else if (state.isPaused && state.shipments && state.shipments.length > 0) {
            stopResumeBtn.disabled = false;
            stopResumeBtn.className = 'btn btn-resume';
            stopResumeBtn.innerHTML = '<i data-lucide="play"></i> Start';
        } else {
            stopResumeBtn.disabled = true;
            stopResumeBtn.className = 'btn btn-stop';
            stopResumeBtn.innerHTML = '<i data-lucide="square"></i> Stop';
        }
        lucide.createIcons({ root: stopResumeBtn });
    }

    function updateSelectionUI() {
        if (!state.selectedAwbs) state.selectedAwbs = new Set();
        const count = state.selectedAwbs.size;
        if (selectedCountSpan) selectedCountSpan.textContent = count;
        if (syncSelectedBtn) {
            syncSelectedBtn.disabled = (count === 0 || state.isTracking);
        }

        // Update Sync Awaiting button & count
        const awaitingList = getUnsyncedOrAwaitingShipments();
        if (pendingCountSpan) pendingCountSpan.textContent = awaitingList.length;
        if (syncPendingBtn) {
            syncPendingBtn.disabled = (awaitingList.length === 0 || state.isTracking || !state.shipments || state.shipments.length === 0);
        }

        if (startTrackingBtn) {
            startTrackingBtn.disabled = (!state.shipments || state.shipments.length === 0 || state.isTracking);
        }
        updateStopResumeButtonUI();

        // Update header select-all checkbox
        if (selectAllCheckbox) {
            const visibleAwbs = (state.filteredShipments || []).map(s => s.tracking_number);
            if (visibleAwbs.length === 0) {
                selectAllCheckbox.checked = false;
                selectAllCheckbox.indeterminate = false;
            } else {
                const selectedVisible = visibleAwbs.filter(awb => state.selectedAwbs.has(awb)).length;
                if (selectedVisible === visibleAwbs.length) {
                    selectAllCheckbox.checked = true;
                    selectAllCheckbox.indeterminate = false;
                } else if (selectedVisible > 0) {
                    selectAllCheckbox.checked = false;
                    selectAllCheckbox.indeterminate = true;
                } else {
                    selectAllCheckbox.checked = false;
                    selectAllCheckbox.indeterminate = false;
                }
            }
        }
    }

    if (screenshotToggle) {
        screenshotToggle.addEventListener('change', () => {
            state.captureScreenshot = screenshotToggle.checked;
            updateBulkModeToggleUI();
            saveSessionState();
        });
    }

    if (quickScreenshotToggle) {
        quickScreenshotToggle.addEventListener('change', () => {
            state.quickCaptureScreenshot = quickScreenshotToggle.checked;
            updateQuickModeToggleUI();
            saveSessionState();
        });
    }

    // --- Session Storage State Persistence ---
    let lastSessionSaveTime = 0;
    function saveSessionState(force = false) {
        const now = Date.now();
        if (!force && state.isTracking && (now - lastSessionSaveTime < 8000)) {
            return;
        }
        lastSessionSaveTime = now;
        try {
            const skipHeavyRows = state.isHistoryView && !state.isTracking && !state.isPaused;
            const payload = {
                taskId: state.taskId,
                shipments: skipHeavyRows ? [] : ((state.shipments && state.shipments.length <= 10000) ? state.shipments : []),
                stats: state.stats,
                isTracking: state.isTracking,
                isPaused: state.isPaused,
                isStopping: false,
                isHistoryView: !!state.isHistoryView,
                calSelectedStart: state.calSelectedStart || '',
                calSelectedEnd: state.calSelectedEnd || '',
                activeSyncMode: state.activeSyncMode,
                activeSelectedAwbs: state.activeSelectedAwbs ? Array.from(state.activeSelectedAwbs) : null,
                runTotal: state.runTotal,
                runTargetAwbs: state.runTargetAwbs ? Array.from(state.runTargetAwbs) : null,
                pausedTargetAwbs: state.pausedTargetAwbs,
                pausedTargetTotal: state.pausedTargetTotal,
                pausedSyncMode: state.pausedSyncMode,
                progress: state.progress || 0,
                progressText: progressText.textContent || '',
                captureScreenshot: state.captureScreenshot,
                quickCaptureScreenshot: state.quickCaptureScreenshot,
                currentPage: state.currentPage,
                activeColumnFilters: state.activeColumnFilters,
                fileSelected: selectedFileContainer.style.display !== 'none',
                fileName: selectedFileName.textContent,
                fileSize: selectedFileSize.textContent
            };
            sessionStorage.setItem(getSessionKey(), JSON.stringify(payload));
        } catch (e) {
            console.warn('Failed to save to sessionStorage:', e);
        }
    }

    async function syncTaskToBackendSilently() {
        if (!state.taskId || !state.shipments || state.shipments.length === 0) return;
        try {
            await fetch('/api/restore_task', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    task_id: state.taskId,
                    shipments: state.shipments,
                    module: getCurrentModule()
                })
            });
        } catch (e) {
            // Silently ignore if server is sleeping or waking up
        }
    }

    async function restoreSessionState() {
        try {
            const raw = sessionStorage.getItem(getSessionKey());
            if (raw) {
                const saved = JSON.parse(raw);
                const shouldRestoreLocal = saved && saved.shipments && saved.shipments.length > 0 &&
                    (saved.isTracking || saved.isPaused || (!saved.isHistoryView && saved.fileSelected));
                if (shouldRestoreLocal) {
                    state.taskId = saved.taskId || ('task_' + Date.now());
                    state.shipments = saved.shipments;
                    state.stats = saved.stats || { total: saved.shipments.length, delivered: 0, transit: 0, failed: 0, api_calls: 0 };
                    state.currentPage = saved.currentPage || 1;
                    state.activeColumnFilters = saved.activeColumnFilters || {};
                    state.isTracking = !!saved.isTracking;
                    state.isPaused = !!saved.isPaused && !state.isTracking;
                    state.isStopping = false;
                    state.pausedTargetAwbs = saved.pausedTargetAwbs || null;
                    state.pausedTargetTotal = saved.pausedTargetTotal || 0;
                    state.pausedSyncMode = saved.pausedSyncMode || 'all';
                    state.progress = saved.progress || 0;
                    state.captureScreenshot = false;
                    state.quickCaptureScreenshot = false;
                    state.activeSyncMode = saved.activeSyncMode || 'all';
                    state.activeSelectedAwbs = (saved.activeSelectedAwbs && saved.activeSelectedAwbs.length > 0)
                        ? new Set(saved.activeSelectedAwbs)
                        : null;
                    state.runTotal = saved.runTotal || 0;
                    state.runTargetAwbs = (saved.runTargetAwbs && saved.runTargetAwbs.length > 0)
                        ? new Set(saved.runTargetAwbs)
                        : null;
                    updateModeToggleUI();

                    if (saved.fileSelected && saved.fileName) {
                        selectedFileName.textContent = saved.fileName;
                        selectedFileSize.textContent = saved.fileSize || '';
                        dropZone.style.display = 'none';
                        selectedFileContainer.style.display = 'block';
                    }

                    startTrackingBtn.disabled = false;
                    exportBtn.disabled = false;
                    clearAllBtn.disabled = false;

                    updateStatsUI();
                    applyFilters(false);
                    updateSelectionUI();

                    const awaitingList = getUnsyncedOrAwaitingShipments();
                    if (state.isTracking) {
                        syncStartTime = Date.now();
                        syncInitialCompleted = state.shipments.filter(s => s.last_sync && s.last_sync !== '-' && s.last_sync !== '').length;
                        progressPanel.style.visibility = 'visible';
                progressPanel.classList.add('is-syncing');
                        progressBarFill.style.width = `${state.progress}%`;
                        progressPercent.textContent = `${state.progress}%`;
                        progressText.textContent = saved.progressText || 'Reconnecting tracking session...';
                        startTrackingBtn.disabled = true;
                        pollProgress();
                    } else if (state.isPaused) {
                        progressPanel.style.visibility = 'visible';
                progressPanel.classList.add('is-syncing');
                        progressBarFill.style.width = `${state.progress}%`;
                        progressPercent.textContent = `${state.progress}%`;
                        progressText.textContent = saved.progressText || 'Sync paused. Click Start to resume.';
                    } else if (awaitingList.length === 0 && state.shipments.length > 0) {
                        progressPanel.style.visibility = 'visible';
                        progressPanel.classList.remove('is-syncing');
                        progressBarFill.style.width = `100%`;
                        progressPercent.textContent = `100%`;
                        progressText.textContent = 'Sync All Completed!';
                    } else if (state.progress > 0) {
                        progressPanel.style.visibility = 'visible';
                        progressPanel.classList.remove('is-syncing');
                        progressBarFill.style.width = `${state.progress}%`;
                        progressPercent.textContent = `${state.progress}%`;
                        progressText.textContent = `${state.shipments.length - awaitingList.length}/${state.shipments.length} synced. ${awaitingList.length} awaiting scan.`;
                    }

                    // Background restore to backend in case Render woke up from sleep
                    syncTaskToBackendSilently();
                    return true;
                }
            }
        } catch (e) {
            console.warn('Failed to parse sessionStorage:', e);
        }
        return false;
    }

    // --- Drag and Drop File Handlers ---
    
    dropZone.addEventListener('click', (e) => {
        if (e.target.className !== 'browse-btn' && !e.target.closest('.browse-btn')) {
            // trigger file dialog
        }
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    // Drag and drop events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('drag-over'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('drag-over'), false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    removeFileBtn.addEventListener('click', () => {
        resetUploadSection();
    });

    function resetUploadSection() {
        fileInput.value = '';
        selectedFileContainer.style.display = 'none';
        dropZone.style.display = 'flex';
        startTrackingBtn.disabled = true;
        exportBtn.disabled = true;
        clearAllBtn.disabled = true;
        progressPanel.style.visibility = 'hidden';
        progressBarFill.style.width = '0%';
        progressPercent.textContent = '0%';
        progressText.textContent = 'Awaiting start...';
        if (typeof setEtaIdle === 'function') setEtaIdle();

        state.taskId = null;
        state.shipments = [];
        state.filteredShipments = [];
        if (state.selectedAwbs) state.selectedAwbs.clear();
        state.stats = { total: 0, delivered: 0, transit: 0, failed: 0, api_calls: state.stats.api_calls || 0 };
        state.currentPage = 1;
        state.historyTotalCount = 0;
        state.historyFilteredCount = 0;
        state.historyTotalPages = 1;
        state.activeColumnFilters = {};
        state.isTracking = false;
        state.isPaused = false;
        state.isStopping = false;
        state.pausedTargetAwbs = null;
        state.pausedTargetTotal = 0;
        state.pausedSyncMode = 'all';
        state.runTotal = 0;
        state.runTargetAwbs = null;
        state.runDoneSet = new Set();
        syncInitialCompleted = 0;
        state.progress = 0;
        state.isHistoryView = false;
        updateSelectionUI();
        if (pollTimer) {
            clearTimeout(pollTimer);
            pollTimer = null;
        }
        isPollingActive = false;

        sessionStorage.removeItem(getSessionKey());
        updateStatsUI();
        updateDownloadImagesVisibility();
        applyFilters();
    }

    async function handleFileSelect(file) {
        if (!file) return;

        const allowedExtensions = ['.csv', '.xlsx', '.xls'];
        const fileName = file.name;
        const fileExt = fileName.substring(fileName.lastIndexOf('.')).toLowerCase();

        if (!allowedExtensions.includes(fileExt)) {
            alert('Unsupported file format. Please upload a CSV or Excel file.');
            return;
        }

        // Show UI file info
        selectedFileName.textContent = fileName;
        selectedFileSize.textContent = formatBytes(file.size);
        dropZone.style.display = 'none';
        selectedFileContainer.style.display = 'block';

        // Clear previous records & immediately show multi-color loading
        if (state.selectedAwbs) state.selectedAwbs.clear();
        state.shipments = [];
        state.filteredShipments = [];
        startTrackingBtn.disabled = true;
        exportBtn.disabled = true;
        clearAllBtn.disabled = true;
        showTableLoading(
            'Uploading & Processing Sheet...',
            `Parsing "${fileName}" (${formatBytes(file.size)}). Validating tracking numbers & preparing directory...`
        );

        // Prepare FormData for server upload
        const formData = new FormData();
        formData.append('file', file);
        formData.append('module', getCurrentModule());

        try {
            const res = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || 'Upload failed');
            }

            const uploadData = await res.json();
            
            // Set App State
            state.taskId = uploadData.task_id;
            state.shipments = uploadData.shipments || [];
            state.isHistoryView = false;
            if (uploadData.stats) {
                state.stats = uploadData.stats;
            }
            if (state.calTodayStr) {
                state.calSelectedStart = state.calTodayStr;
                state.calSelectedEnd = state.calTodayStr;
                state.calDraftStart = state.calTodayStr;
                state.calDraftEnd = state.calTodayStr;
                if (typeof updateCalendarDisplayText === 'function') updateCalendarDisplayText();
                if (typeof renderCustomCalendar === 'function') renderCustomCalendar();
            }
            
            // Enable buttons
            startTrackingBtn.disabled = false;
            exportBtn.disabled = false;
            clearAllBtn.disabled = false;
            
            // Render rows in table
            applyFilters();
            recalculateStats();
            updateDownloadImagesVisibility();
            saveSessionState();
            
            // Check if any shipments have unassigned courier
            const unassignedList = (state.shipments || []).filter(s => s.courier === 'Unassigned' || !s.courier);
            if (unassignedList.length > 0) {
                showUnassignedCourierModal(unassignedList.length);
            } else if (uploadData.is_rtv_report) {
                showAlert(
                    `Dropship RTV sheet auto-detected! Loaded all ${state.shipments.length} shipments from ${uploadData.total_source_rows || state.shipments.length} rows.`,
                    'success',
                    'RTV Sheet Loaded'
                );
            }
            
        } catch (error) {
            alert(`Error uploading file: ${error.message}`);
            resetUploadSection();
        }
    }

    // "Sync All" button triggers bulk simulation run
    startTrackingBtn.addEventListener('click', async () => {
        if (!state.taskId && (!state.shipments || state.shipments.length === 0)) return;
        if (!state.taskId) {
            state.taskId = 'task_' + Date.now();
        }

        try {
            syncStartTime = Date.now();
            syncInitialCompleted = 0;
            startTrackingBtn.disabled = true;
            if (syncPendingBtn) syncPendingBtn.disabled = true;
            if (syncSelectedBtn) syncSelectedBtn.disabled = true;
            progressPanel.style.visibility = 'visible';
            progressPanel.classList.add('is-syncing');
            state.isTracking = true;
            state.isPaused = false;
            state.isStopping = false;
            state.activeSelectedAwbs = null;
            state.activeSyncMode = 'all';
            state.pausedTargetAwbs = null;
            state.pausedTargetTotal = (state.shipments || []).length;
            state.pausedSyncMode = 'all';
            state.runTotal = (state.shipments || []).length;
            state.runTargetAwbs = null;
            state.runDoneSet = new Set();
            state.lastSyncedCount = (state.shipments || []).length;
            state.progress = 0;
            progressBarFill.style.width = '0%';
            progressPercent.textContent = '0%';
            progressText.textContent = state.captureScreenshot ? 'Starting screenshot tracking...' : 'Starting fast tracking...';
            updateStopResumeButtonUI();
            updateETA(state.shipments);
            saveSessionState();
            renderCurrentPage();

            const startRes = await fetch('/api/track/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    task_id: state.taskId,
                    shipments: state.shipments,
                    capture_screenshot: !!state.captureScreenshot,
                    module: getCurrentModule()
                })
            });

            if (!startRes.ok) {
                const errData = await startRes.json().catch(() => ({}));
                throw new Error(errData.detail || 'Failed to start tracking engine');
            }

            pollProgress();

        } catch (error) {
            alert(`Error starting tracking: ${error.message}`);
            startTrackingBtn.disabled = false;
            state.isTracking = false;
            state.activeSelectedAwbs = null;
            state.activeSyncMode = 'all';
            updateSelectionUI();
            saveSessionState();
        }
    });

    // "Sync Awaiting" button triggers tracking ONLY for shipments awaiting scan or pending
    if (syncPendingBtn) {
        syncPendingBtn.addEventListener('click', async () => {
            const awaitingList = getUnsyncedOrAwaitingShipments();
            if (awaitingList.length === 0) {
                alert('All shipments have already been scanned and synced!');
                return;
            }
            if (state.isTracking) return;

            const targetAwbs = awaitingList.map(s => String(s.tracking_number).trim()).filter(Boolean);
            if (!state.taskId) {
                state.taskId = 'task_' + Date.now();
            }

            try {
                syncStartTime = Date.now();
                syncInitialCompleted = 0;
                state.isTracking = true;
                state.isPaused = false;
                state.isStopping = false;
                state.activeSelectedAwbs = new Set(targetAwbs);
                state.activeSyncMode = 'awaiting';
                state.pausedTargetAwbs = targetAwbs;
                state.pausedTargetTotal = awaitingList.length;
                state.pausedSyncMode = 'awaiting';
                state.runTotal = awaitingList.length;
                state.runTargetAwbs = new Set(targetAwbs);
                state.runDoneSet = new Set();
                state.lastSyncedCount = awaitingList.length;

                syncPendingBtn.disabled = true;
                if (syncSelectedBtn) syncSelectedBtn.disabled = true;
                startTrackingBtn.disabled = true;
                updateStopResumeButtonUI();
                updateETA(state.shipments);
                progressPanel.style.visibility = 'visible';
                progressPanel.classList.add('is-syncing');
                state.progress = 0;
                progressBarFill.style.width = '0%';
                progressPercent.textContent = '0%';
                progressText.textContent = `Starting sync for ${awaitingList.length} awaiting scan shipments...`;
                saveSessionState();
                renderCurrentPage();

                const startRes = await fetch('/api/track/start', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        task_id: state.taskId,
                        shipments: state.shipments,
                        capture_screenshot: !!state.captureScreenshot,
                        selected_tracking_numbers: targetAwbs,
                        module: getCurrentModule()
                    })
                });

                if (!startRes.ok) {
                    const errData = await startRes.json().catch(() => ({}));
                    throw new Error(errData.detail || 'Failed to start sync for awaiting shipments');
                }

                pollProgress();

            } catch (error) {
                alert(`Error syncing awaiting shipments: ${error.message}`);
                syncPendingBtn.disabled = false;
                startTrackingBtn.disabled = false;
                state.isTracking = false;
                state.activeSelectedAwbs = null;
                state.activeSyncMode = 'all';
                updateSelectionUI();
                saveSessionState();
            }
        });
    }

    // "Sync Selected" button triggers tracking ONLY for selected shipments
    if (syncSelectedBtn) {
        syncSelectedBtn.addEventListener('click', async () => {
            // Collect selected AWBs from state AND directly from checked DOM checkboxes to prevent desync
            const domSelected = Array.from(document.querySelectorAll('.row-select-checkbox:checked'))
                .map(cb => cb.getAttribute('data-awb'))
                .filter(Boolean);
            
            const stateSelected = state.selectedAwbs ? Array.from(state.selectedAwbs) : [];
            const combinedSet = new Set([...stateSelected, ...domSelected].map(x => String(x).trim()).filter(Boolean));
            const selectedList = Array.from(combinedSet);

            if (selectedList.length === 0) {
                alert('Please select at least one shipment checkbox to sync.');
                return;
            }
            if (state.isTracking) return;

            if (!state.taskId) {
                state.taskId = 'task_' + Date.now();
            }

            try {
                syncStartTime = Date.now();
                syncInitialCompleted = 0;
                state.isTracking = true;
                state.isPaused = false;
                state.isStopping = false;
                state.activeSelectedAwbs = new Set(selectedList);
                state.activeSyncMode = 'selected';
                state.pausedTargetAwbs = selectedList;
                state.pausedTargetTotal = selectedList.length;
                state.pausedSyncMode = 'selected';
                state.runTotal = selectedList.length;
                state.runTargetAwbs = new Set(selectedList);
                state.runDoneSet = new Set();
                state.lastSyncedCount = selectedList.length;

                syncSelectedBtn.disabled = true;
                if (syncPendingBtn) syncPendingBtn.disabled = true;
                startTrackingBtn.disabled = true;
                updateStopResumeButtonUI();
                updateETA(state.shipments);
                progressPanel.style.visibility = 'visible';
                progressPanel.classList.add('is-syncing');
                state.progress = 0;
                progressBarFill.style.width = '0%';
                progressPercent.textContent = '0%';
                progressText.textContent = `Starting sync for ${selectedList.length} selected shipments...`;
                saveSessionState();
                renderCurrentPage();

                const startRes = await fetch('/api/track/start', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        task_id: state.taskId,
                        shipments: state.shipments,
                        capture_screenshot: !!state.captureScreenshot,
                        selected_tracking_numbers: selectedList,
                        module: getCurrentModule()
                    })
                });

                if (!startRes.ok) {
                    const errData = await startRes.json().catch(() => ({}));
                    throw new Error(errData.detail || 'Failed to start tracking selected shipments');
                }

                pollProgress();

            } catch (error) {
                alert(`Error starting selective tracking: ${error.message}`);
                syncSelectedBtn.disabled = false;
                startTrackingBtn.disabled = false;
                state.isTracking = false;
                state.activeSelectedAwbs = null;
                state.activeSyncMode = 'all';
                updateSelectionUI();
                saveSessionState();
            }
        });
    }

    // "Stop / Start" button pauses cleanly after active syncs and resumes from exact remaining rows
    if (stopResumeBtn) {
        stopResumeBtn.addEventListener('click', async () => {
            if (!state.taskId && (!state.shipments || state.shipments.length === 0)) return;

            if (state.isTracking && !state.isStopping) {
                try {
                    state.isStopping = true;
                    progressText.textContent = 'Stopping sync...';
                    updateStopResumeButtonUI();
                    await fetch('/api/track/stop', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ task_id: state.taskId })
                    });
                    if (pollTimer) {
                        clearTimeout(pollTimer);
                        pollTimer = null;
                    }
                    isPollingActive = false;
                    state.isTracking = false;
                    state.isStopping = false;
                    state.isPaused = true;
                    updateStopResumeButtonUI();
                    setEtaIdle();
                    progressText.textContent = 'Sync Paused. Click Start to resume.';
                    saveSessionState(true);
                } catch (err) {
                    state.isStopping = false;
                    updateStopResumeButtonUI();
                    alert(`Error stopping sync: ${err.message}`);
                }
                return;
            }

            if (state.isPaused && !state.isTracking) {
                const targetSet = (state.pausedTargetAwbs && state.pausedTargetAwbs.length > 0)
                    ? new Set(state.pausedTargetAwbs.map(x => String(x).trim()))
                    : null;

                const remainingList = (state.shipments || []).filter(s => {
                    if (!s) return false;
                    const awb = String(s.tracking_number || '').trim();
                    if (targetSet && !targetSet.has(awb)) return false;
                    const st = (s.status || '').toLowerCase().trim();
                    const ls = (s.last_sync || '').trim();
                    return (!ls || ls === '-' || ls === '' || st === 'pending');
                });

                const remainingAwbs = Array.from(new Set(remainingList.map(s => String(s.tracking_number).trim()).filter(Boolean)));
                if (remainingAwbs.length === 0) {
                    state.isPaused = false;
                    progressBarFill.style.width = '100%';
                    progressPercent.textContent = '100%';
                    progressText.textContent = 'Sync Completed!';
                    updateSelectionUI();
                    saveSessionState(true);
                    return;
                }

                try {
                    syncStartTime = Date.now();
                    const grandTotal = state.pausedTargetTotal || (state.shipments || []).length;
                    const completedOffset = Math.max(0, grandTotal - remainingList.length);
                    syncInitialCompleted = completedOffset;

                    const remainingSet = new Set(remainingAwbs);
                    const preDoneAwbs = new Set();
                    (state.shipments || []).forEach(s => {
                        const awb = String(s.tracking_number || '').trim();
                        if (targetSet && !targetSet.has(awb)) return;
                        if (!remainingSet.has(awb)) preDoneAwbs.add(awb);
                    });

                    state.isTracking = true;
                    state.isPaused = false;
                    state.isStopping = false;
                    state.activeSyncMode = state.pausedSyncMode || 'all';
                    state.activeSelectedAwbs = remainingSet;
                    state.runTotal = grandTotal;
                    state.runTargetAwbs = targetSet;
                    state.runDoneSet = preDoneAwbs;
                    state.lastSyncedCount = grandTotal;

                    startTrackingBtn.disabled = true;
                    if (syncPendingBtn) syncPendingBtn.disabled = true;
                    if (syncSelectedBtn) syncSelectedBtn.disabled = true;
                    updateStopResumeButtonUI();
                    updateETA(state.shipments);
                    progressPanel.style.visibility = 'visible';
                progressPanel.classList.add('is-syncing');
                    progressText.textContent = `Resuming sync for ${remainingAwbs.length} remaining shipments...`;
                    saveSessionState(true);
                    renderCurrentPage();

                    const startRes = await fetch('/api/track/start', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            task_id: state.taskId,
                            shipments: state.shipments,
                            capture_screenshot: !!state.captureScreenshot,
                            selected_tracking_numbers: remainingAwbs,
                            is_resume: true,
                            completed_offset: completedOffset,
                            grand_total: grandTotal,
                            module: getCurrentModule()
                        })
                    });

                    if (!startRes.ok) {
                        const errData = await startRes.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Failed to resume tracking');
                    }

                    pollProgress();
                } catch (err) {
                    alert(`Error resuming tracking: ${err.message}`);
                    state.isTracking = false;
                    state.isPaused = true;
                    state.isStopping = false;
                    updateSelectionUI();
                    saveSessionState(true);
                }
            }
        });
    }

    // "Download Images" button triggers ZIP download of screenshots
    if (downloadImagesBtn) {
        downloadImagesBtn.addEventListener('click', async () => {
            try {
                let targetAwbs = [];
                if (state.selectedAwbs && state.selectedAwbs.size > 0) {
                    targetAwbs = Array.from(state.selectedAwbs);
                } else {
                    targetAwbs = (state.shipments || [])
                        .filter(s => s.screenshot && s.screenshot !== '-')
                        .map(s => s.tracking_number);
                }

                if (targetAwbs.length === 0) {
                    alert('No screenshots found to download. Please sync shipments in Image Mode first!');
                    return;
                }

                const originalBtnHtml = downloadImagesBtn.innerHTML;
                downloadImagesBtn.disabled = true;
                downloadImagesBtn.innerHTML = `<span class="duo-spinner btn-duo-spinner"></span> Preparing ZIP...`;

                const res = await fetch('/api/download-screenshots', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        task_id: state.taskId || '',
                        tracking_numbers: targetAwbs
                    })
                });

                if (!res.ok) {
                    const err = await res.json().catch(() => ({}));
                    throw new Error(err.detail || 'Failed to download screenshots');
                }

                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                const now = new Date();
                const dateStr = now.toISOString().slice(0, 10);
                a.download = `screenshots_${dateStr}.zip`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);

                downloadImagesBtn.disabled = false;
                downloadImagesBtn.innerHTML = originalBtnHtml;
                lucide.createIcons();
            } catch (err) {
                alert(`Error downloading screenshots: ${err.message}`);
                downloadImagesBtn.disabled = false;
                downloadImagesBtn.innerHTML = `<i data-lucide="download"></i> Download Images`;
                lucide.createIcons();
            }
        });
    }

    // Master Header Select All Checkbox Handler
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', () => {
            if (!state.selectedAwbs) state.selectedAwbs = new Set();
            const visibleShipments = state.filteredShipments || [];
            if (selectAllCheckbox.checked) {
                visibleShipments.forEach(s => state.selectedAwbs.add(s.tracking_number));
            } else {
                visibleShipments.forEach(s => state.selectedAwbs.delete(s.tracking_number));
            }
            document.querySelectorAll('.row-select-checkbox').forEach(cb => {
                const awb = cb.getAttribute('data-awb');
                cb.checked = state.selectedAwbs.has(awb);
            });
            updateSelectionUI();
        });
    }

    // Custom Delete Modal Elements
    const deleteModal = document.getElementById('delete-modal');
    const modalCancelBtn = document.getElementById('modal-cancel-btn');
    const modalConfirmBtn = document.getElementById('modal-confirm-btn');

    clearAllBtn.addEventListener('click', () => {
        deleteModal.style.display = 'flex';
    });

    modalCancelBtn.addEventListener('click', () => {
        deleteModal.style.display = 'none';
    });

    // Close modal if user clicks outside the modal card
    deleteModal.addEventListener('click', (e) => {
        if (e.target === deleteModal) {
            deleteModal.style.display = 'none';
        }
    });

    modalConfirmBtn.addEventListener('click', async () => {
        try {
            await fetch(`/api/clear?module=${getCurrentModule()}`, { method: 'DELETE' });
        } catch (e) {
            console.error('Failed to clear server data:', e);
        }
        deleteModal.style.display = 'none';
        resetUploadSection();
    });

    // ── ETA helper ────────────────────────────────────────────────────────
    function formatDuration(seconds) {
        if (!isFinite(seconds) || seconds < 0) return '—';
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = Math.floor(seconds % 60);
        if (h > 0) return `${h}h ${m}m`;
        if (m > 0) return `${m}m ${s}s`;
        return `${s}s`;
    }

    function setEtaIdle() {
        if (headerEtaGroup) {
            headerEtaGroup.style.display = 'flex';
            headerEtaGroup.classList.remove('is-syncing');
        }
        if (progressPanel) {
            progressPanel.classList.remove('is-syncing');
        }
        if (headerEtaDivider) headerEtaDivider.style.display = 'none';
        if (etaCount) etaCount.textContent = '0';
        if (etaTime) etaTime.textContent = '0s';
        if (etaSpeed) etaSpeed.textContent = '0';
    }

    function updateETA(shipments) {
        if (!state.isTracking || !syncStartTime) {
            setEtaIdle();
            return;
        }

        const total = state.runTotal > 0 ? state.runTotal : shipments.length;
        if (total === 0) {
            setEtaIdle();
            return;
        }

        let completed = 0;
        if (state.runDoneSet && (state.runTotal > 0 || state.runTargetAwbs)) {
            for (let i = 0; i < shipments.length; i++) {
                const awb = String(shipments[i].tracking_number || '').trim();
                if (state.runTargetAwbs && !state.runTargetAwbs.has(awb)) continue;
                if (state.runDoneSet.has(awb)) completed++;
            }
            completed = Math.min(total, completed);
        } else {
            completed = shipments.filter(s => s.last_sync && s.last_sync !== '-' && s.last_sync !== '').length;
        }

        if (headerEtaGroup) {
            headerEtaGroup.style.display = 'flex';
            headerEtaGroup.classList.add('is-syncing');
        }
        if (progressPanel) {
            progressPanel.classList.add('is-syncing');
        }
        if (headerEtaDivider) headerEtaDivider.style.display = 'block';

        const elapsedSec = (Date.now() - syncStartTime) / 1000;
        const sessionCompleted = Math.max(0, completed - syncInitialCompleted);
        const avgPerItem = sessionCompleted >= 3 ? elapsedSec / sessionCompleted : null;
        const remaining  = Math.max(0, total - completed);
        const etaSec     = avgPerItem ? avgPerItem * remaining : null;

        // Count display (Clean number format, no emojis)
        if (etaCount) {
            etaCount.textContent = `${completed} / ${total}`;
        }

        // Time display (Clean text, no emojis)
        if (etaTime) {
            if (sessionCompleted < 3) {
                etaTime.textContent = 'Calculating...';
            } else if (etaSec !== null) {
                etaTime.textContent = formatDuration(etaSec);
            } else {
                etaTime.textContent = '—';
            }
        }

        // Speed display (Clean text, no emojis)
        if (etaSpeed) {
            if (avgPerItem !== null && sessionCompleted >= 3) {
                etaSpeed.textContent = `${avgPerItem.toFixed(1)}s/item`;
            } else {
                etaSpeed.textContent = '—';
            }
        }
    }

    async function pollProgress() {
        if (!state.isTracking || isPollingActive) return;
        isPollingActive = true;
        if (pollTimer) {
            clearTimeout(pollTimer);
            pollTimer = null;
        }

        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 9000);

            const res = await fetch(`/api/track/progress?task_id=${state.taskId}&delta=true`, {
                signal: controller.signal
            });
            clearTimeout(timeoutId);

            if (!res.ok) {
                if (res.status === 404) {
                    // Task lost during server sleep/restart: auto-resume preserving selected AWBs if any
                    console.log('Task missing in DB on poll, auto-recovering tracking session...');
                    const recoverSelected = state.activeSelectedAwbs ? Array.from(state.activeSelectedAwbs) : null;
                    await fetch('/api/track/start', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            task_id: state.taskId,
                            shipments: state.shipments,
                            capture_screenshot: !!state.captureScreenshot,
                            selected_tracking_numbers: recoverSelected,
                            module: getCurrentModule()
                        })
                    });
                    if (state.isTracking) {
                        pollTimer = setTimeout(pollProgress, 2000);
                    }
                    return;
                }
                throw new Error('Progress fetch failed');
            }

            const data = await res.json();
            
            // Handle updates: delta update (bytes) or full update
            if (data.is_delta && data.updates && data.updates.length > 0) {
                updateTableDelta(data.updates);
            } else if (!data.is_delta && data.shipments && data.shipments.length > 0) {
                state.shipments = data.shipments;
                updateTableInPlace(state.shipments);
            }
            
            const progress = data.progress;
            state.progress = progress;
            if (data.stats) {
                state.stats = data.stats;
            }
            
            // Update progress elements
            progressBarFill.style.width = `${progress}%`;
            progressPercent.textContent = `${progress}%`;
            
            // Show latest log message as status text if any logs exist
            if (data.logs && data.logs.length > 0) {
                progressText.textContent = data.logs[data.logs.length - 1].message;
            } else {
                progressText.textContent = data.current_action || 'Processing...';
            }

            updateStatsUI();
            updateSelectionUI();
            updateETA(state.shipments);   // ← ETA update
            saveSessionState(false);

            if (data.status === 'completed') {
                state.isTracking = false;
                state.isPaused = false;
                state.isStopping = false;
                state.pausedTargetAwbs = null;
                state.pausedTargetTotal = 0;
                state.runTotal = 0;
                state.runTargetAwbs = null;
                state.runDoneSet = new Set();
                if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
                progressBarFill.style.width = '100%';
                progressPercent.textContent = '100%';
                progressText.textContent = 'Sync Completed!';
                startTrackingBtn.disabled = false;
                setEtaIdle();
                syncStartTime = null;
                if (state.selectedAwbs) state.selectedAwbs.clear();
                applyFilters(false);
                recalculateStats();
                updateSelectionUI();
                saveSessionState(true);
                if (typeof loadCalendarDates === 'function') {
                    loadCalendarDates(true);
                }
                if (typeof loadTidbQuotaStats === 'function') {
                    loadTidbQuotaStats(false);
                }
                setTimeout(() => {
                    showSyncCompletedModal();
                    state.activeSelectedAwbs = null;
                    state.activeSyncMode = 'all';
                }, 350);
            } else if (data.status === 'paused') {
                state.isTracking = false;
                state.isStopping = false;
                state.isPaused = true;
                if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
                state.activeSelectedAwbs = null;
                progressText.textContent = data.current_action || 'Sync paused. Click Start to resume.';
                startTrackingBtn.disabled = false;
                setEtaIdle();
                syncStartTime = null;
                applyFilters(false);
                recalculateStats();
                updateSelectionUI();
                saveSessionState(true);
            } else if (data.status === 'failed') {
                state.isTracking = false;
                state.isPaused = false;
                state.isStopping = false;
                if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
                state.activeSelectedAwbs = null;
                state.activeSyncMode = 'all';
                progressText.textContent = 'Sync Failed.';
                startTrackingBtn.disabled = false;
                setEtaIdle();
                syncStartTime = null;
                applyFilters(false);
                updateSelectionUI();
                saveSessionState(true);
            } else if (data.status === 'idle') {
                // Task is idle (e.g. restored from session or paused)
                state.isTracking = false;
                state.isPaused = false;
                state.isStopping = false;
                if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
                state.activeSelectedAwbs = null;
                state.activeSyncMode = 'all';
                startTrackingBtn.disabled = false;
                setEtaIdle();
                syncStartTime = null;
                updateSelectionUI();
                saveSessionState(true);
            } else {
                // Ultra-efficient polling: 3s when tab is active, 6s when tab is in background
                const nextPollMs = (typeof document !== 'undefined' && document.hidden) ? 6000 : 3000;
                pollTimer = setTimeout(pollProgress, nextPollMs);
            }

        } catch (error) {
            console.error('Polling error:', error);
            if (state.isTracking) {
                pollTimer = setTimeout(pollProgress, 3500);
            }
        } finally {
            isPollingActive = false;
        }
    }

    // Refresh immediately when returning to tab, without spawning duplicate pollers
    if (typeof document !== 'undefined') {
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden && state.isTracking && !isPollingActive) {
                if (pollTimer) clearTimeout(pollTimer);
                pollProgress();
            }
        });
    }

    // --- Custom Sync All Completed Modal Functions ---
    function formatElapsedTime(ms) {
        if (!ms || ms <= 0) return 'Few seconds';
        const seconds = Math.round(ms / 1000);
        if (seconds < 60) return `${seconds}s`;
        const mins = Math.floor(seconds / 60);
        const remSecs = seconds % 60;
        return `${mins}m ${remSecs}s`;
    }

    function showSyncCompletedModal() {
        if (!syncCompleteModal) return;

        recalculateStats();

        const modalTitle = document.querySelector('.sync-complete-title');
        const modalSubtitle = document.querySelector('.sync-complete-subtitle');

        let totalSynced = state.shipments.length;
        if (state.activeSyncMode === 'selected' && state.lastSyncedCount) {
            totalSynced = state.lastSyncedCount;
            if (modalTitle) modalTitle.textContent = 'Selected Sync Completed!';
            if (modalSubtitle) modalSubtitle.textContent = `Real-time tracking data for ${totalSynced} selected shipment(s) has been successfully updated.`;
        } else if (state.activeSyncMode === 'awaiting' && state.lastSyncedCount) {
            totalSynced = state.lastSyncedCount;
            if (modalTitle) modalTitle.textContent = 'Awaiting Sync Completed!';
            if (modalSubtitle) modalSubtitle.textContent = `Real-time tracking data for ${totalSynced} awaiting scan shipment(s) has been successfully updated.`;
        } else {
            if (modalTitle) modalTitle.textContent = 'Sync All Completed!';
            if (modalSubtitle) modalSubtitle.textContent = 'Real-time tracking data for all shipments has been successfully synced.';
        }

        if (modalStatTotal) modalStatTotal.textContent = totalSynced;
        if (modalStatDelivered) modalStatDelivered.textContent = state.stats.delivered || 0;
        if (modalStatTransit) modalStatTransit.textContent = state.stats.transit || 0;
        if (modalStatFailed) modalStatFailed.textContent = state.stats.failed || 0;

        const elapsed = syncStartTime ? (Date.now() - syncStartTime) : 0;
        if (modalSyncTime) modalSyncTime.textContent = `Time: ${formatElapsedTime(elapsed)}`;
        if (modalSyncHits) modalSyncHits.textContent = `API Hits: ${state.stats.api_calls || totalSynced}`;

        syncCompleteModal.style.display = 'flex';
        lucide.createIcons();
    }

    function closeSyncCompletedModal() {
        if (syncCompleteModal) {
            syncCompleteModal.style.display = 'none';
        }
    }

    if (syncCompleteCloseX) syncCompleteCloseX.addEventListener('click', closeSyncCompletedModal);
    if (syncCompleteDoneBtn) syncCompleteDoneBtn.addEventListener('click', closeSyncCompletedModal);
    if (syncCompleteModal) {
        syncCompleteModal.addEventListener('click', (e) => {
            if (e.target === syncCompleteModal) {
                closeSyncCompletedModal();
            }
        });
    }
    if (modalExportExcelBtn) {
        modalExportExcelBtn.addEventListener('click', () => {
            closeSyncCompletedModal();
            exportBtn.click();
        });
    }

    // Global Escape key handler to close any active modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeSyncCompletedModal();
            const resModal = document.getElementById('result-modal');
            if (resModal) resModal.style.display = 'none';
            if (deleteModal) deleteModal.style.display = 'none';
        }
    });

    // Individual Row Sync Handler
    async function syncSingleShipment(trackingNumber, courier, syncButton) {
        if (!state.taskId && state.shipments.length === 0) return;
        if (!state.taskId) state.taskId = 'task_' + Date.now();
        
        syncButton.innerHTML = `<span class="duo-spinner table-duo-spinner"></span>`;
        syncButton.disabled = true;

        const currentItem = state.shipments.find(s => s.tracking_number === trackingNumber);

        const reqPayload = {
            task_id: state.taskId,
            tracking_number: trackingNumber,
            courier: courier,
            channel: currentItem ? currentItem.channel : '',
            seller_name: currentItem ? currentItem.seller_name : '',
            return_date: currentItem ? currentItem.return_date : '',
            return_id: currentItem ? currentItem.return_id : '',
            mp_date: currentItem ? currentItem.mp_date : '',
            days_left: currentItem ? currentItem.days_left : '',
            invoice_no: currentItem ? currentItem.invoice_no : '',
            order_id: currentItem ? currentItem.order_id : '',
            item_sku: currentItem ? currentItem.item_sku : '',
            amt: currentItem ? currentItem.amt : '',
            platform_status: currentItem ? currentItem.platform_status : '',
            batch_id: (currentItem && currentItem.batch_id) ? currentItem.batch_id : (state.taskId || ''),
            module: getCurrentModule(),
            capture_screenshot: !!state.captureScreenshot
        };
        console.log(`%c[AWB REQUEST SYNC] >>> ${courier} | ${trackingNumber}`, 'color: #2563eb; font-weight: bold; font-size: 12px;', reqPayload);

        try {
            const res = await fetch('/api/track/sync_single', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(reqPayload)
            });

            if (!res.ok) {
                const errData = await res.json();
                console.error(`%c[AWB SYNC ERROR] <<< ${courier} | ${trackingNumber}`, 'color: #ef4444; font-weight: bold;', errData);
                throw new Error(errData.detail || 'Sync failed');
            }

            const data = await res.json();
            console.log(`%c[AWB RESPONSE SYNC] <<< ${courier} | ${trackingNumber}`, 'color: #16a34a; font-weight: bold; font-size: 12px;', data);

            // Update today's API hits count
            if (data.api_calls !== undefined) {
                state.stats.api_calls = data.api_calls;
            }

            // Update local state record
            const idx = state.shipments.findIndex(s => s.tracking_number === trackingNumber);
            if (idx !== -1) {
                if (data.status) state.shipments[idx].status = data.status;
                if (data.last_location) state.shipments[idx].last_location = data.last_location;
                if (data.timestamp) state.shipments[idx].timestamp = data.timestamp;
                if (data.last_sync) state.shipments[idx].last_sync = data.last_sync || "-";
                if (data.screenshot && data.screenshot !== '-') {
                    state.shipments[idx].screenshot = data.screenshot;
                }
            }

            // Render and update stats & download button
            applyFilters(false);
            recalculateStats();
            updateDownloadImagesVisibility();
            saveSessionState();

        } catch (error) {
            showAlert(`Error syncing AWB ${trackingNumber}: ${error.message}`, 'error', 'Sync Failed');
        } finally {
            syncButton.innerHTML = `<i data-lucide="refresh-cw"></i>`;
            lucide.createIcons();
            syncButton.disabled = false;
        }
    }

    // Individual Row Screenshot Capture Handler (Camera Button)
    async function captureSingleScreenshot(trackingNumber, courier, cameraButton) {
        if (!state.taskId && state.shipments.length === 0) return;
        if (!state.taskId) state.taskId = 'task_' + Date.now();
        
        // Show Option 3 dual-tone arc spinner on camera button
        cameraButton.innerHTML = `<span class="duo-spinner table-duo-spinner"></span>`;
        cameraButton.disabled = true;

        const currentItem = state.shipments.find(s => s.tracking_number === trackingNumber);

        const reqPayload = {
            task_id: state.taskId,
            tracking_number: trackingNumber,
            courier: courier,
            channel: currentItem ? currentItem.channel : '',
            seller_name: currentItem ? currentItem.seller_name : '',
            return_date: currentItem ? currentItem.return_date : '',
            return_id: currentItem ? currentItem.return_id : '',
            mp_date: currentItem ? currentItem.mp_date : '',
            days_left: currentItem ? currentItem.days_left : '',
            invoice_no: currentItem ? currentItem.invoice_no : '',
            order_id: currentItem ? currentItem.order_id : '',
            item_sku: currentItem ? currentItem.item_sku : '',
            amt: currentItem ? currentItem.amt : '',
            platform_status: currentItem ? currentItem.platform_status : '',
            batch_id: (currentItem && currentItem.batch_id) ? currentItem.batch_id : (state.taskId || ''),
            module: getCurrentModule(),
            capture_screenshot: true // ALWAYS capture official screenshot
        };
        console.log(`%c[CAMERA SCREENSHOT CAPTURE] >>> ${courier} | ${trackingNumber}`, 'color: #2563eb; font-weight: bold; font-size: 12px;', reqPayload);

        try {
            const res = await fetch('/api/track/sync_single', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(reqPayload)
            });

            if (!res.ok) {
                const errData = await res.json();
                console.error(`%c[CAMERA CAPTURE ERROR] <<< ${courier} | ${trackingNumber}`, 'color: #ef4444; font-weight: bold;', errData);
                throw new Error(errData.detail || 'Screenshot capture failed');
            }

            const data = await res.json();
            console.log(`%c[CAMERA CAPTURE SUCCESS] <<< ${courier} | ${trackingNumber}`, 'color: #16a34a; font-weight: bold; font-size: 12px;', data);

            // Update today's API hits count
            if (data.api_calls !== undefined) {
                state.stats.api_calls = data.api_calls;
            }

            // Update local state record
            const idx = state.shipments.findIndex(s => s.tracking_number === trackingNumber);
            if (idx !== -1) {
                if (data.status) state.shipments[idx].status = data.status;
                if (data.last_location) state.shipments[idx].last_location = data.last_location;
                if (data.timestamp) state.shipments[idx].timestamp = data.timestamp;
                if (data.last_sync) state.shipments[idx].last_sync = data.last_sync || "-";
                if (data.screenshot && data.screenshot !== '-') {
                    state.shipments[idx].screenshot = data.screenshot;
                }
            }

            // Re-render and update stats & download button
            applyFilters(false);
            recalculateStats();
            updateDownloadImagesVisibility();
            saveSessionState();

        } catch (error) {
            showAlert(`Error capturing screenshot for AWB ${trackingNumber}: ${error.message}`, 'error', 'Screenshot Failed');
            cameraButton.innerHTML = `<img src="/static/camera_capture_icon.png?v=3.4.0" alt="Capture Screenshot">`;
            cameraButton.disabled = false;
        }
    }

    // Direct Excel export (streaming from TiDB in history view, or direct from memory in upload tracking)
    exportBtn.addEventListener('click', async () => {
        if (!state.shipments || state.shipments.length === 0) return;

        const originalBtnHtml = exportBtn.innerHTML;
        exportBtn.innerHTML = `<span class="duo-spinner btn-duo-spinner"></span> Exporting...`;
        exportBtn.disabled = true;

        try {
            if (state.isHistoryView && state.calSelectedStart) {
                const s = state.calSelectedStart;
                const e = state.calSelectedEnd || s;
                const mod = getCurrentModule();
                const q = (searchInput ? searchInput.value : '').trim();
                const courier = (filterCourier ? filterCourier.value : 'all');
                const status = (filterStatus ? filterStatus.value : 'all');
                const exportUrl = `/api/history/export?start_date=${encodeURIComponent(s)}&end_date=${encodeURIComponent(e)}&module=${encodeURIComponent(mod)}&search=${encodeURIComponent(q)}&courier=${encodeURIComponent(courier)}&status=${encodeURIComponent(status)}`;

                const res = await fetch(exportUrl);
                if (!res.ok) throw new Error('Failed to generate Excel export from database');

                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                const fileLabel = s === e ? s : `${s}_to_${e}`;
                a.download = `brandcentral_history_${fileLabel}.xlsx`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
            } else {
                const res = await fetch('/api/export_direct', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        task_id: state.taskId || 'export',
                        shipments: state.shipments
                    })
                });

                if (!res.ok) throw new Error('Failed to generate Excel export');

                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                const taskSuffix = state.taskId ? state.taskId.substring(0, 8) : 'export';
                a.download = `tracking_export_${taskSuffix}.xlsx`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
            }
        } catch (e) {
            console.error('[EXPORT ERROR]', e);
            showAlert(`Export failed: ${e.message}`, 'error', 'Export Failed');
        } finally {
            exportBtn.innerHTML = originalBtnHtml;
            exportBtn.disabled = false;
            lucide.createIcons();
        }
    });

    // --- Search & Filters ---

    let historySearchDebounceTimer = null;

    async function fetchHistoryPage(targetPage = 1) {
        if (!state.isHistoryView || !state.calSelectedStart) return;

        const s = state.calSelectedStart;
        const e = state.calSelectedEnd || s;
        const mod = getCurrentModule();
        const limit = state.rowsPerPage || 50;
        const page = Math.max(1, targetPage);
        const offset = (page - 1) * limit;

        const query = (searchInput ? searchInput.value : '').trim();
        const courier = (filterCourier ? filterCourier.value : 'all');
        const status = (filterStatus ? filterStatus.value : 'all');

        try {
            showTableLoading('Loading Database Records...', `Loading page ${page} from TiDB cloud...`);
            const url = `/api/history/shipments?start_date=${encodeURIComponent(s)}&end_date=${encodeURIComponent(e)}&module=${encodeURIComponent(mod)}&offset=${offset}&limit=${limit}&search=${encodeURIComponent(query)}&courier=${encodeURIComponent(courier)}&status=${encodeURIComponent(status)}`;

            const res = await fetch(url);
            if (!res.ok) throw new Error('Failed to load page');
            const data = await res.json();

            state.shipments = data.shipments || [];
            state.filteredShipments = state.shipments;
            state.currentPage = data.page || page;
            state.historyTotalCount = data.total_count || 0;
            state.historyFilteredCount = (data.filtered_count != null) ? data.filtered_count : (data.total_count || 0);
            state.historyTotalPages = data.total_pages || Math.max(1, Math.ceil(state.historyFilteredCount / limit));

            if (data.stats) {
                state.stats = {
                    total: data.stats.total || 0,
                    delivered: data.stats.delivered || 0,
                    transit: data.stats.transit || 0,
                    failed: data.stats.failed || 0,
                    api_calls: data.stats.api_calls || 0
                };
                updateStatsUI();
            }

            renderCurrentPage();
            updateSelectionUI();
            updateDownloadImagesVisibility();
            saveSessionState();
        } catch (err) {
            console.error('[PAGINATION ERROR]', err);
        }
    }

    searchInput.addEventListener('input', () => {
        if (state.isHistoryView) {
            clearTimeout(historySearchDebounceTimer);
            historySearchDebounceTimer = setTimeout(() => {
                fetchHistoryPage(1);
            }, 300);
        } else {
            applyFilters(true);
        }
    });

    filterCourier.addEventListener('change', () => {
        if (state.isHistoryView) {
            fetchHistoryPage(1);
        } else {
            applyFilters(true);
        }
    });

    filterStatus.addEventListener('change', () => {
        if (state.isHistoryView) {
            fetchHistoryPage(1);
        } else {
            applyFilters(true);
        }
    });

    // Custom Glass Dropdown Initializer
    function initCustomGlassDropdown(triggerId, menuId, selectId, labelId) {
        const trigger = document.getElementById(triggerId);
        const menu = document.getElementById(menuId);
        const select = document.getElementById(selectId);
        const label = document.getElementById(labelId);
        if (!trigger || !menu || !select || !label) return;

        trigger.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = menu.style.display !== 'none';
            // Close all dropdowns
            document.querySelectorAll('.glass-dropdown-menu').forEach(m => m.style.display = 'none');
            document.querySelectorAll('.glass-dropdown-trigger').forEach(t => t.classList.remove('open'));
            const calPopover = document.getElementById('custom-cal-popover');
            if (calPopover) calPopover.style.display = 'none';

            if (!isOpen) {
                menu.style.display = 'block';
                trigger.classList.add('open');
                if (window.lucide) lucide.createIcons();
            }
        });

        menu.querySelectorAll('.glass-dropdown-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.stopPropagation();
                const val = item.getAttribute('data-value');
                select.value = val;
                const textSpan = item.querySelector('span:last-child');
                if (textSpan) label.textContent = textSpan.textContent;
                const dot = item.querySelector('.dropdown-item-dot');
                if (dot) {
                    const triggerIcon = trigger.querySelector('.dropdown-trigger-icon');
                    if (triggerIcon) {
                        triggerIcon.style.color = dot.style.background;
                    }
                }
                menu.querySelectorAll('.glass-dropdown-item').forEach(i => i.classList.remove('active'));
                item.classList.add('active');
                menu.style.display = 'none';
                trigger.classList.remove('open');
                select.dispatchEvent(new Event('change'));
            });
        });
    }

    initCustomGlassDropdown('trigger-filter-courier', 'menu-filter-courier', 'filter-courier', 'label-filter-courier');
    initCustomGlassDropdown('trigger-filter-status', 'menu-filter-status', 'filter-status', 'label-filter-status');
    initCustomGlassDropdown('trigger-quick-courier', 'menu-quick-courier', 'quick-courier-select', 'label-quick-courier');

    // Close on outside click
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.custom-glass-dropdown')) {
            document.querySelectorAll('.glass-dropdown-menu').forEach(m => m.style.display = 'none');
            document.querySelectorAll('.glass-dropdown-trigger').forEach(t => t.classList.remove('open'));
        }
    });

    function applyFilters(resetPage = true) {
        const query = searchInput.value.toLowerCase().trim();
        const courier = filterCourier.value;
        const status = filterStatus.value;

        state.filteredShipments = state.shipments.filter(item => {
            const matchesQuery = item.tracking_number.toLowerCase().includes(query) || 
                                 item.courier.toLowerCase().includes(query) ||
                                 (item.channel || '').toLowerCase().includes(query) ||
                                 (item.seller_name || '').toLowerCase().includes(query) ||
                                 (item.return_id || '').toLowerCase().includes(query) ||
                                 (item.invoice_no || '').toLowerCase().includes(query) ||
                                 (item.order_id || '').toLowerCase().includes(query) ||
                                 (item.item_sku || '').toLowerCase().includes(query) ||
                                 (item.amt || '').toLowerCase().includes(query) ||
                                 (item.last_location || '').toLowerCase().includes(query);
            
            const matchesCourier = courier === 'all' || item.courier.toLowerCase() === courier.toLowerCase();
            const matchesStatus = status === 'all' || mapStatusFilter(item.status) === status;

            // Excel Column Filters
            let matchesColumnFilters = true;
            for (const [col, selectedVals] of Object.entries(state.activeColumnFilters)) {
                if (selectedVals && selectedVals.length > 0) {
                    let itemVal = item[col] || '';
                    if (col === 'screenshot') {
                        itemVal = (item.screenshot && item.screenshot !== '-') ? 'Has Image' : 'No Image';
                    } else if (col === 'invoice_no' || col === 'order_id' || col === 'item_sku' || col === 'amt' || col === 'platform_status' || col === 'channel' || col === 'seller_name' || col === 'return_date' || col === 'return_id' || col === 'mp_date' || col === 'days_left') {
                        itemVal = itemVal || '-';
                    } else if (col === 'last_location') {
                        itemVal = itemVal || 'Pending scan';
                    } else if (col === 'timestamp' || col === 'last_sync') {
                        itemVal = itemVal || '-';
                    }
                    
                    if (!selectedVals.includes(String(itemVal))) {
                        matchesColumnFilters = false;
                        break;
                    }
                }
            }

            return matchesQuery && matchesCourier && matchesStatus && matchesColumnFilters;
        });

        // Highlight header buttons that have active filters
        document.querySelectorAll('.header-filter-btn').forEach(btn => {
            const th = btn.closest('th');
            if (th) {
                const colKey = th.getAttribute('data-col');
                const active = state.activeColumnFilters[colKey] && state.activeColumnFilters[colKey].length > 0;
                if (active) {
                    btn.classList.add('active');
                } else {
                    btn.classList.remove('active');
                }
            }
        });

        if (resetPage) {
            state.currentPage = 1;
        }
        renderCurrentPage();
    }

    // ── Render page number pills with smart ellipsis ──────────────────────
    // Pattern: 1 2 3 4 5 … 39   (near start)
    //          1 … 4 5 6 7 8 … 39  (middle)
    //          1 … 35 36 37 38 39  (near end)
    function renderPagePills(currentPage, totalPages) {
        pagePillsEl.innerHTML = '';
        if (totalPages <= 1) return;

        const WINDOW = 2;      // pages either side of current
        const EDGE   = 5;      // how many pages to show at start/end before ellipsis

        // Build the full set of page numbers to render (null = ellipsis)
        const pages = [];
        const addPage = (n) => { if (pages[pages.length - 1] !== n) pages.push(n); };
        const addDot  = ()  => { if (pages[pages.length - 1] !== null) pages.push(null); };

        // Always include page 1
        addPage(1);

        const rangeStart = Math.max(2, currentPage - WINDOW);
        const rangeEnd   = Math.min(totalPages - 1, currentPage + WINDOW);

        // Near the start: show first EDGE pages flat, then ellipsis
        if (rangeStart <= EDGE) {
            for (let i = 2; i <= Math.min(EDGE, totalPages - 1); i++) addPage(i);
            if (rangeEnd > EDGE) {
                for (let i = EDGE + 1; i <= rangeEnd; i++) addPage(i);
            }
        } else {
            addDot();
            for (let i = rangeStart; i <= rangeEnd; i++) addPage(i);
        }

        // Ellipsis before last page if gap exists
        if (rangeEnd < totalPages - 1) addDot();

        // Always include last page
        if (totalPages > 1) addPage(totalPages);

        // Render
        pages.forEach(p => {
            if (p === null) {
                const span = document.createElement('span');
                span.className = 'page-pill ellipsis';
                span.textContent = '…';
                pagePillsEl.appendChild(span);
            } else {
                const btn = document.createElement('button');
                btn.className = 'page-pill' + (p === currentPage ? ' active' : '');
                btn.textContent = p;
                if (p !== currentPage) {
                    btn.addEventListener('click', () => {
                        if (state.isHistoryView) {
                            fetchHistoryPage(p);
                        } else {
                            state.currentPage = p;
                            renderCurrentPage();
                            saveSessionState();
                        }
                    });
                }
                pagePillsEl.appendChild(btn);
            }
        });
    }

    function renderCurrentPage() {
        if (state.isHistoryView) {
            const total = state.historyFilteredCount != null ? state.historyFilteredCount : (state.historyTotalCount || state.shipments.length);
            const totalPages = state.historyTotalPages || Math.max(1, Math.ceil(total / state.rowsPerPage)) || 1;

            if (state.currentPage > totalPages) state.currentPage = totalPages;
            if (state.currentPage < 1)          state.currentPage = 1;

            const onFirst = state.currentPage === 1;
            const onLast  = state.currentPage === totalPages;
            firstPageBtn.disabled = onFirst;
            prevPageBtn.disabled  = onFirst;
            nextPageBtn.disabled  = onLast;
            lastPageBtn.disabled  = onLast;

            gotoPageInput.max   = totalPages;
            gotoPageInput.value = state.currentPage;

            renderPagePills(state.currentPage, totalPages);

            const entriesLabel = document.getElementById('entries-label');
            if (entriesLabel) {
                const startRow = total === 0 ? 0 : ((state.currentPage - 1) * state.rowsPerPage + 1);
                const endRow = Math.min(state.currentPage * state.rowsPerPage, total);
                entriesLabel.textContent = `Showing ${startRow}-${endRow} of ${total} entries`;
            }

            renderTable(state.shipments);
            return;
        }

        const total      = state.filteredShipments.length;
        const totalPages = Math.ceil(total / state.rowsPerPage) || 1;

        if (state.currentPage > totalPages) state.currentPage = totalPages;
        if (state.currentPage < 1)          state.currentPage = 1;

        // Nav button states
        const onFirst = state.currentPage === 1;
        const onLast  = state.currentPage === totalPages;
        firstPageBtn.disabled = onFirst;
        prevPageBtn.disabled  = onFirst;
        nextPageBtn.disabled  = onLast;
        lastPageBtn.disabled  = onLast;

        // Go-to input sync
        gotoPageInput.max   = totalPages;
        gotoPageInput.value = state.currentPage;

        // Numbered pills
        renderPagePills(state.currentPage, totalPages);

        // "Show X entries" label hint (optional live total)
        const entriesLabel = document.getElementById('entries-label');
        if (entriesLabel) {
            entriesLabel.textContent = `entries  (${total} total)`;
        }

        // Slice data for this page
        const start    = (state.currentPage - 1) * state.rowsPerPage;
        const end      = start + state.rowsPerPage;
        const pageData = state.filteredShipments.slice(start, end);

        renderTable(pageData);
    }

    // ── Pagination event listeners ────────────────────────────────────────
    firstPageBtn.addEventListener('click', () => {
        if (state.currentPage !== 1) {
            if (state.isHistoryView) {
                fetchHistoryPage(1);
            } else {
                state.currentPage = 1;
                renderCurrentPage();
                saveSessionState();
            }
        }
    });

    prevPageBtn.addEventListener('click', () => {
        if (state.currentPage > 1) {
            if (state.isHistoryView) {
                fetchHistoryPage(state.currentPage - 1);
            } else {
                state.currentPage--;
                renderCurrentPage();
                saveSessionState();
            }
        }
    });

    nextPageBtn.addEventListener('click', () => {
        const totalPages = state.isHistoryView
            ? (state.historyTotalPages || 1)
            : (Math.ceil(state.filteredShipments.length / state.rowsPerPage) || 1);
        if (state.currentPage < totalPages) {
            if (state.isHistoryView) {
                fetchHistoryPage(state.currentPage + 1);
            } else {
                state.currentPage++;
                renderCurrentPage();
                saveSessionState();
            }
        }
    });

    lastPageBtn.addEventListener('click', () => {
        const totalPages = state.isHistoryView
            ? (state.historyTotalPages || 1)
            : (Math.ceil(state.filteredShipments.length / state.rowsPerPage) || 1);
        if (state.currentPage !== totalPages) {
            if (state.isHistoryView) {
                fetchHistoryPage(totalPages);
            } else {
                state.currentPage = totalPages;
                renderCurrentPage();
                saveSessionState();
            }
        }
    });

    gotoPageBtn.addEventListener('click', () => {
        const totalPages = state.isHistoryView
            ? (state.historyTotalPages || 1)
            : (Math.ceil(state.filteredShipments.length / state.rowsPerPage) || 1);
        let page = parseInt(gotoPageInput.value);
        if (isNaN(page) || page < 1) page = 1;
        else if (page > totalPages)   page = totalPages;
        if (state.isHistoryView) {
            fetchHistoryPage(page);
        } else {
            state.currentPage = page;
            renderCurrentPage();
            saveSessionState();
        }
    });

    gotoPageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') gotoPageBtn.click();
    });

    // ── Rows-per-page selector ────────────────────────────────────────────
    rowsPerPageSelect.value = String(state.rowsPerPage);
    rowsPerPageSelect.addEventListener('change', () => {
        state.rowsPerPage  = parseInt(rowsPerPageSelect.value) || 50;
        state.currentPage  = 1;
        if (state.isHistoryView) {
            fetchHistoryPage(1);
        } else {
            renderCurrentPage();
            saveSessionState();
        }
    });


    function mapStatusFilter(status) {
        status = status.toLowerCase();
        if (status.includes('delivered')) return 'delivered';
        if (status.includes('transit') || status.includes('picked') || status.includes('pickup') || status.includes('dispatched') || status.includes('shipped') || status.includes('route')) return 'transit';
        if (status.includes('out') || status.includes('delivery') || status.includes('schedule')) return 'out_for_delivery';
        if (status.includes('fail') || status.includes('except') || status.includes('error') || status.includes('invalid') || status.includes('return') || status.includes('cancel') || status.includes('undelivered')) return 'exception';
        return 'pending';
    }

    function recalculateStats() {
        if (state.isHistoryView) return; // In history view, stats are computed directly on TiDB server
        const total = state.shipments.length;
        let delivered = 0;
        let transit = 0;
        let failed = 0;

        state.shipments.forEach(s => {
            const mapped = mapStatusFilter(s.status);
            if (mapped === 'delivered') delivered++;
            else if (mapped === 'transit' || mapped === 'out_for_delivery') transit++;
            else if (mapped === 'exception') failed++;
        });

        state.stats = { total, delivered, transit, failed, api_calls: state.stats.api_calls || 0 };
        updateStatsUI();
    }

    function getCourierBadgeClass(courier) {
        if (!courier) return 'courier-unassigned';
        courier = courier.toLowerCase();
        if (courier.includes('unassigned')) return 'courier-unassigned';
        if (courier.includes('delhivery')) return 'courier-delhivery';
        if (courier.includes('xpressbees')) return 'courier-xpressbees';
        if (courier.includes('shadowfax')) return 'courier-shadowfax';
        if (courier.includes('bluedart') || courier.includes('blue dart')) return 'courier-bluedart';
        if (courier.includes('dtdc')) return 'courier-dtdc';
        if (courier.includes('ecom')) return 'courier-ecom';
        if (courier.includes('ekart')) return 'courier-ekart';
        if (courier.includes('india post')) return 'courier-indiapost';
        return 'courier-default';
    }

    // --- 30 Unique AWB Color Palettes (bg, text) ---
    const AWB_COLORS = [
        { bg: '#dbeafe', text: '#1e40af' },  // Blue
        { bg: '#fce7f3', text: '#9d174d' },  // Pink
        { bg: '#d1fae5', text: '#065f46' },  // Emerald
        { bg: '#fef3c7', text: '#92400e' },  // Amber
        { bg: '#ede9fe', text: '#5b21b6' },  // Violet
        { bg: '#ffedd5', text: '#c2410c' },  // Orange
        { bg: '#cffafe', text: '#155e75' },  // Cyan
        { bg: '#fecdd3', text: '#9f1239' },  // Rose
        { bg: '#dcfce7', text: '#166534' },  // Green
        { bg: '#e0e7ff', text: '#3730a3' },  // Indigo
        { bg: '#fef9c3', text: '#854d0e' },  // Yellow
        { bg: '#f3e8ff', text: '#6b21a8' },  // Purple
        { bg: '#ccfbf1', text: '#134e4a' },  // Teal
        { bg: '#fee2e2', text: '#991b1b' },  // Red
        { bg: '#e0f2fe', text: '#075985' },  // Sky
        { bg: '#fae8ff', text: '#86198f' },  // Fuchsia
        { bg: '#ecfccb', text: '#3f6212' },  // Lime
        { bg: '#f1f5f9', text: '#334155' },  // Slate
        { bg: '#fff1f2', text: '#be123c' },  // Light Rose
        { bg: '#f0fdfa', text: '#115e59' },  // Light Teal
        { bg: '#fdf4ff', text: '#a21caf' },  // Light Fuchsia
        { bg: '#f0fdf4', text: '#14532d' },  // Light Green
        { bg: '#eff6ff', text: '#1e3a8a' },  // Light Blue
        { bg: '#fffbeb', text: '#78350f' },  // Light Amber
        { bg: '#fdf2f8', text: '#831843' },  // Light Pink
        { bg: '#f5f3ff', text: '#4c1d95' },  // Light Violet
        { bg: '#ecfdf5', text: '#064e3b' },  // Light Emerald
        { bg: '#fff7ed', text: '#9a3412' },  // Light Orange
        { bg: '#f8fafc', text: '#0f172a' },  // Light Slate
        { bg: '#fefce8', text: '#713f12' },  // Light Yellow
    ];

    function getAwbColorIndex(trackingNumber) {
        let hash = 0;
        for (let i = 0; i < trackingNumber.length; i++) {
            hash = ((hash << 5) - hash) + trackingNumber.charCodeAt(i);
            hash |= 0;
        }
        return Math.abs(hash) % AWB_COLORS.length;
    }

    // --- Helper UI Renderers ---

    function updateTableDelta(updates) {
        if (!tableBody || !updates || updates.length === 0) return;

        // Build fast lookup map of updates
        const updatesMap = new Map();
        if (!state.runDoneSet) state.runDoneSet = new Set();
        for (let i = 0; i < updates.length; i++) {
            if (updates[i] && updates[i].tracking_number) {
                const tn = String(updates[i].tracking_number).trim();
                updatesMap.set(tn, updates[i]);
                state.runDoneSet.add(tn);
            }
        }

        // 1. Update in-place in local state.shipments
        if (state.shipments && state.shipments.length > 0) {
            for (let i = 0; i < state.shipments.length; i++) {
                const s = state.shipments[i];
                const up = updatesMap.get(s.tracking_number);
                if (up) {
                    if (up.status !== undefined) s.status = up.status;
                    if (up.last_location !== undefined) s.last_location = up.last_location;
                    if (up.timestamp !== undefined) s.timestamp = up.timestamp;
                    if (up.last_sync !== undefined) s.last_sync = up.last_sync;
                    if (up.screenshot !== undefined) s.screenshot = up.screenshot;
                }
            }
        }

        // 2. Update in-place in filteredShipments
        if (state.filteredShipments && state.filteredShipments.length > 0) {
            for (let i = 0; i < state.filteredShipments.length; i++) {
                const s = state.filteredShipments[i];
                const up = updatesMap.get(s.tracking_number);
                if (up) {
                    if (up.status !== undefined) s.status = up.status;
                    if (up.last_location !== undefined) s.last_location = up.last_location;
                    if (up.timestamp !== undefined) s.timestamp = up.timestamp;
                    if (up.last_sync !== undefined) s.last_sync = up.last_sync;
                    if (up.screenshot !== undefined) s.screenshot = up.screenshot;
                }
            }
        }

        // 3. Fast direct DOM update targeted ONLY at the rows that updated
        for (let i = 0; i < updates.length; i++) {
            const item = updates[i];
            if (!item || !item.tracking_number) continue;
            let tr = null;
            try {
                const escapedAwb = CSS.escape(String(item.tracking_number));
                tr = tableBody.querySelector(`tr[data-awb="${escapedAwb}"]`);
            } catch (e) {
                tr = Array.from(tableBody.querySelectorAll('tr[data-awb]')).find(r => r.getAttribute('data-awb') === item.tracking_number);
            }
            if (!tr) continue;

            // Status Badge
            const statusCell = tr.querySelector('.status-cell-badge');
            if (statusCell && item.status && statusCell.textContent !== item.status) {
                const statusKey = item.status.toLowerCase().replace(/[\s_]+/g, '_');
                let badgeClass = 'badge-pending';
                if (statusKey === 'delivered') badgeClass = 'badge-delivered';
                else if (statusKey.includes('transit') || statusKey.includes('picked') || statusKey.includes('out_for')) badgeClass = 'badge-transit';
                else if (statusKey === 'exception' || statusKey.includes('fail') || statusKey.includes('error') || statusKey.includes('invalid') || statusKey.includes('not_found') || statusKey.includes('not found') || statusKey.includes('no_awb') || statusKey.includes('retry_needed')) badgeClass = 'badge-exception';
                
                statusCell.className = `badge ${badgeClass} status-cell-badge`;
                statusCell.textContent = item.status;
            }

            // Location
            const locCell = tr.querySelector('.location-badge');
            const newLoc = item.last_location || 'Pending scan';
            if (locCell && locCell.textContent !== newLoc) {
                locCell.textContent = newLoc;
            }

            // Timestamp
            const timeCell = tr.querySelector('.timestamp-badge');
            const isTimestampEmpty = !item.timestamp || item.timestamp === '-';
            const printTimestamp = isTimestampEmpty ? '-' : item.timestamp;
            if (timeCell && timeCell.textContent !== printTimestamp) {
                timeCell.textContent = printTimestamp;
                timeCell.className = `timestamp-badge ${isTimestampEmpty ? 'timestamp-empty' : 'timestamp-filled'}`;
            }

            // Last Sync
            const syncCell = tr.querySelector('.lastsync-badge');
            const isLastSyncEmpty = !item.last_sync || item.last_sync === '-';
            const printLastSync = isLastSyncEmpty ? '-' : item.last_sync;
            if (syncCell && syncCell.textContent !== printLastSync) {
                syncCell.textContent = printLastSync;
                syncCell.className = `lastsync-badge ${isLastSyncEmpty ? 'lastsync-empty' : 'lastsync-filled'}`;
            }

            // Screenshot
            const scCell = tr.querySelector('.screenshot-cell');
            if (scCell) {
                const hasScreenshot = item.screenshot && item.screenshot !== '-';
                const hasLink = scCell.querySelector('.has-screenshot');
                if (hasScreenshot && !hasLink) {
                    const screenshotUrl = item.screenshot.startsWith('http') ? item.screenshot : `${item.screenshot.split('?')[0]}?t=${Date.now()}`;
                    scCell.innerHTML = `<a href="${screenshotUrl}" target="_blank" class="gallery-icon-link has-screenshot" title="View & Download Screenshot"><img src="/static/gallery_icon_blue.png?v=3.4.0" alt="Screenshot Available"></a>`;
                }
            }

            // Stop row spinner if active
            const syncBtn = tr.querySelector('.btn-sync-single');
            if (syncBtn && syncBtn.disabled) {
                syncBtn.disabled = false;
                syncBtn.innerHTML = '<i data-lucide="refresh-cw"></i>';
                lucide.createIcons({ root: syncBtn });
            }
        }
    }

    function updateTableInPlace(shipments) {
        if (!tableBody) return;
        const rows = tableBody.querySelectorAll('tr[data-awb]');
        if (rows.length === 0) {
            applyFilters(false);
            return;
        }

        const shipmentsMap = new Map();
        for (let i = 0; i < shipments.length; i++) {
            shipmentsMap.set(shipments[i].tracking_number, shipments[i]);
        }

        let needsFullRender = false;

        rows.forEach(tr => {
            const awb = tr.getAttribute('data-awb');
            const item = shipmentsMap.get(awb);
            if (!item) {
                needsFullRender = true;
                return;
            }

            // 1. Status Badge
            const statusCell = tr.querySelector('.status-cell-badge');
            if (statusCell && statusCell.textContent !== item.status) {
                const statusKey = item.status.toLowerCase().replace(/[\s_]+/g, '_');
                let badgeClass = 'badge-pending';
                if (statusKey === 'delivered') badgeClass = 'badge-delivered';
                else if (statusKey.includes('transit') || statusKey.includes('picked') || statusKey.includes('out_for')) badgeClass = 'badge-transit';
                else if (statusKey === 'exception' || statusKey.includes('fail') || statusKey.includes('error') || statusKey.includes('invalid') || statusKey.includes('not_found') || statusKey.includes('not found') || statusKey.includes('no_awb') || statusKey.includes('retry_needed')) badgeClass = 'badge-exception';
                
                statusCell.className = `badge ${badgeClass} status-cell-badge`;
                statusCell.textContent = item.status;
            }

            // 2. Location
            const locCell = tr.querySelector('.location-badge');
            const newLoc = item.last_location || 'Pending scan';
            if (locCell && locCell.textContent !== newLoc) {
                locCell.textContent = newLoc;
            }

            // 3. Timestamp
            const timeCell = tr.querySelector('.timestamp-badge');
            const isTimestampEmpty = !item.timestamp || item.timestamp === '-';
            const printTimestamp = isTimestampEmpty ? '-' : item.timestamp;
            if (timeCell && timeCell.textContent !== printTimestamp) {
                timeCell.textContent = printTimestamp;
                timeCell.className = `timestamp-badge ${isTimestampEmpty ? 'timestamp-empty' : 'timestamp-filled'}`;
            }

            // 4. Last Sync
            const syncCell = tr.querySelector('.lastsync-badge');
            const isLastSyncEmpty = !item.last_sync || item.last_sync === '-';
            const printLastSync = isLastSyncEmpty ? '-' : item.last_sync;
            if (syncCell && syncCell.textContent !== printLastSync) {
                syncCell.textContent = printLastSync;
                syncCell.className = `lastsync-badge ${isLastSyncEmpty ? 'lastsync-empty' : 'lastsync-filled'}`;
            }

            // 5. Screenshot
            const scCell = tr.querySelector('.screenshot-cell');
            if (scCell) {
                const hasScreenshot = item.screenshot && item.screenshot !== '-';
                const hasLink = scCell.querySelector('.has-screenshot');
                if (hasScreenshot && !hasLink) {
                    const screenshotUrl = item.screenshot.startsWith('http') ? item.screenshot : `${item.screenshot.split('?')[0]}?t=${Date.now()}`;
                    scCell.innerHTML = `<a href="${screenshotUrl}" target="_blank" class="gallery-icon-link has-screenshot" title="View & Download Screenshot"><img src="/static/gallery_icon_blue.png?v=3.4.0" alt="Screenshot Available"></a>`;
                }
            }

            // 6. Sync Button Spinner
            const isThisRowTracked = !state.activeSelectedAwbs || state.activeSelectedAwbs.has(item.tracking_number);
            const isSpinning = state.isTracking && isThisRowTracked && item.status.toLowerCase() === 'pending';
            const syncBtn = tr.querySelector('.btn-sync-single');
            if (syncBtn) {
                if (isSpinning && !syncBtn.disabled) {
                    syncBtn.disabled = true;
                    syncBtn.innerHTML = '<span class="duo-spinner table-duo-spinner"></span>';
                } else if (!isSpinning && syncBtn.disabled) {
                    syncBtn.disabled = false;
                    syncBtn.innerHTML = '<i data-lucide="refresh-cw"></i>';
                    lucide.createIcons({ root: syncBtn });
                }
            }
        });

        if (needsFullRender) {
            applyFilters(false);
        }
    }

        function showTableLoading(title = 'Loading Shipments Data...', subtitle = 'Please wait while records are loaded...') {
        if (!tableBody) return;
        tableBody.innerHTML = `
            <tr class="empty-row loading-row">
                <td colspan="20">
                    <div class="table-multicolor-loader">
                        <div class="multicolor-spinner-wrap">
                            <div class="multicolor-glow-halo"></div>
                            <div class="multicolor-outer-ring"></div>
                            <div class="multicolor-icon-core">
                                <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg>
                            </div>
                        </div>
                        <div class="multicolor-loading-text">
                            <h4 class="loading-title">${escapeHtml(title)}</h4>
                            <p class="loading-subtitle">${escapeHtml(subtitle)}</p>
                            <div class="loading-dots">
                                <span class="dot dot-1"></span>
                                <span class="dot dot-2"></span>
                                <span class="dot dot-3"></span>
                                <span class="dot dot-4"></span>
                            </div>
                        </div>
                    </div>
                </td>
            </tr>
        `;
    }

    function renderTable(dataList) {
        if (dataList.length === 0) {
            tableBody.innerHTML = `
                <tr class="empty-row">
                    <td colspan="20">
                        <div class="empty-state">
                            <i data-lucide="file-warning"></i>
                            <p>No matching shipments found.</p>
                        </div>
                    </td>
                </tr>
            `;
            updateSelectionUI();
            return;
        }

        tableBody.innerHTML = '';
        dataList.forEach((item, index) => {
            const tr = document.createElement('tr');
            tr.setAttribute('data-awb', item.tracking_number);

            const statusKey = item.status.toLowerCase().replace(/[\s_]+/g, '_');
            let badgeClass = 'badge-pending';
            if (statusKey === 'delivered') badgeClass = 'badge-delivered';
            else if (statusKey.includes('transit') || statusKey.includes('picked') || statusKey.includes('out_for')) badgeClass = 'badge-transit';
            else if (statusKey === 'exception' || statusKey.includes('fail') || statusKey.includes('error') || statusKey.includes('invalid') || statusKey.includes('not_found') || statusKey.includes('not found') || statusKey.includes('no_awb') || statusKey.includes('retry_needed')) badgeClass = 'badge-exception';

            // Determine timestamp filled/empty status
            const isTimestampEmpty = !item.timestamp || item.timestamp === '-';
            const timestampBadgeClass = isTimestampEmpty ? 'timestamp-empty' : 'timestamp-filled';
            const printTimestamp = isTimestampEmpty ? '-' : item.timestamp;

            // Determine last sync filled/empty status
            const isLastSyncEmpty = !item.last_sync || item.last_sync === '-';
            const lastSyncBadgeClass = isLastSyncEmpty ? 'lastsync-empty' : 'lastsync-filled';
            const printLastSync = isLastSyncEmpty ? '-' : item.last_sync;

            // Unique row color
            const awbColor = AWB_COLORS[index % AWB_COLORS.length];
            const rowTextColor = awbColor.text;

            // Spin single sync button if bulk tracking is in progress and this item is still pending
            const isThisRowTracked = !state.activeSelectedAwbs || state.activeSelectedAwbs.has(item.tracking_number);
            const isSpinning = state.isTracking && isThisRowTracked && item.status.toLowerCase() === 'pending';

            // Determine screenshot column markup
            const hasScreenshot = item.screenshot && item.screenshot !== '-';
            const screenshotUrl = hasScreenshot ? (item.screenshot.startsWith('http') ? item.screenshot : `${item.screenshot.split('?')[0]}?t=${Date.now()}`) : '';
            const screenshotHtml = hasScreenshot ? 
                `<a href="${screenshotUrl}" target="_blank" class="gallery-icon-link has-screenshot" title="View & Download Screenshot"><img src="/static/gallery_icon_blue.png?v=3.4.0" alt="Screenshot Available"></a>` : 
                `<span class="gallery-icon-link no-screenshot" title="No screenshot captured (Fast Track)"><img src="/static/gallery_icon_red.png?v=3.4.0" alt="No Screenshot"></span>`;

            const isChecked = state.selectedAwbs && state.selectedAwbs.has(item.tracking_number);

            tr.innerHTML = `
                <td style="text-align: center; width: 42px;">
                    <input type="checkbox" class="row-select-checkbox" data-awb="${item.tracking_number}" ${isChecked ? 'checked' : ''}>
                </td>
                <td><span style="color:${rowTextColor}">${item.channel || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.seller_name || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.return_date || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.return_id || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.mp_date || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.days_left || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.invoice_no || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.order_id || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.item_sku || '-'}</span></td>
                <td><span style="color:${rowTextColor}">${item.amt || '-'}</span></td>
                <td><span class="awb-badge clickable-awb" style="color:${rowTextColor}" title="Click to view journey timeline">${item.tracking_number}</span></td>
                <td><span class="courier-badge ${getCourierBadgeClass(item.courier)}">${item.courier}</span></td>
                <td><span style="color:${rowTextColor}">${item.platform_status || '-'}</span></td>
                <td><span class="badge ${badgeClass} status-cell-badge">${item.status}</span></td>
                <td><span class="location-badge" style="color:${rowTextColor}">${item.last_location || 'Pending scan'}</span></td>
                <td><span class="timestamp-badge ${timestampBadgeClass}" style="color:${isTimestampEmpty ? '' : rowTextColor}">${printTimestamp}</span></td>
                <td><span class="lastsync-badge ${lastSyncBadgeClass}" style="color:${isLastSyncEmpty ? '' : rowTextColor}">${printLastSync}</span></td>
                <td class="screenshot-cell">${screenshotHtml}</td>
                <td style="text-align: center; white-space: nowrap;">
                    <div class="actions-cell-content">
                        <button class="btn-timeline-view" title="View Journey Timeline">
                            <i data-lucide="route"></i>
                        </button>
                        <button class="btn-camera-capture" title="Capture Screenshot Only" data-awb="${item.tracking_number}">
                            <img src="/static/camera_capture_icon.png?v=3.4.0" alt="Capture Screenshot">
                        </button>
                        <button class="btn-sync-single" title="Sync Status" style="color:${rowTextColor}" ${isSpinning ? 'disabled' : ''}>
                            ${isSpinning ? 
                                `<span class="duo-spinner table-duo-spinner"></span>` : 
                                `<i data-lucide="refresh-cw"></i>`
                            }
                        </button>
                    </div>
                </td>
            `;

            // Bind row selection checkbox handler
            const rowCheckbox = tr.querySelector('.row-select-checkbox');
            if (rowCheckbox) {
                rowCheckbox.addEventListener('change', (e) => {
                    e.stopPropagation();
                    if (!state.selectedAwbs) state.selectedAwbs = new Set();
                    if (rowCheckbox.checked) {
                        state.selectedAwbs.add(item.tracking_number);
                    } else {
                        state.selectedAwbs.delete(item.tracking_number);
                    }
                    updateSelectionUI();
                });
            }

            // Bind single sync button handler
            const syncButton = tr.querySelector('.btn-sync-single');
            syncButton.addEventListener('click', (e) => {
                e.stopPropagation();
                syncSingleShipment(item.tracking_number, item.courier, syncButton);
            });

            // Bind single camera screenshot capture handler
            const cameraButton = tr.querySelector('.btn-camera-capture');
            if (cameraButton) {
                cameraButton.addEventListener('click', (e) => {
                    e.stopPropagation();
                    captureSingleScreenshot(item.tracking_number, item.courier, cameraButton);
                });
            }

            // Bind timeline view handlers
            const awbBadge = tr.querySelector('.clickable-awb');
            if (awbBadge) {
                awbBadge.addEventListener('click', () => openTimelineModal(item));
            }
            const timelineBtn = tr.querySelector('.btn-timeline-view');
            if (timelineBtn) {
                timelineBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    openTimelineModal(item);
                });
            }

            tableBody.appendChild(tr);
        });

        lucide.createIcons({ root: tableBody });
        updateSelectionUI();
    }

    function updateStatsUI() {
        statTotal.textContent = state.stats.total || 0;
        statDelivered.textContent = state.stats.delivered || 0;
        statTransit.textContent = state.stats.transit || 0;
        statFailed.textContent = state.stats.failed || 0;
        statApi.textContent = state.stats.api_calls || 0;
    }

    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    function getIstTodayStr() {
        try {
            return new Intl.DateTimeFormat('en-CA', {
                timeZone: 'Asia/Kolkata',
                year: 'numeric',
                month: '2-digit',
                day: '2-digit'
            }).format(new Date());
        } catch (e) {
            return new Date().toISOString().slice(0, 10);
        }
    }

    function formatDateShort(isoStr) {
        if (!isoStr || !/^\d{4}-\d{2}-\d{2}$/.test(isoStr)) return isoStr || '-';
        const [y, m, d] = isoStr.split('-').map(Number);
        const dt = new Date(y, m - 1, d);
        return dt.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
    }

    function escapeHtml(str) {
        return String(str ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function updateCalendarDisplayText() {
        if (!calDisplayText) return;
        const today = state.calTodayStr || getIstTodayStr();
        const s = state.calSelectedStart;
        const e = state.calSelectedEnd || s;
        if (!s) {
            calDisplayText.textContent = `Today (${formatDateShort(today)})`;
            return;
        }
        if (s === e) {
            calDisplayText.textContent = s === today
                ? `Today (${formatDateShort(s)})`
                : formatDateShort(s);
        } else {
            calDisplayText.textContent = `${formatDateShort(s)} - ${formatDateShort(e)}`;
        }
    }

    function updateCalendarDraftFooter() {
        if (calFromLabel) {
            calFromLabel.textContent = state.calDraftStart ? formatDateShort(state.calDraftStart) : '-';
        }
        if (calToLabel) {
            const effEnd = state.calDraftEnd || state.calDraftStart;
            calToLabel.textContent = effEnd ? formatDateShort(effEnd) : '-';
        }
    }

    function renderCustomCalendar() {
        if (!calDaysGrid || !calMonthLabel) return;
        const year = state.calViewYear;
        const month = state.calViewMonth;
        const firstDayOfMonth = new Date(year, month, 1);
        calMonthLabel.textContent = firstDayOfMonth.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

        const startWeekday = firstDayOfMonth.getDay();
        const daysInMonth = new Date(year, month + 1, 0).getDate();
        const today = state.calTodayStr || getIstTodayStr();
        const dStart = state.calDraftStart;
        const dEnd = state.calDraftEnd || dStart;

        let html = '';
        for (let i = 0; i < startWeekday; i++) {
            html += `<button type="button" class="cal-day empty" disabled></button>`;
        }
        for (let day = 1; day <= daysInMonth; day++) {
            const mm = String(month + 1).padStart(2, '0');
            const dd = String(day).padStart(2, '0');
            const iso = `${year}-${mm}-${dd}`;
            const count = state.calAvailableDates.get(iso) || 0;

            const classes = ['cal-day'];
            if (iso === today) classes.push('is-today');
            if (count > 0) classes.push('has-data');
            if (dStart && (iso === dStart || iso === dEnd)) {
                classes.push('selected');
            } else if (dStart && dEnd && iso > dStart && iso < dEnd) {
                classes.push('in-range');
            }

            const title = count > 0 ? `${formatDateShort(iso)}: ${count} saved row(s)` : formatDateShort(iso);
            html += `<button type="button" class="${classes.join(' ')}" data-date="${iso}" title="${title}">${day}</button>`;
        }
        calDaysGrid.innerHTML = html;
        updateCalendarDraftFooter();
    }

    async function loadCalendarDates(selectTodayIfRequested = false) {
        try {
            const res = await fetch(`/api/history/dates?module=${getCurrentModule()}`);
            if (!res.ok) return;
            const info = await res.json();
            if (info.today) state.calTodayStr = info.today;
            const map = new Map();
            (info.dates || []).forEach(d => {
                if (d && d.date) map.set(d.date, Number(d.count || 0));
            });
            state.calAvailableDates = map;
            if (selectTodayIfRequested && state.calTodayStr) {
                state.calSelectedStart = state.calTodayStr;
                state.calSelectedEnd = state.calTodayStr;
                state.calDraftStart = state.calTodayStr;
                state.calDraftEnd = state.calTodayStr;
                const [ty, tm] = state.calTodayStr.split('-').map(Number);
                if (ty && tm) {
                    state.calViewYear = ty;
                    state.calViewMonth = tm - 1;
                }
            }
            updateCalendarDisplayText();
            renderCustomCalendar();
        } catch (e) {
            console.warn('Calendar dates refresh skipped:', e);
        }
    }

    function applyHistoryPayload(data, startDate, endDate) {
        const rows = data.shipments || [];
        const today = data.today || state.calTodayStr || getIstTodayStr();
        state.calTodayStr = today;
        state.calSelectedStart = startDate;
        state.calSelectedEnd = endDate || startDate;
        state.calDraftStart = state.calSelectedStart;
        state.calDraftEnd = state.calSelectedEnd;

        const [ey, em] = (state.calSelectedEnd || today).split('-').map(Number);
        if (ey && em) {
            state.calViewYear = ey;
            state.calViewMonth = em - 1;
        }
        updateCalendarDisplayText();
        renderCustomCalendar();

        // Clear upload box cleanly without wiping TiDB/session calendar
        fileInput.value = '';
        selectedFileContainer.style.display = 'none';
        dropZone.style.display = 'flex';

        const totalRecords = (data.total_count != null) ? data.total_count : rows.length;

        if (rows.length > 0 || totalRecords > 0) {
            const lastBatchRow = rows[rows.length - 1] || {};
            state.taskId = lastBatchRow.batch_id || data.task_id || ('task_' + Date.now());
            state.shipments = rows;
            state.filteredShipments = rows;
            state.stats = data.stats || { total: totalRecords, delivered: 0, transit: 0, failed: 0, api_calls: 0 };
            state.isHistoryView = true;
            state.currentPage = data.page || 1;
            state.historyTotalCount = totalRecords;
            state.historyFilteredCount = (data.filtered_count != null) ? data.filtered_count : totalRecords;
            state.historyTotalPages = data.total_pages || Math.max(1, Math.ceil(state.historyFilteredCount / (state.rowsPerPage || 50)));
            state.activeColumnFilters = {};
            state.isTracking = false;
            state.isPaused = false;
            state.isStopping = false;
            if (state.selectedAwbs) state.selectedAwbs.clear();

            exportBtn.disabled = false;
            clearAllBtn.disabled = false;
            startTrackingBtn.disabled = false;

            if (progressPanel) {
                progressPanel.style.visibility = 'hidden';
            }

            renderCurrentPage();
            updateStatsUI();
            updateSelectionUI();
            updateDownloadImagesVisibility();
            saveSessionState(true);
        } else {
            resetUploadSection();
            state.calTodayStr = today;
            state.calSelectedStart = startDate;
            state.calSelectedEnd = endDate || startDate;
            state.calDraftStart = state.calSelectedStart;
            state.calDraftEnd = state.calSelectedEnd;
            updateCalendarDisplayText();
            renderCustomCalendar();
        }
    }

    async function loadHistoryByRange(startDate, endDate) {
        if (!startDate) return;
        const s = startDate;
        const e = endDate || startDate;
        const limit = state.rowsPerPage || 50;
        const mod = getCurrentModule();
        const query = (searchInput ? searchInput.value : '').trim();
        const courier = (filterCourier ? filterCourier.value : 'all');
        const status = (filterStatus ? filterStatus.value : 'all');
        try {
            showTableLoading('Loading Database Records...', `Fetching shipments for ${formatDateShort(s)}...`);
            const res = await fetch(`/api/history/shipments?start_date=${encodeURIComponent(s)}&end_date=${encodeURIComponent(e)}&module=${encodeURIComponent(mod)}&offset=0&limit=${limit}&search=${encodeURIComponent(query)}&courier=${encodeURIComponent(courier)}&status=${encodeURIComponent(status)}`);
            if (!res.ok) throw new Error('Failed to load date range');
            const data = await res.json();
            applyHistoryPayload(data, s, e);
        } catch (err) {
            showAlert(`Could not load data for ${formatDateShort(s)}: ${err.message}`, 'error', 'History Load Failed');
        }
    }

    // --- Auto-load default TiDB date (Today if synced, else latest previous date) ---
    async function loadLatestData() {
        try {
            showTableLoading('Connecting to Database...', 'Checking latest records from TiDB cloud...');
            const mod = getCurrentModule();
            const limit = state.rowsPerPage || 50;
            const res = await fetch(`/api/history/default?module=${mod}&limit=${limit}`);
            if (res.ok) {
                const data = await res.json();
                if (data.today) state.calTodayStr = data.today;
                const map = new Map();
                (data.dates || []).forEach(d => {
                    if (d && d.date) map.set(d.date, Number(d.count || 0));
                });
                state.calAvailableDates = map;
                const defaultDate = data.default_date || state.calTodayStr || getIstTodayStr();

                if (data.tidb_enabled) {
                    applyHistoryPayload(data, defaultDate, defaultDate);
                    return;
                }
            }

            // Fallback to local SQLite latest if TiDB is not configured
            const fallbackRes = await fetch(`/api/latest?module=${mod}`);
            if (!fallbackRes.ok) return;
            const fb = await fallbackRes.json();
            if (fb.task_id && fb.shipments && fb.shipments.length > 0) {
                state.taskId = fb.task_id;
                state.shipments = fb.shipments;
                state.stats = fb.stats;
                state.filteredShipments = [...state.shipments];
                state.currentPage = 1;
                updateStatsUI();
                renderCurrentPage();
                exportBtn.disabled = false;
                clearAllBtn.disabled = false;
                startTrackingBtn.disabled = false;
                saveSessionState();
            } else {
                resetUploadSection();
            }
        } catch (e) {
            console.log('No previous data to restore from server for module:', getCurrentModule());
        }
    }

    // --- + New Batch Button (Clears workspace & resets calendar to Today without deleting TiDB history) ---
    if (newBatchBtn) {
        newBatchBtn.addEventListener('click', async () => {
            if (state.isTracking && state.taskId) {
                try {
                    await fetch('/api/track/cancel', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ task_id: state.taskId, module: getCurrentModule() })
                    });
                } catch (e) { /* ignore */ }
            }
            resetUploadSection();
            const today = state.calTodayStr || getIstTodayStr();
            state.calTodayStr = today;
            state.calSelectedStart = today;
            state.calSelectedEnd = today;
            state.calDraftStart = today;
            state.calDraftEnd = today;
            const [ty, tm] = today.split('-').map(Number);
            if (ty && tm) {
                state.calViewYear = ty;
                state.calViewMonth = tm - 1;
            }
            updateCalendarDisplayText();
            renderCustomCalendar();
            dropZone.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        });
    }

    // --- Custom Calendar Popover Events ---
    if (calTriggerBtn && customCalPopover) {
        calTriggerBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = customCalPopover.style.display === 'block';
            if (!isOpen) {
                state.calDraftStart = state.calSelectedStart || state.calTodayStr || getIstTodayStr();
                state.calDraftEnd = state.calSelectedEnd || state.calDraftStart;
                const [vy, vm] = state.calDraftEnd.split('-').map(Number);
                if (vy && vm) {
                    state.calViewYear = vy;
                    state.calViewMonth = vm - 1;
                }
                renderCustomCalendar();
                loadCalendarDates(false);
                customCalPopover.style.display = 'block';
            } else {
                customCalPopover.style.display = 'none';
            }
        });

        customCalPopover.addEventListener('click', (e) => {
            e.stopPropagation();
        });

        document.addEventListener('click', () => {
            if (customCalPopover.style.display === 'block') {
                customCalPopover.style.display = 'none';
            }
        });
    }

    if (calPrevMonthBtn) {
        calPrevMonthBtn.addEventListener('click', () => {
            state.calViewMonth -= 1;
            if (state.calViewMonth < 0) {
                state.calViewMonth = 11;
                state.calViewYear -= 1;
            }
            renderCustomCalendar();
        });
    }

    if (calNextMonthBtn) {
        calNextMonthBtn.addEventListener('click', () => {
            state.calViewMonth += 1;
            if (state.calViewMonth > 11) {
                state.calViewMonth = 0;
                state.calViewYear += 1;
            }
            renderCustomCalendar();
        });
    }

    if (calDaysGrid) {
        calDaysGrid.addEventListener('click', (e) => {
            const btn = e.target.closest('.cal-day[data-date]');
            if (!btn) return;
            const clicked = btn.getAttribute('data-date');
            if (!state.calDraftStart || (state.calDraftStart && state.calDraftEnd)) {
                state.calDraftStart = clicked;
                state.calDraftEnd = '';
            } else {
                if (clicked < state.calDraftStart) {
                    state.calDraftEnd = state.calDraftStart;
                    state.calDraftStart = clicked;
                } else {
                    state.calDraftEnd = clicked;
                }
            }
            renderCustomCalendar();
        });
    }

    if (calApplyBtn) {
        calApplyBtn.addEventListener('click', async () => {
            const s = state.calDraftStart || state.calSelectedStart || state.calTodayStr || getIstTodayStr();
            const e = state.calDraftEnd || s;
            if (customCalPopover) customCalPopover.style.display = 'none';
            await loadHistoryByRange(s, e);
        });
    }

    document.querySelectorAll('.cal-preset-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const preset = btn.getAttribute('data-preset');
            const todayStr = state.calTodayStr || getIstTodayStr();
            const [y, m, d] = todayStr.split('-').map(Number);
            const base = new Date(y, m - 1, d);
            const fmt = (dt) => {
                const yy = dt.getFullYear();
                const mm = String(dt.getMonth() + 1).padStart(2, '0');
                const dd = String(dt.getDate()).padStart(2, '0');
                return `${yy}-${mm}-${dd}`;
            };
            let s = todayStr;
            let e = todayStr;
            if (preset === 'yesterday') {
                base.setDate(base.getDate() - 1);
                s = fmt(base);
                e = s;
            } else if (preset === 'last7') {
                e = todayStr;
                base.setDate(base.getDate() - 6);
                s = fmt(base);
            } else if (preset === 'month') {
                e = todayStr;
                s = `${todayStr.slice(0, 8)}01`;
            }
            if (customCalPopover) customCalPopover.style.display = 'none';
            await loadHistoryByRange(s, e);
        });
    });

    // --- Universal Cross-Date AWB Search ---
    function closeUniversalModal() {
        if (univModal) univModal.style.display = 'none';
    }

    if (univModalClose) {
        univModalClose.addEventListener('click', closeUniversalModal);
    }
    if (univModal) {
        univModal.addEventListener('click', (e) => {
            if (e.target === univModal) closeUniversalModal();
        });
    }

    async function performUniversalSearch() {
        const q = (searchInput ? searchInput.value : '').trim();
        if (!q) {
            showAlert('Please enter an AWB number in the search bar to search across all saved dates.', 'warning', 'Empty Search');
            return;
        }
        if (!univModal || !univTableBody) return;

        univAwbTitle.textContent = q;
        univCountSubtitle.textContent = 'Searching all stored dates in TiDB...';
        univTableBody.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:24px;color:#64748b;">Searching across dates...</td></tr>`;
        univModal.style.display = 'flex';

        try {
            const res = await fetch(`/api/history/search?q=${encodeURIComponent(q)}&module=${getCurrentModule()}&limit=200`);
            if (!res.ok) throw new Error('Search failed');
            const data = await res.json();
            const results = data.results || [];
            univCountSubtitle.textContent = results.length > 0
                ? `Found ${results.length} sync record(s) across saved dates`
                : `No saved history records found for "${q}"`;

            if (results.length === 0) {
                univTableBody.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:28px;color:#64748b;">No records found in database for this AWB.</td></tr>`;
                return;
            }

            let html = '';
            results.forEach((row, idx) => {
                const statusLower = (row.status || '').toLowerCase();
                let badgeClass = 'badge-pending';
                if (statusLower === 'delivered') badgeClass = 'badge-delivered';
                else if (statusLower.includes('transit') || statusLower.includes('picked') || statusLower.includes('out for')) badgeClass = 'badge-transit';
                else if (statusLower.includes('fail') || statusLower.includes('error') || statusLower.includes('invalid') || statusLower.includes('not found') || statusLower.includes('exception')) badgeClass = 'badge-exception';

                html += `
                    <tr>
                        <td><strong>${escapeHtml(formatDateShort(row.sync_date))}</strong></td>
                        <td>#${escapeHtml(row.batch_seq || 1)}</td>
                        <td><span class="badge badge-pending" style="text-transform:uppercase;">${escapeHtml(row.module || '-')}</span></td>
                        <td>${escapeHtml(row.courier || '-')}</td>
                        <td><strong>${escapeHtml(row.tracking_number || '-')}</strong></td>
                        <td><span class="badge ${badgeClass}">${escapeHtml(row.status || 'Pending')}</span></td>
                        <td title="${escapeHtml(row.last_location || '-')}">${escapeHtml(row.last_location || '-')}</td>
                        <td>${escapeHtml(row.timestamp || '-')}</td>
                        <td>${escapeHtml(row.last_sync || '-')}</td>
                        <td style="text-align:center;">
                            <button type="button" class="btn btn-secondary univ-timeline-btn" data-idx="${idx}" style="padding:4px 10px;font-size:0.76rem;">
                                Timeline
                            </button>
                        </td>
                    </tr>
                `;
            });
            univTableBody.innerHTML = html;
            univTableBody.querySelectorAll('.univ-timeline-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    const row = results[Number(btn.getAttribute('data-idx'))];
                    if (row) openTimelineModal(row);
                });
            });
        } catch (err) {
            univCountSubtitle.textContent = 'Search error';
            univTableBody.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:24px;color:#ef4444;">${escapeHtml(err.message)}</td></tr>`;
        }
    }

    if (univSearchBtn) {
        univSearchBtn.addEventListener('click', performUniversalSearch);
    }
    if (searchInput) {
        searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                performUniversalSearch();
            }
        });
    }

    // --- TiDB Quota & Usage Stats Pill + Modal ---
    function formatCompactNumber(n) {
        const num = Number(n || 0);
        if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(2)}M`;
        if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
        return String(num);
    }

    async function loadTidbQuotaStats(forceRefresh = false) {
        if (!tidbQuotaPill) return;
        try {
            const url = forceRefresh ? '/api/db/stats?refresh=true' : '/api/db/stats';
            const res = await fetch(url);
            if (!res.ok) return;
            const data = await res.json();
            if (!data.tidb_enabled) {
                tidbQuotaPill.style.display = 'none';
                if (tidbDeleteBtn) tidbDeleteBtn.style.display = 'none';
                return;
            }
            tidbQuotaPill.style.display = 'inline-flex';
            if (tidbDeleteBtn) tidbDeleteBtn.style.display = 'inline-flex';
            const st = data.storage || {};
            const us = data.usage || {};
            const cl = data.cluster;
            const bl = data.billing;

            const usedMb = Number(st.used_mb || 0);
            const usedMibInt = Math.round(usedMb);
            const usedLabel = usedMibInt >= 1024
                ? `${(usedMb / 1024).toFixed(2)} GiB`
                : `${usedMibInt} MiB`;
            const remGib = Number(st.remaining_gib ?? 50).toFixed(2);
            if (statTidbSpace) statTidbSpace.textContent = usedLabel;
            if (statTidbWrites) statTidbWrites.textContent = formatCompactNumber(us.rows_written || 0);

            if (tidbClusterSubtitle) {
                if (cl) {
                    tidbClusterSubtitle.textContent = `${cl.display_name || 'TiDB'} • ${cl.service_plan || 'Starter'} • ${cl.state || 'ACTIVE'}${cl.region ? ' • ' + cl.region : ''}`;
                } else {
                    tidbClusterSubtitle.textContent = 'TiDB Starter PostgreSQL • Connected';
                }
            }

            if (tidbUsedLabel) {
                tidbUsedLabel.textContent = usedLabel === '0 MiB' && usedMb > 0
                    ? `0 MiB (${usedMb.toFixed(2)} MB)`
                    : usedLabel;
            }
            if (tidbLeftLabel) tidbLeftLabel.textContent = `${remGib} GiB Free`;
            if (tidbStorageBar) {
                const pct = Math.max(0, Math.min(100, Number(st.used_pct || 0)));
                tidbStorageBar.style.width = `${pct > 0 && pct < 1 ? 1 : pct}%`;
            }
            if (tidbTotalRows) tidbTotalRows.textContent = (st.total_saved_rows || 0).toLocaleString();
            if (tidbBillCost) {
                const total = bl ? Number(bl.running_total ?? bl.total_cost ?? 0).toFixed(2) : '0.00';
                tidbBillCost.textContent = `$${total}`;
            }

            document.querySelectorAll('.tidb-month-lbl').forEach(el => {
                el.textContent = us.usage_month || '-';
            });
            if (tidbRowsWritten) tidbRowsWritten.textContent = (us.rows_written || 0).toLocaleString();
            if (tidbMbWritten) tidbMbWritten.textContent = `${Number(us.mb_written || 0).toFixed(2)} MB`;
            if (tidbRowsRead) tidbRowsRead.textContent = (us.rows_read || 0).toLocaleString();
            if (tidbRowsDeleted) tidbRowsDeleted.textContent = (us.rows_deleted || 0).toLocaleString();
            if (tidbDbRequests) tidbDbRequests.textContent = (us.db_requests || 0).toLocaleString();
            if (tidbEstRu) tidbEstRu.textContent = `${formatCompactNumber(us.est_ru_used || 0)} / 500M`;
        } catch (e) {
            console.warn('TiDB stats load skipped:', e);
        }
    }

    if (tidbQuotaPill && tidbUsageModal) {
        tidbQuotaPill.addEventListener('click', () => {
            tidbUsageModal.style.display = 'flex';
            loadTidbQuotaStats(false);
        });
    }
    if (tidbModalClose && tidbUsageModal) {
        tidbModalClose.addEventListener('click', () => {
            tidbUsageModal.style.display = 'none';
        });
        tidbUsageModal.addEventListener('click', (e) => {
            if (e.target === tidbUsageModal) tidbUsageModal.style.display = 'none';
        });
    }
    if (tidbModalRefreshBtn) {
        tidbModalRefreshBtn.addEventListener('click', async () => {
            tidbModalRefreshBtn.disabled = true;
            tidbModalRefreshBtn.textContent = 'Refreshing...';
            await loadTidbQuotaStats(true);
            tidbModalRefreshBtn.disabled = false;
            tidbModalRefreshBtn.textContent = 'Refresh';
        });
    }

    // --- TiDB Custom Calendar Date-Wise Delete Modal ---
    const delCalState = {
        viewYear: new Date().getFullYear(),
        viewMonth: new Date().getMonth(),
        start: '',
        end: '',
        todayStr: '',
        datesMap: new Map() // date -> count
    };

    function getDeleteScopeModule() {
        const val = delScopeSelect ? delScopeSelect.value : 'current';
        return val === 'all' ? 'all' : getCurrentModule();
    }

    function countDeleteRowsInSelection(sDate, eDate) {
        if (!sDate) return 0;
        const e = eDate || sDate;
        let total = 0;
        delCalState.datesMap.forEach((cnt, dt) => {
            if (dt >= sDate && dt <= e) total += Number(cnt || 0);
        });
        return total;
    }

    function updateDeleteSummaryAndFooter() {
        const s = delCalState.start;
        const e = delCalState.end || s;
        if (delFromLabel) delFromLabel.textContent = s ? formatDateShort(s) : '-';
        if (delToLabel) delToLabel.textContent = e ? formatDateShort(e) : '-';

        const count = countDeleteRowsInSelection(s, e);
        if (delConfirmBox) delConfirmBox.style.display = 'none';
        if (delModalFooter) delModalFooter.style.display = 'flex';

        if (!s) {
            if (delSelectedSummary) delSelectedSummary.textContent = 'Select a single date or From–To range above.';
            if (delSubmitBtn) delSubmitBtn.disabled = true;
            return;
        }

        const rangeText = (s === e) ? formatDateShort(s) : `${formatDateShort(s)} - ${formatDateShort(e)}`;
        const scopeMod = getDeleteScopeModule();
        const scopeLabel = scopeMod === 'all' ? 'All Portals' : `${scopeMod.toUpperCase()} Portal`;

        if (delSelectedSummary) {
            delSelectedSummary.textContent = `${rangeText} (${scopeLabel}): ${count.toLocaleString()} row(s) found in TiDB`;
        }
        if (delSubmitBtn) {
            delSubmitBtn.disabled = count <= 0;
        }
    }

    function renderDeleteCalendar() {
        if (!delCalDaysGrid || !delCalMonthLabel) return;
        const y = delCalState.viewYear;
        const m = delCalState.viewMonth;
        const firstDay = new Date(y, m, 1);
        delCalMonthLabel.textContent = firstDay.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

        const startWeekday = firstDay.getDay();
        const daysInMonth = new Date(y, m + 1, 0).getDate();
        const today = delCalState.todayStr || state.calTodayStr || getIstTodayStr();
        const dStart = delCalState.start;
        const dEnd = delCalState.end || dStart;

        let html = '';
        for (let i = 0; i < startWeekday; i++) {
            html += `<button type="button" class="cal-day empty" disabled></button>`;
        }
        for (let day = 1; day <= daysInMonth; day++) {
            const mm = String(m + 1).padStart(2, '0');
            const dd = String(day).padStart(2, '0');
            const iso = `${y}-${mm}-${dd}`;
            const count = delCalState.datesMap.get(iso) || 0;

            const classes = ['cal-day'];
            if (iso === today) classes.push('is-today');
            if (count > 0) classes.push('has-data');
            if (dStart && (iso === dStart || iso === dEnd)) {
                classes.push('selected');
            } else if (dStart && dEnd && iso > dStart && iso < dEnd) {
                classes.push('in-range');
            }
            const title = count > 0 ? `${formatDateShort(iso)}: ${count} saved row(s)` : `${formatDateShort(iso)}: No saved rows`;
            html += `<button type="button" class="${classes.join(' ')}" data-del-date="${iso}" title="${title}">${day}</button>`;
        }
        delCalDaysGrid.innerHTML = html;
        updateDeleteSummaryAndFooter();
    }

    async function loadDeleteDates() {
        try {
            const mod = getDeleteScopeModule();
            const res = await fetch(`/api/history/dates?module=${encodeURIComponent(mod)}`);
            if (!res.ok) return;
            const info = await res.json();
            if (info.today) delCalState.todayStr = info.today;
            const map = new Map();
            (info.dates || []).forEach(d => {
                if (d && d.date) map.set(d.date, Number(d.count || 0));
            });
            delCalState.datesMap = map;
            renderDeleteCalendar();
        } catch (e) {
            console.warn('Delete calendar dates fetch failed:', e);
        }
    }

    function closeTidbDeleteModal() {
        if (tidbDeleteModal) tidbDeleteModal.style.display = 'none';
        if (delConfirmBox) delConfirmBox.style.display = 'none';
        if (delModalFooter) delModalFooter.style.display = 'flex';
    }

    if (tidbDeleteBtn && tidbDeleteModal) {
        tidbDeleteBtn.addEventListener('click', async () => {
            const baseDate = state.calSelectedEnd || state.calTodayStr || getIstTodayStr();
            const [by, bm] = baseDate.split('-').map(Number);
            if (by && bm) {
                delCalState.viewYear = by;
                delCalState.viewMonth = bm - 1;
            }
            delCalState.todayStr = state.calTodayStr || getIstTodayStr();
            delCalState.start = state.calSelectedStart || delCalState.todayStr;
            delCalState.end = state.calSelectedEnd || delCalState.start;
            tidbDeleteModal.style.display = 'flex';
            renderDeleteCalendar();
            await loadDeleteDates();
        });
    }

    if (tidbDelModalClose) tidbDelModalClose.addEventListener('click', closeTidbDeleteModal);
    if (tidbDeleteModal) {
        tidbDeleteModal.addEventListener('click', (e) => {
            if (e.target === tidbDeleteModal) closeTidbDeleteModal();
        });
    }

    if (delScopeSelect) {
        delScopeSelect.addEventListener('change', loadDeleteDates);
    }

    if (delCalPrevMonth) {
        delCalPrevMonth.addEventListener('click', () => {
            delCalState.viewMonth -= 1;
            if (delCalState.viewMonth < 0) {
                delCalState.viewMonth = 11;
                delCalState.viewYear -= 1;
            }
            renderDeleteCalendar();
        });
    }

    if (delCalNextMonth) {
        delCalNextMonth.addEventListener('click', () => {
            delCalState.viewMonth += 1;
            if (delCalState.viewMonth > 11) {
                delCalState.viewMonth = 0;
                delCalState.viewYear += 1;
            }
            renderDeleteCalendar();
        });
    }

    if (delCalDaysGrid) {
        delCalDaysGrid.addEventListener('click', (e) => {
            const btn = e.target.closest('.cal-day[data-del-date]');
            if (!btn) return;
            const clicked = btn.getAttribute('data-del-date');
            if (!delCalState.start || (delCalState.start && delCalState.end)) {
                delCalState.start = clicked;
                delCalState.end = '';
            } else {
                if (clicked < delCalState.start) {
                    delCalState.end = delCalState.start;
                    delCalState.start = clicked;
                } else {
                    delCalState.end = clicked;
                }
            }
            renderDeleteCalendar();
        });
    }

    document.querySelectorAll('.del-preset-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const preset = btn.getAttribute('data-preset');
            const todayStr = delCalState.todayStr || state.calTodayStr || getIstTodayStr();
            const [y, m, d] = todayStr.split('-').map(Number);
            const base = new Date(y, m - 1, d);
            const fmt = (dt) => `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`;
            let s = todayStr;
            let e = todayStr;
            if (preset === 'yesterday') {
                base.setDate(base.getDate() - 1);
                s = fmt(base);
                e = s;
            } else if (preset === 'last7') {
                e = todayStr;
                base.setDate(base.getDate() - 6);
                s = fmt(base);
            } else if (preset === 'month') {
                e = todayStr;
                s = `${todayStr.slice(0, 8)}01`;
            }
            delCalState.start = s;
            delCalState.end = e;
            const [ey, em] = e.split('-').map(Number);
            if (ey && em) {
                delCalState.viewYear = ey;
                delCalState.viewMonth = em - 1;
            }
            renderDeleteCalendar();
        });
    });

    if (delSubmitBtn) {
        delSubmitBtn.addEventListener('click', () => {
            const s = delCalState.start;
            const e = delCalState.end || s;
            const count = countDeleteRowsInSelection(s, e);
            if (!s || count <= 0) return;
            const rangeText = (s === e) ? formatDateShort(s) : `${formatDateShort(s)} - ${formatDateShort(e)}`;
            const mod = getDeleteScopeModule();
            const scopeLabel = mod === 'all' ? 'All Portals' : `${mod.toUpperCase()} Portal`;
            if (delConfirmMsg) {
                delConfirmMsg.textContent = `Permanently delete ${count.toLocaleString()} row(s) from TiDB for ${rangeText} (${scopeLabel})?`;
            }
            if (delModalFooter) delModalFooter.style.display = 'none';
            if (delConfirmBox) delConfirmBox.style.display = 'block';
        });
    }

    if (delConfirmCancel) {
        delConfirmCancel.addEventListener('click', () => {
            if (delConfirmBox) delConfirmBox.style.display = 'none';
            if (delModalFooter) delModalFooter.style.display = 'flex';
        });
    }

    if (delConfirmYes) {
        delConfirmYes.addEventListener('click', async () => {
            const s = delCalState.start;
            const e = delCalState.end || s;
            const mod = getDeleteScopeModule();
            if (!s) return;

            delConfirmYes.disabled = true;
            delConfirmYes.textContent = 'Deleting...';
            try {
                const res = await fetch('/api/db/delete-range', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ start_date: s, end_date: e, module: mod })
                });
                if (!res.ok) {
                    const err = await res.json().catch(() => ({}));
                    throw new Error(err.detail || 'Delete failed');
                }
                const out = await res.json();
                closeTidbDeleteModal();

                await Promise.all([
                    loadTidbQuotaStats(true),
                    loadCalendarDates(false)
                ]);

                const curStart = state.calSelectedStart;
                const curEnd = state.calSelectedEnd || curStart;
                if (curStart && !(curEnd < s || curStart > e)) {
                    await loadLatestData();
                }

                showAlert(
                    `Deleted ${Number(out.deleted_rows || 0).toLocaleString()} row(s) from TiDB for ${s === e ? formatDateShort(s) : `${formatDateShort(s)} - ${formatDateShort(e)}`}.`,
                    'success',
                    'TiDB Data Deleted'
                );
            } catch (err) {
                showAlert(`Error deleting TiDB data: ${err.message}`, 'error', 'Delete Failed');
            } finally {
                delConfirmYes.disabled = false;
                delConfirmYes.textContent = 'Yes, Delete Permanently';
            }
        });
    }

    // --- Quick Track Single AWB Handler ---
    const quickAwbInput = document.getElementById('quick-awb-input');
    const quickCourierSelect = document.getElementById('quick-courier-select');
    const quickTrackBtn = document.getElementById('quick-track-btn');

    quickTrackBtn.addEventListener('click', async () => {
        const awb = quickAwbInput.value.trim();
        const courier = quickCourierSelect.value;

        if (!awb) {
            alert('Please enter an AWB number.');
            return;
        }
        if (!courier) {
            alert('Please select a courier partner.');
            return;
        }

        const originalBtnHtml = quickTrackBtn.innerHTML;
        quickTrackBtn.innerHTML = `<span class="duo-spinner btn-duo-spinner"></span> Syncing...`;
        quickTrackBtn.disabled = true;

        const reqPayload = {
            tracking_number: awb,
            courier: courier,
            capture_screenshot: !!state.quickCaptureScreenshot,
            module: getCurrentModule()
        };
        console.log(`%c[QUICK TRACK REQUEST] >>> ${courier} | ${awb}`, 'color: #2563eb; font-weight: bold; font-size: 12px;', reqPayload);

        try {
            const res = await fetch('/api/track/query_single', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(reqPayload)
            });

            if (!res.ok) {
                const errData = await res.json();
                console.error(`%c[QUICK TRACK ERROR] <<< ${courier} | ${awb}`, 'color: #ef4444; font-weight: bold;', errData);
                throw new Error(errData.detail || 'Failed to query AWB');
            }

            const data = await res.json();
            console.log(`%c[QUICK TRACK RESPONSE] <<< ${courier} | ${awb}`, 'color: #16a34a; font-weight: bold; font-size: 12px;', data);

            currentSingleResult = data;

            // Update API Hits counter in state and UI
            state.stats.api_calls = data.api_calls;
            statApi.textContent = data.api_calls;

            // Clear inputs
            quickAwbInput.value = '';
            quickCourierSelect.value = '';
            const quickCourierLabel = document.getElementById('label-quick-courier');
            if (quickCourierLabel) quickCourierLabel.textContent = 'Select Courier';
            const menuQuickCourier = document.getElementById('menu-quick-courier');
            if (menuQuickCourier) {
                menuQuickCourier.querySelectorAll('.glass-dropdown-item').forEach(i => i.classList.remove('active'));
            }

            // Update shipment in table if present, or add to table so user can view/export/download screenshot
            const existingIdx = (state.shipments || []).findIndex(s => s.tracking_number === data.tracking_number);
            if (existingIdx !== -1) {
                state.shipments[existingIdx].status = data.status || state.shipments[existingIdx].status;
                state.shipments[existingIdx].last_location = data.last_location || state.shipments[existingIdx].last_location;
                state.shipments[existingIdx].timestamp = data.timestamp || state.shipments[existingIdx].timestamp;
                if (data.screenshot && data.screenshot !== '-') {
                    state.shipments[existingIdx].screenshot = data.screenshot;
                }
                if (data.events && data.events.length > 0) {
                    state.shipments[existingIdx].events = data.events;
                }
                state.shipments[existingIdx].last_sync = 'Just now';
                recalculateStats();
                applyFilters(false);
                saveSessionState();
            } else if (state.shipments && state.shipments.length > 0) {
                state.shipments.unshift({
                    channel: 'Quick Track',
                    seller_name: '-',
                    return_date: '-',
                    return_id: '-',
                    mp_date: '-',
                    days_left: '-',
                    invoice_no: '-',
                    order_id: '-',
                    item_sku: '-',
                    amt: '-',
                    tracking_number: data.tracking_number,
                    courier: data.courier,
                    platform_status: '-',
                    status: data.status,
                    last_location: data.last_location || 'Pending scan',
                    timestamp: data.timestamp || '-',
                    last_sync: 'Just now',
                    screenshot: data.screenshot || '-',
                    events: data.events || []
                });
                recalculateStats();
                applyFilters(false);
                saveSessionState();
            }
            updateDownloadImagesVisibility();

            // Populate and show Result Modal
            document.getElementById('res-awb').textContent = data.tracking_number;
            
            // Courier Badge
            const resCourier = document.getElementById('res-courier');
            resCourier.innerHTML = `<span class="courier-badge ${getCourierBadgeClass(data.courier)}">${data.courier}</span>`;
            
            // Status Badge
            const statusKey = data.status.toLowerCase().replace(/[\s_]+/g, '_');
            let badgeClass = 'badge-pending';
            if (statusKey === 'delivered') badgeClass = 'badge-delivered';
            else if (statusKey.includes('transit') || statusKey.includes('picked') || statusKey.includes('out_for')) badgeClass = 'badge-transit';
            else if (statusKey === 'exception' || statusKey.includes('fail') || statusKey.includes('error') || statusKey.includes('invalid') || statusKey.includes('not_found') || statusKey.includes('not found') || statusKey.includes('no_awb') || statusKey.includes('retry_needed')) badgeClass = 'badge-exception';
            
            const resStatus = document.getElementById('res-status');
            resStatus.innerHTML = `<span class="badge ${badgeClass}">${data.status}</span>`;
            
            document.getElementById('res-location').textContent = data.last_location || 'Pending scan';
            document.getElementById('res-timestamp').textContent = data.timestamp || '-';
            
            // Populate screenshot and preview image if available
            const resScreenshot = document.getElementById('res-screenshot');
            const previewRow = document.getElementById('res-screenshot-preview-row');
            const previewImg = document.getElementById('res-screenshot-img');
            
            const hasScreenshot = data.screenshot && data.screenshot !== '-';
            if (hasScreenshot) {
                const isHttp = data.screenshot.startsWith('http');
                const freshUrl = isHttp ? data.screenshot : `${data.screenshot.split('?')[0]}?t=${Date.now()}`;
                resScreenshot.innerHTML = `<a href="${freshUrl}" target="_blank" class="gallery-icon-link has-screenshot" title="View & Download Screenshot"><img src="/static/gallery_icon_blue.png?v=3.4.0" alt="Screenshot Available"></a>`;
                if (isHttp && data.screenshot.includes('/file/d/')) {
                    const fileId = data.screenshot.split('/file/d/')[1].split('/')[0];
                    previewImg.src = `https://lh3.googleusercontent.com/d/${fileId}`;
                } else {
                    previewImg.src = freshUrl;
                }
                previewRow.style.display = 'flex';
            } else {
                resScreenshot.innerHTML = `<span class="gallery-icon-link no-screenshot" title="No screenshot captured (Fast Track)"><img src="/static/gallery_icon_red.png?v=3.4.0" alt="No Screenshot"></span>`;
                previewImg.src = '';
                previewRow.style.display = 'none';
            }
            
            // Show modal
            resultModal.style.display = 'flex';
            lucide.createIcons();

        } catch (error) {
            showAlert(`Error: ${error.message}`, 'error', 'Tracking Error');
        } finally {
            quickTrackBtn.innerHTML = originalBtnHtml;
            quickTrackBtn.disabled = false;
        }
    });

    // Result Modal close handlers
    const resultModal = document.getElementById('result-modal');
    const resModalCloseX = document.getElementById('result-modal-close-x');
    const resModalCloseBtn = document.getElementById('result-modal-close-btn');

    function closeResultModal() {
        resultModal.style.display = 'none';
    }

    resModalCloseX.addEventListener('click', closeResultModal);
    resModalCloseBtn.addEventListener('click', closeResultModal);
    resultModal.addEventListener('click', (e) => {
        if (e.target === resultModal) {
            closeResultModal();
        }
    });

    if (resViewTimelineBtn) {
        resViewTimelineBtn.addEventListener('click', () => {
            if (currentSingleResult) {
                closeResultModal();
                openTimelineModal(currentSingleResult);
            }
        });
    }

    // --- Timeline Modal Handlers ---
    function closeTimelineModal() {
        if (timelineModal) timelineModal.style.display = 'none';
    }

    if (timelineModalCloseX) timelineModalCloseX.addEventListener('click', closeTimelineModal);
    if (timelineModalCloseBtn) timelineModalCloseBtn.addEventListener('click', closeTimelineModal);
    if (timelineModal) {
        timelineModal.addEventListener('click', (e) => {
            if (e.target === timelineModal) closeTimelineModal();
        });
    }

    async function openTimelineModal(item) {
        if (!timelineModal || !item) return;

        timelineSubtitle.textContent = `AWB: ${item.tracking_number} | Courier: ${item.courier}`;

        // Status badge
        const statusKey = (item.status || '').toLowerCase().replace(/[\s_]+/g, '_');
        let badgeClass = 'badge-pending';
        if (statusKey === 'delivered') badgeClass = 'badge-delivered';
        else if (['in_transit', 'in transit', 'picked_up', 'out_for_delivery', 'out for delivery', 'out_for_pickup'].includes(statusKey)) badgeClass = 'badge-transit';
        else if (statusKey === 'exception' || statusKey.includes('fail') || statusKey.includes('error') || statusKey.includes('invalid') || statusKey.includes('not_found') || statusKey.includes('not found') || statusKey.includes('no_awb') || statusKey.includes('retry_needed')) badgeClass = 'badge-exception';

        timelineStatusBadge.innerHTML = `<span class="badge ${badgeClass}">${item.status || 'Pending'}</span>`;
        timelineLocation.textContent = item.last_location || 'Pending scan';
        timelineTime.textContent = item.timestamp || '-';

        // Screenshot preview
        if (item.screenshot && item.screenshot !== '-') {
            timelineScreenshotBox.style.display = 'flex';
            timelineScreenshotLink.href = item.screenshot;
        } else {
            timelineScreenshotBox.style.display = 'none';
        }

        // Check if events are already available
        let events = item.events || [];
        if (!events || events.length === 0) {
            // Show loading in timeline
            timelineEventsList.innerHTML = `
                <div style="text-align: center; padding: 25px; color: var(--text-muted);">
                    <div><span class="duo-spinner modal-duo-spinner"></span></div>
                    <div style="margin-top: 8px; font-weight: 500;">Loading tracking journey...</div>
                </div>
            `;
            timelineModal.style.display = 'flex';

            try {
                const evUrl = item.db_id
                    ? `/api/track/events/${encodeURIComponent(item.tracking_number)}?db_id=${encodeURIComponent(item.db_id)}`
                    : `/api/track/events/${encodeURIComponent(item.tracking_number)}`;
                const res = await fetch(evUrl);
                if (res.ok) {
                    const data = await res.json();
                    events = data.events || [];
                    item.events = events;
                    if (data.status) item.status = data.status;
                    if (data.last_location) {
                        item.last_location = data.last_location;
                        timelineLocation.textContent = data.last_location;
                    }
                    if (data.timestamp) {
                        item.timestamp = data.timestamp;
                        timelineTime.textContent = data.timestamp;
                    }
                    if (data.screenshot && data.screenshot !== '-') {
                        item.screenshot = data.screenshot;
                        timelineScreenshotBox.style.display = 'flex';
                        timelineScreenshotLink.href = data.screenshot;
                    }
                }
            } catch (e) {
                console.warn('Failed to fetch events:', e);
            }
        }

        renderTimelineEvents(item, events);
        timelineModal.style.display = 'flex';
        lucide.createIcons();
    }

    function renderTimelineEvents(item, events) {
        if (!timelineEventsList) return;
        
        if (events && events.length > 0) {
            let html = '';
            events.forEach((ev, idx) => {
                const isLatest = idx === 0;
                html += `
                    <div class="timeline-event-item ${isLatest ? 'is-latest' : ''}">
                        <div class="timeline-event-dot">
                            ${isLatest ? '<i data-lucide="check" style="width:12px;height:12px;color:#fff;"></i>' : ''}
                        </div>
                        <div class="timeline-event-body">
                            <div class="timeline-event-title">${ev.status || 'Status Update'}</div>
                            <div class="timeline-event-meta">
                                <span><i data-lucide="clock" style="width:13px;height:13px;vertical-align:middle;"></i> ${ev.time || '-'}</span>
                                ${ev.location ? `<span class="timeline-event-location"><i data-lucide="map-pin" style="width:13px;height:13px;vertical-align:middle;"></i> ${ev.location}</span>` : ''}
                            </div>
                        </div>
                    </div>
                `;
            });
            timelineEventsList.innerHTML = html;
        } else {
            // Render single milestone card if no detailed checkpoints
            timelineEventsList.innerHTML = `
                <div class="timeline-event-item is-latest">
                    <div class="timeline-event-dot">
                        <i data-lucide="package" style="width:12px;height:12px;color:#fff;"></i>
                    </div>
                    <div class="timeline-event-body">
                        <div class="timeline-event-title">${item.status || 'Status Update'}</div>
                        <div class="timeline-event-meta">
                            <span><i data-lucide="clock" style="width:13px;height:13px;vertical-align:middle;"></i> ${item.timestamp || '-'}</span>
                            <span class="timeline-event-location"><i data-lucide="map-pin" style="width:13px;height:13px;vertical-align:middle;"></i> ${item.last_location || 'No scan records yet'}</span>
                        </div>
                    </div>
                </div>
            `;
        }
        lucide.createIcons();
    }

    // Floating Excel-like Dropdown logic
    let activeDropdown = null;

    document.addEventListener('click', (e) => {
        if (activeDropdown && !activeDropdown.contains(e.target) && !e.target.closest('.header-filter-btn')) {
            closeActiveDropdown();
        }
    });

    function closeActiveDropdown() {
        if (activeDropdown) {
            activeDropdown.remove();
            activeDropdown = null;
        }
    }

    // Setup Column Header Filter Triggers
    document.querySelectorAll('.header-filter-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const th = btn.closest('th');
            const colKey = th.getAttribute('data-col');
            
            if (activeDropdown && activeDropdown.getAttribute('data-col') === colKey) {
                closeActiveDropdown();
                return;
            }
            
            closeActiveDropdown();
            openFilterDropdown(btn, colKey);
        });
    });

    function openFilterDropdown(btn, colKey) {
        // Get all distinct values of this column from state.shipments
        let allValues = state.shipments.map(item => {
            let val = item[colKey] || '';
            if (colKey === 'screenshot') {
                return (item.screenshot && item.screenshot !== '-') ? 'Has Image' : 'No Image';
            } else if (colKey === 'invoice_no' || colKey === 'order_id' || colKey === 'item_sku' || colKey === 'amt' || colKey === 'platform_status' || colKey === 'channel' || colKey === 'seller_name' || colKey === 'return_date' || colKey === 'return_id' || colKey === 'mp_date' || colKey === 'days_left') {
                return val || '-';
            } else if (colKey === 'last_location') {
                return val || 'Pending scan';
            } else if (colKey === 'timestamp' || colKey === 'last_sync') {
                return val || '-';
            }
            return String(val).trim();
        });
        
        // Remove duplicates and sort
        let uniqueValues = [...new Set(allValues)].filter(v => v !== '').sort((a, b) => {
            if (a === '-' || a === 'Pending scan') return 1;
            if (b === '-' || b === 'Pending scan') return -1;
            return a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' });
        });
        
        // If no data
        if (uniqueValues.length === 0) {
            uniqueValues = ['No data'];
        }
        
        const activeSelections = state.activeColumnFilters[colKey] || [];
        
        const dropdown = document.createElement('div');
        dropdown.className = 'excel-filter-dropdown';
        dropdown.setAttribute('data-col', colKey);
        
        let dropdownHtml = `
            <div class="excel-filter-search-container">
                <input type="text" class="excel-filter-search" placeholder="Search values...">
            </div>
            <div class="excel-filter-list">
                <label class="excel-filter-item select-all-item">
                    <input type="checkbox" id="filter-select-all" ${activeSelections.length === 0 || activeSelections.length === uniqueValues.length ? 'checked' : ''}>
                    <span class="excel-filter-item-label" style="font-weight: 600;">(Select All)</span>
                </label>
        `;
        
        uniqueValues.forEach(val => {
            const isChecked = activeSelections.length === 0 || activeSelections.includes(val);
            dropdownHtml += `
                <label class="excel-filter-item val-item">
                    <input type="checkbox" class="excel-filter-val-cb" value="${val}" ${isChecked ? 'checked' : ''}>
                    <span class="excel-filter-item-label" title="${val}">${val}</span>
                </label>
            `;
        });
        
        dropdownHtml += `
            </div>
            <div class="excel-filter-actions">
                <button class="excel-filter-btn excel-filter-clear">Clear</button>
                <button class="excel-filter-btn excel-filter-apply">OK</button>
            </div>
        `;
        
        dropdown.innerHTML = dropdownHtml;
        document.body.appendChild(dropdown);
        activeDropdown = dropdown;
        
        // Position dropdown
        const btnRect = btn.getBoundingClientRect();
        const dropdownWidth = 250;
        let leftPos = btnRect.left + window.scrollX;
        if (leftPos + dropdownWidth > window.innerWidth) {
            leftPos = window.innerWidth - dropdownWidth - 10;
        }
        dropdown.style.top = `${btnRect.bottom + window.scrollY + 5}px`;
        dropdown.style.left = `${leftPos}px`;
        
        const searchInput = dropdown.querySelector('.excel-filter-search');
        const valItems = dropdown.querySelectorAll('.excel-filter-item.val-item');
        const selectAllCb = dropdown.querySelector('#filter-select-all');
        
        searchInput.focus();
        
        searchInput.addEventListener('input', () => {
            const query = searchInput.value.toLowerCase().trim();
            valItems.forEach(item => {
                const text = item.querySelector('.excel-filter-item-label').textContent.toLowerCase();
                if (text.includes(query)) {
                    item.style.display = 'flex';
                } else {
                    item.style.display = 'none';
                }
            });
        });
        
        selectAllCb.addEventListener('change', () => {
            const isChecked = selectAllCb.checked;
            valItems.forEach(item => {
                if (item.style.display !== 'none') {
                    item.querySelector('input').checked = isChecked;
                }
            });
        });
        
        dropdown.querySelectorAll('.excel-filter-val-cb').forEach(cb => {
            cb.addEventListener('change', () => {
                const visibleCbs = Array.from(dropdown.querySelectorAll('.excel-filter-val-cb')).filter(c => c.closest('.excel-filter-item').style.display !== 'none');
                const checkedVisible = visibleCbs.filter(c => c.checked);
                selectAllCb.checked = (checkedVisible.length === visibleCbs.length);
            });
        });
        
        dropdown.querySelector('.excel-filter-apply').addEventListener('click', () => {
            const checkedValues = Array.from(dropdown.querySelectorAll('.excel-filter-val-cb'))
                .filter(cb => cb.checked)
                .map(cb => cb.value);
                
            if (checkedValues.length === uniqueValues.length || checkedValues.length === 0) {
                state.activeColumnFilters[colKey] = [];
            } else {
                state.activeColumnFilters[colKey] = checkedValues;
            }
            
            closeActiveDropdown();
            applyFilters(true);
            saveSessionState();
        });
        
        dropdown.querySelector('.excel-filter-clear').addEventListener('click', () => {
            state.activeColumnFilters[colKey] = [];
            closeActiveDropdown();
            applyFilters(true);
            saveSessionState();
        });
    }

    // =========================================================================
    // Auth & Multi-Tenancy Portal Controller (Admin, Sale, Return)
    // =========================================================================
    const loginOverlay = document.getElementById('login-overlay');
    const loginForm = document.getElementById('login-form');
    const loginEmail = document.getElementById('login-email');
    const loginPassword = document.getElementById('login-password');
    const loginErrorMsg = document.getElementById('login-error-msg');
    const loginSubmitBtn = document.getElementById('login-submit-btn');
    const userRoleBadge = document.getElementById('user-role-badge');
    const userRolePill = document.getElementById('user-role-pill');
    const userEmailText = document.getElementById('user-email-text');
    const logoutBtn = document.getElementById('logout-btn');
    const adminModuleSwitcher = document.getElementById('admin-module-switcher');

    function updateAuthUI() {
        if (!currentUser) {
            if (loginOverlay) loginOverlay.style.display = 'flex';
            if (userRoleBadge) userRoleBadge.style.display = 'none';
            if (logoutBtn) logoutBtn.style.display = 'none';
            if (adminModuleSwitcher) adminModuleSwitcher.style.display = 'none';
        } else {
            if (loginOverlay) loginOverlay.style.display = 'none';
            if (userRoleBadge) {
                userRoleBadge.style.display = 'flex';
                const roleIcon = document.getElementById('user-role-icon');
                const roleText = document.getElementById('user-role-text');
                const role = currentUser.role || 'sale';

                if (userRolePill) {
                    userRolePill.className = `role-pill role-${role}`;
                }
                if (roleText) {
                    roleText.textContent = currentUser.name || role.toUpperCase();
                }
                if (roleIcon) {
                    let iconName = 'shield-check';
                    if (role === 'sale') iconName = 'shopping-bag';
                    else if (role === 'return') iconName = 'rotate-ccw';
                    roleIcon.setAttribute('data-lucide', iconName);
                }
                if (userEmailText) {
                    userEmailText.textContent = currentUser.username;
                }
            }
            if (logoutBtn) logoutBtn.style.display = 'inline-flex';

            // Show Admin Switcher only if Admin
            if (currentUser.role === 'admin') {
                if (adminModuleSwitcher) {
                    adminModuleSwitcher.style.display = 'flex';
                    updateAdminSwitcherButtons();
                }
            } else {
                if (adminModuleSwitcher) adminModuleSwitcher.style.display = 'none';
            }
        }
        if (window.lucide) window.lucide.createIcons();
    }

    function updateAdminSwitcherButtons() {
        if (!adminModuleSwitcher) return;
        const current = state.adminActiveModule || 'sale';
        adminModuleSwitcher.querySelectorAll('.admin-mod-btn').forEach(btn => {
            if (btn.getAttribute('data-mod') === current) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    }

    async function performLogin(username, password) {
        if (loginErrorMsg) loginErrorMsg.style.display = 'none';
        if (loginSubmitBtn) {
            loginSubmitBtn.disabled = true;
            loginSubmitBtn.innerHTML = 'Signing in...';
        }
        try {
            const res = await fetch('/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                throw new Error(err.detail || 'Invalid email or password. Please try again.');
            }
            const data = await res.json();
            currentUser = data.user;
            localStorage.setItem(AUTH_KEY, JSON.stringify(currentUser));
            updateAuthUI();

            // Load data for this user
            resetUploadSection();
            loadTidbQuotaStats(false);
            const hasSession = await restoreSessionState();
            if (!hasSession) {
                await loadLatestData();
            } else {
                loadCalendarDates(false);
            }
        } catch (err) {
            if (loginErrorMsg) {
                loginErrorMsg.textContent = err.message;
                loginErrorMsg.style.display = 'block';
            }
        } finally {
            if (loginSubmitBtn) {
                loginSubmitBtn.disabled = false;
                loginSubmitBtn.innerHTML = '<i data-lucide="log-in"></i> Sign In to Portal';
                if (window.lucide) window.lucide.createIcons();
            }
        }
    }

    if (loginForm) {
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const u = (loginEmail ? loginEmail.value : '').trim();
            const p = (loginPassword ? loginPassword.value : '').trim();
            if (u && p) {
                performLogin(u, p);
            }
        });
    }

    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            currentUser = null;
            localStorage.removeItem(AUTH_KEY);
            sessionStorage.clear();
            resetUploadSection();
            updateAuthUI();
            if (loginEmail) loginEmail.value = 'admin@brandcentral.in';
            if (loginPassword) loginPassword.value = '';
            document.querySelectorAll('.dept-tab-btn').forEach((b, idx) => {
                if (idx === 0) b.classList.add('active');
                else b.classList.remove('active');
            });
        });
    }

    // Department Selection Tabs (Sets Email & Role, requires typing password)
    document.querySelectorAll('.dept-tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.dept-tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const email = btn.getAttribute('data-email');
            if (loginEmail) loginEmail.value = email;
            if (loginPassword) {
                loginPassword.value = '';
                loginPassword.focus();
            }
            if (loginErrorMsg) loginErrorMsg.style.display = 'none';
        });
    });

    // Password Eye Visibility Toggle
    const togglePwdBtn = document.getElementById('toggle-pwd-btn');
    const togglePwdIcon = document.getElementById('toggle-pwd-icon');
    if (togglePwdBtn && loginPassword) {
        togglePwdBtn.addEventListener('click', () => {
            const isPwd = loginPassword.type === 'password';
            loginPassword.type = isPwd ? 'text' : 'password';
            if (togglePwdIcon) {
                togglePwdIcon.setAttribute('data-lucide', isPwd ? 'eye-off' : 'eye');
                if (window.lucide) window.lucide.createIcons();
            }
        });
    }

    // Admin module switcher buttons
    if (adminModuleSwitcher) {
        adminModuleSwitcher.querySelectorAll('.admin-mod-btn').forEach(btn => {
            btn.addEventListener('click', async () => {
                const targetMod = btn.getAttribute('data-mod');
                if (targetMod === state.adminActiveModule) return;
                state.adminActiveModule = targetMod;
                updateAdminSwitcherButtons();
                resetUploadSection();
                const hasSession = await restoreSessionState();
                if (!hasSession) {
                    await loadLatestData();
                } else {
                    loadCalendarDates(false);
                }
            });
        });
    }

    // Unassigned Courier Selection Modal Logic
    const unassignedCourierModal = document.getElementById('unassigned-courier-modal');
    const unassignedCountText = document.getElementById('unassigned-count-text');
    const modalSelectCourier = document.getElementById('modal-select-courier');
    const unassignedCancelBtn = document.getElementById('unassigned-cancel-btn');
    const unassignedApplyBtn = document.getElementById('unassigned-apply-btn');

    function showUnassignedCourierModal(count) {
        if (!unassignedCourierModal) return;
        if (unassignedCountText) unassignedCountText.textContent = count;
        unassignedCourierModal.style.display = 'flex';
        if (window.lucide) window.lucide.createIcons();
    }

    function closeUnassignedCourierModal() {
        if (!unassignedCourierModal) return;
        unassignedCourierModal.style.display = 'none';
    }

    if (unassignedCancelBtn) {
        unassignedCancelBtn.addEventListener('click', () => {
            closeUnassignedCourierModal();
        });
    }

    if (unassignedApplyBtn) {
        unassignedApplyBtn.addEventListener('click', async () => {
            const selectedCourier = modalSelectCourier ? modalSelectCourier.value : 'Delhivery';
            if (!state.taskId) {
                closeUnassignedCourierModal();
                return;
            }
            try {
                unassignedApplyBtn.disabled = true;
                const res = await fetch('/api/shipments/assign_courier', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        task_id: state.taskId,
                        courier: selectedCourier
                    })
                });
                if (res.ok) {
                    (state.shipments || []).forEach(s => {
                        if (s.courier === 'Unassigned' || !s.courier) {
                            s.courier = selectedCourier;
                        }
                    });
                    applyFilters(false);
                    recalculateStats();
                    saveSessionState();
                }
            } catch (err) {
                console.error('Error assigning courier:', err);
            } finally {
                unassignedApplyBtn.disabled = false;
                closeUnassignedCourierModal();
            }
        });
    }

    // Initialize State on Page Load (check authentication first)
    updateAuthUI();
    if (currentUser) {
        loadTidbQuotaStats(false);
        restoreSessionState().then(hasSession => {
            if (!hasSession) {
                loadLatestData();
            } else {
                loadCalendarDates(false);
            }
        });
    }
});
