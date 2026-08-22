/**
 * Data Redundancy Removal System - Enterprise Frontend Controller (SPA Architecture)
 * 
 * Manages view routing, REST API communication, real-time input validation, 30s health polling,
 * XSS-safe DOM rendering, modal inspection, and toast notifications.
 */

document.addEventListener('DOMContentLoaded', () => {
    // =========================================================================
    // STATE MANAGEMENT
    // =========================================================================
    const state = {
        activeView: 'dashboard',
        records: [],
        currentPage: 1,
        perPage: 10,
        totalPages: 1,
        totalRecords: 0,
        searchQuery: '',
        deptFilter: '',
        pendingRecordPayload: null, // Stores payload during possible duplicate override flow
        stats: null,
        healthTimer: null
    };

    // =========================================================================
    // DOM ELEMENT REFERENCES
    // =========================================================================
    const el = {
        // App Navigation & Shell
        appSidebar: document.getElementById('appSidebar'),
        mobileMenuBtn: document.getElementById('mobileMenuBtn'),
        breadcrumbCurrent: document.getElementById('breadcrumbCurrent'),
        globalSearchInput: document.getElementById('globalSearchInput'),
        headerHealthPill: document.getElementById('headerHealthPill'),
        headerHealthText: document.getElementById('headerHealthText'),
        btnOpenAddRecordModal: document.getElementById('btnOpenAddRecordModal'),
        
        // Navigation Buttons
        navItems: document.querySelectorAll('.nav-item'),

        // View Panes
        viewPanes: {
            dashboard: document.getElementById('view-dashboard'),
            records: document.getElementById('view-records'),
            redundancy: document.getElementById('view-redundancy'),
            logs: document.getElementById('view-logs'),
            analytics: document.getElementById('view-analytics'),
            settings: document.getElementById('view-settings')
        },

        // Dashboard Elements
        btnRefreshDashboard: document.getElementById('btnRefreshDashboard'),
        kpiTotalRecords: document.getElementById('kpiTotalRecords'),
        kpiUniqueRecords: document.getElementById('kpiUniqueRecords'),
        kpiPrevented: document.getElementById('kpiPrevented'),
        kpiPossible: document.getElementById('kpiPossible'),
        dashDistUnique: document.getElementById('dashDistUnique'),
        dashDistPrevented: document.getElementById('dashDistPrevented'),
        dashDistPossible: document.getElementById('dashDistPossible'),
        legendUniqueCount: document.getElementById('legendUniqueCount'),
        legendPreventedCount: document.getElementById('legendPreventedCount'),
        legendPossibleCount: document.getElementById('legendPossibleCount'),
        dashRecentLogsBody: document.getElementById('dashRecentLogsBody'),

        // Records View Elements
        btnRecordsAdd: document.getElementById('btnRecordsAdd'),
        recordsSearchInput: document.getElementById('recordsSearchInput'),
        recordsDeptFilter: document.getElementById('recordsDeptFilter'),
        recordsPerPage: document.getElementById('recordsPerPage'),
        recordsTableBody: document.getElementById('recordsTableBody'),
        recordsPaginationInfo: document.getElementById('recordsPaginationInfo'),
        recordsPageIndicator: document.getElementById('recordsPageIndicator'),
        btnPrevPage: document.getElementById('btnPrevPage'),
        btnNextPage: document.getElementById('btnNextPage'),

        // Redundancy Review View Elements
        reviewQueueCount: document.getElementById('reviewQueueCount'),
        reviewBlockedCount: document.getElementById('reviewBlockedCount'),
        redundancyLogsBody: document.getElementById('redundancyLogsBody'),

        // Activity Logs View Elements
        logsEventFilter: document.getElementById('logsEventFilter'),
        logsTableBody: document.getElementById('logsTableBody'),

        // Analytics Elements
        analyticsCleanRatio: document.getElementById('analyticsCleanRatio'),
        analyticsPreventedRatio: document.getElementById('analyticsPreventedRatio'),
        analyticsSummaryText: document.getElementById('analyticsSummaryText'),

        // Settings Elements
        btnCheckHealth: document.getElementById('btnCheckHealth'),
        healthDbState: document.getElementById('healthDbState'),

        // Modals
        modalAddRecord: document.getElementById('modalAddRecord'),
        formAddRecord: document.getElementById('formAddRecord'),
        addName: document.getElementById('addName'),
        addEmail: document.getElementById('addEmail'),
        addDept: document.getElementById('addDept'),
        errAddName: document.getElementById('errAddName'),
        errAddEmail: document.getElementById('errAddEmail'),
        errAddDept: document.getElementById('errAddDept'),
        btnSubmitAdd: document.getElementById('btnSubmitAdd'),
        addPreviewCard: document.getElementById('addPreviewCard'),
        addPreviewTitle: document.getElementById('addPreviewTitle'),
        addPreviewText: document.getElementById('addPreviewText'),

        modalDuplicateWarning: document.getElementById('modalDuplicateWarning'),
        dupModalMessage: document.getElementById('dupModalMessage'),
        dupIncName: document.getElementById('dupIncName'),
        dupIncEmail: document.getElementById('dupIncEmail'),
        dupIncDept: document.getElementById('dupIncDept'),
        dupMatchId: document.getElementById('dupMatchId'),
        dupExtName: document.getElementById('dupExtName'),
        dupExtEmail: document.getElementById('dupExtEmail'),
        dupExtDept: document.getElementById('dupExtDept'),
        dupSignalsList: document.getElementById('dupSignalsList'),
        btnConfirmForceSave: document.getElementById('btnConfirmForceSave'),

        modalEditRecord: document.getElementById('modalEditRecord'),
        formEditRecord: document.getElementById('formEditRecord'),
        editRecordId: document.getElementById('editRecordId'),
        editName: document.getElementById('editName'),
        editEmail: document.getElementById('editEmail'),
        editDept: document.getElementById('editDept'),
        errEditName: document.getElementById('errEditName'),
        errEditEmail: document.getElementById('errEditEmail'),
        errEditDept: document.getElementById('errEditDept'),

        toastContainer: document.getElementById('toastContainer')
    };

    // =========================================================================
    // INITIALIZATION & EVENT LISTENERS
    // =========================================================================
    init();

    function init() {
        setupNavigation();
        setupEventListeners();
        startHealthPolling();
        // Initial load of dashboard view data
        switchView('dashboard');
    }

    function setupNavigation() {
        el.navItems.forEach(item => {
            item.addEventListener('click', () => {
                const targetView = item.getAttribute('data-view');
                if (targetView) {
                    switchView(targetView);
                    // Close mobile sidebar on navigate
                    el.appSidebar.classList.remove('open');
                }
            });
        });

        // Delegate navigation buttons outside sidebar
        document.querySelectorAll('[data-view]').forEach(btn => {
            if (!btn.classList.contains('nav-item')) {
                btn.addEventListener('click', () => {
                    const targetView = btn.getAttribute('data-view');
                    if (targetView) switchView(targetView);
                });
            }
        });

        // Mobile drawer toggle
        if (el.mobileMenuBtn) {
            el.mobileMenuBtn.addEventListener('click', () => {
                el.appSidebar.classList.toggle('open');
            });
        }
    }

    function setupEventListeners() {
        // Global Header & Quick Actions
        el.btnOpenAddRecordModal.addEventListener('click', () => openModal(el.modalAddRecord));
        el.btnRecordsAdd.addEventListener('click', () => openModal(el.modalAddRecord));
        el.btnRefreshDashboard.addEventListener('click', () => fetchDashboardData());
        el.btnCheckHealth.addEventListener('click', () => fetchHealthStatus());

        // Global Search
        const handleSearch = debounce((query) => {
            state.searchQuery = query.trim();
            state.currentPage = 1;
            if (state.activeView !== 'records') {
                switchView('records');
            } else {
                fetchRecords();
            }
        }, 300);

        el.globalSearchInput.addEventListener('input', (e) => handleSearch(e.target.value));
        el.recordsSearchInput.addEventListener('input', (e) => handleSearch(e.target.value));

        // Records Table Filters & Pagination
        el.recordsDeptFilter.addEventListener('change', (e) => {
            state.deptFilter = e.target.value;
            state.currentPage = 1;
            fetchRecords();
        });

        el.recordsPerPage.addEventListener('change', (e) => {
            state.perPage = parseInt(e.target.value, 10);
            state.currentPage = 1;
            fetchRecords();
        });

        el.btnPrevPage.addEventListener('click', () => {
            if (state.currentPage > 1) {
                state.currentPage--;
                fetchRecords();
            }
        });

        el.btnNextPage.addEventListener('click', () => {
            if (state.currentPage < state.totalPages) {
                state.currentPage++;
                fetchRecords();
            }
        });

        // Activity Log Filter
        el.logsEventFilter.addEventListener('change', (e) => {
            fetchLogsView(e.target.value);
        });

        // Add Record Form & Classification Preview
        const previewDebounce = debounce(checkRedundancyPreview, 350);
        el.addName.addEventListener('input', () => { validateField('addName'); previewDebounce(); });
        el.addEmail.addEventListener('input', () => { validateField('addEmail'); previewDebounce(); });
        el.addDept.addEventListener('input', () => { validateField('addDept'); previewDebounce(); });
        el.formAddRecord.addEventListener('submit', handleAddRecordSubmit);

        // Edit Record Form
        el.formEditRecord.addEventListener('submit', handleEditRecordSubmit);

        // Possible Duplicate Override Button
        el.btnConfirmForceSave.addEventListener('click', () => {
            if (state.pendingRecordPayload) {
                submitRecordPayload(state.pendingRecordPayload, true);
                closeModal(el.modalDuplicateWarning);
            }
        });

        // Modal Close Handlers (Buttons & Backdrop)
        document.querySelectorAll('.closeModalBtn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const modal = e.target.closest('.modal-backdrop');
                if (modal) closeModal(modal);
            });
        });

        document.querySelectorAll('.modal-backdrop').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) closeModal(modal);
            });
        });

        // Keyboard Escape listener
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                document.querySelectorAll('.modal-backdrop.active').forEach(modal => closeModal(modal));
            }
        });
    }

    // =========================================================================
    // VIEW ROUTING & VIEW CONTROLLERS
    // =========================================================================
    function switchView(viewName) {
        if (!el.viewPanes[viewName]) return;

        state.activeView = viewName;

        // Update navigation active states
        el.navItems.forEach(item => {
            const matches = item.getAttribute('data-view') === viewName;
            item.classList.toggle('active', matches);
        });

        // Update view visibility
        Object.keys(el.viewPanes).forEach(name => {
            el.viewPanes[name].classList.toggle('active', name === viewName);
        });

        // Update Breadcrumb context text
        const titleMap = {
            dashboard: 'Dashboard',
            records: 'Records',
            redundancy: 'Redundancy Review',
            logs: 'Activity Log',
            analytics: 'Analytics',
            settings: 'Settings & Health'
        };
        el.breadcrumbCurrent.textContent = titleMap[viewName] || 'Console';

        // Load view-specific data
        if (viewName === 'dashboard') fetchDashboardData();
        if (viewName === 'records') fetchRecords();
        if (viewName === 'redundancy') fetchRedundancyView();
        if (viewName === 'logs') fetchLogsView();
        if (viewName === 'analytics') fetchAnalyticsView();
        if (viewName === 'settings') fetchHealthStatus();
    }

    // =========================================================================
    // API CALLS & DATA FETCHING
    // =========================================================================
    async function fetchDashboardData() {
        await Promise.all([
            fetchStats(),
            fetchRecentLogs()
        ]);
    }

    async function fetchStats() {
        try {
            const response = await fetch('/api/stats');
            const result = await response.json();

            if (result.status === 'success') {
                state.stats = result.data;
                renderKPIs(result.data);
                renderDistributionChart(result.data);
            }
        } catch (err) {
            console.error('Failed to fetch stats:', err);
            showToast('Failed to load dashboard metrics.', 'error');
        }
    }

    async function fetchRecentLogs() {
        try {
            const response = await fetch('/api/logs?page=1&per_page=5');
            const result = await response.json();

            if (result.status === 'success') {
                renderRecentLogs(result.data);
            }
        } catch (err) {
            console.error('Failed to fetch recent logs:', err);
        }
    }

    async function fetchRecords() {
        try {
            const url = new URL('/api/records', window.location.origin);
            url.searchParams.append('page', state.currentPage);
            url.searchParams.append('per_page', state.perPage);
            if (state.searchQuery) url.searchParams.append('q', state.searchQuery);
            if (state.deptFilter) url.searchParams.append('department', state.deptFilter);

            const response = await fetch(url);
            const result = await response.json();

            if (result.status === 'success') {
                state.records = result.data;
                const p = result.pagination;
                state.currentPage = p.page;
                state.totalPages = p.total_pages;
                state.totalRecords = p.total_records;

                renderRecordsTable(result.data);
                updatePaginationUI(p);
                populateDepartmentFilterOptions(result.data);
            }
        } catch (err) {
            console.error('Failed to fetch records:', err);
            showToast('Failed to load records.', 'error');
        }
    }

    async function checkRedundancyPreview() {
        const payload = {
            name: el.addName.value.trim(),
            email: el.addEmail.value.trim(),
            department: el.addDept.value.trim()
        };

        if (!payload.name || !payload.email || !payload.department) {
            el.addPreviewCard.style.display = 'none';
            return;
        }

        try {
            const response = await fetch('/api/check-redundancy', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const result = await response.json();
            if (result.status === 'success') {
                renderFormPreview(result.classification);
            } else {
                el.addPreviewCard.style.display = 'none';
            }
        } catch (err) {
            el.addPreviewCard.style.display = 'none';
        }
    }

    async function handleAddRecordSubmit(e) {
        e.preventDefault();

        const vName = validateField('addName');
        const vEmail = validateField('addEmail');
        const vDept = validateField('addDept');

        if (!vName || !vEmail || !vDept) {
            showToast('Please correct input validation errors.', 'warning');
            return;
        }

        const payload = {
            name: el.addName.value.trim(),
            email: el.addEmail.value.trim(),
            department: el.addDept.value.trim()
        };

        await submitRecordPayload(payload, false);
    }

    async function submitRecordPayload(payload, force = false) {
        payload.force = force;
        el.btnSubmitAdd.disabled = true;

        try {
            const response = await fetch('/api/records', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const result = await response.json();
            el.btnSubmitAdd.disabled = false;

            if (response.status === 201 && result.status === 'success') {
                showToast('Record verified and inserted successfully!', 'success');
                resetAddForm();
                closeModal(el.modalAddRecord);
                fetchDashboardData();
                if (state.activeView === 'records') fetchRecords();
            } else if (response.status === 409 || result.status === 'redundant') {
                showToast('Insertion Rejected: Exact duplicate record detected.', 'error');
            } else if (result.status === 'possible_duplicate' && result.requires_override) {
                state.pendingRecordPayload = payload;
                showDuplicateWarningModal(payload, result.classification);
            } else if (response.status === 400 && result.errors) {
                applyServerErrors(result.errors);
                showToast('Validation failed.', 'error');
            } else {
                showToast(result.message || 'Error occurred while saving record.', 'error');
            }
        } catch (err) {
            el.btnSubmitAdd.disabled = false;
            console.error('Submit record error:', err);
            showToast('Server communication failure.', 'error');
        }
    }

    async function handleEditRecordSubmit(e) {
        e.preventDefault();
        const recordId = el.editRecordId.value;
        const payload = {
            name: el.editName.value.trim(),
            email: el.editEmail.value.trim(),
            department: el.editDept.value.trim()
        };

        try {
            const response = await fetch(`/api/records/${recordId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const result = await response.json();
            if (response.status === 200 && result.status === 'success') {
                showToast('Record updated successfully!', 'success');
                closeModal(el.modalEditRecord);
                fetchDashboardData();
                fetchRecords();
            } else {
                showToast(result.message || 'Update failed.', 'error');
            }
        } catch (err) {
            console.error('Edit error:', err);
            showToast('Failed to update record.', 'error');
        }
    }

    async function deleteRecordItem(id, name) {
        if (!confirm(`Are you sure you want to delete record #${id} ('${name}')?`)) {
            return;
        }

        try {
            const response = await fetch(`/api/records/${id}`, {
                method: 'DELETE'
            });
            const result = await response.json();

            if (result.status === 'success') {
                showToast(`Record #${id} deleted.`, 'success');
                fetchDashboardData();
                fetchRecords();
            } else {
                showToast(result.message || 'Delete failed.', 'error');
            }
        } catch (err) {
            console.error('Delete error:', err);
            showToast('Failed to delete record.', 'error');
        }
    }

    async function fetchRedundancyView() {
        try {
            const response = await fetch('/api/logs?page=1&per_page=30');
            const result = await response.json();

            if (result.status === 'success') {
                const logs = result.data;
                const flagged = logs.filter(l => l.event_type.includes('POSSIBLE') || l.event_type.includes('REDUNDANT'));
                renderRedundancyLogs(flagged);
                el.reviewQueueCount.textContent = logs.filter(l => l.event_type === 'POSSIBLE_DUPLICATE_FLAGGED').length;
                el.reviewBlockedCount.textContent = logs.filter(l => l.event_type === 'REDUNDANT_REJECTED').length;
            }
        } catch (err) {
            console.error('Failed to fetch redundancy view logs:', err);
        }
    }

    async function fetchLogsView(eventFilter = '') {
        try {
            const response = await fetch('/api/logs?page=1&per_page=50');
            const result = await response.json();

            if (result.status === 'success') {
                let logs = result.data;
                if (eventFilter) {
                    logs = logs.filter(l => l.event_type === eventFilter);
                }
                renderFullLogsTable(logs);
            }
        } catch (err) {
            console.error('Failed to fetch audit logs:', err);
        }
    }

    async function fetchAnalyticsView() {
        if (!state.stats) await fetchStats();
        if (state.stats) {
            const total = state.stats.total_records || 0;
            const unique = state.stats.unique_records || 0;
            const prevented = state.stats.prevented_duplicates || 0;

            const cleanRatio = total > 0 ? ((unique / total) * 100).toFixed(1) : 100;
            const preventedRatio = (total + prevented) > 0 ? ((prevented / (total + prevented)) * 100).toFixed(1) : 0;

            el.analyticsCleanRatio.textContent = `${cleanRatio}%`;
            el.analyticsPreventedRatio.textContent = `${preventedRatio}%`;

            if (total === 0) {
                el.analyticsSummaryText.textContent = 'No records currently stored. Add entries to compute real-time dataset metrics.';
            } else {
                el.analyticsSummaryText.textContent = `The database contains ${total} active records with ${prevented} duplicate insertions automatically prevented by the redundancy classification engine.`;
            }
        }
    }

    async function fetchHealthStatus() {
        try {
            const response = await fetch('/api/health');
            const result = await response.json();

            if (result.status === 'healthy') {
                updateHealthUI(true, 'Operational');
            } else {
                updateHealthUI(false, 'Unavailable');
            }
        } catch (err) {
            updateHealthUI(false, 'Disconnected');
        }
    }

    function startHealthPolling() {
        // Initial health check
        fetchHealthStatus();

        // Single non-disruptive 30s interval
        if (state.healthTimer) clearInterval(state.healthTimer);
        state.healthTimer = setInterval(fetchHealthStatus, 30000);
    }

    function updateHealthUI(isHealthy, text) {
        el.headerHealthPill.className = `health-pill ${isHealthy ? '' : 'unhealthy'}`;
        el.headerHealthText.textContent = text;
        if (el.healthDbState) {
            el.healthDbState.textContent = isHealthy ? 'Connected (SELECT 1 Verified)' : 'Disconnected';
            el.healthDbState.style.color = isHealthy ? 'var(--color-success)' : 'var(--color-danger)';
        }
    }

    // =========================================================================
    // RENDERING & HELPERS
    // =========================================================================
    function renderKPIs(data) {
        el.kpiTotalRecords.textContent = data.total_records;
        el.kpiUniqueRecords.textContent = data.unique_records;
        el.kpiPrevented.textContent = data.prevented_duplicates;
        el.kpiPossible.textContent = data.possible_duplicates_detected;
    }

    function renderDistributionChart(data) {
        const unique = data.unique_records || 0;
        const prevented = data.prevented_duplicates || 0;
        const possible = data.possible_duplicates_detected || 0;
        const totalSum = unique + prevented + possible;

        if (totalSum === 0) {
            el.dashDistUnique.style.width = '100%';
            el.dashDistPrevented.style.width = '0%';
            el.dashDistPossible.style.width = '0%';
        } else {
            el.dashDistUnique.style.width = `${(unique / totalSum) * 100}%`;
            el.dashDistPrevented.style.width = `${(prevented / totalSum) * 100}%`;
            el.dashDistPossible.style.width = `${(possible / totalSum) * 100}%`;
        }

        el.legendUniqueCount.textContent = unique;
        el.legendPreventedCount.textContent = prevented;
        el.legendPossibleCount.textContent = possible;
    }

    function renderRecentLogs(logs) {
        if (!logs || logs.length === 0) {
            el.dashRecentLogsBody.innerHTML = '<tr><td colspan="4" class="empty-state">No recent activity logged.</td></tr>';
            return;
        }

        el.dashRecentLogsBody.innerHTML = logs.map(l => `
            <tr>
                <td><small style="color: var(--color-text-muted);">${new Date(l.timestamp).toLocaleString()}</small></td>
                <td><span class="badge ${getEventBadgeClass(l.event_type)}">${escapeHtml(l.event_type)}</span></td>
                <td>${escapeHtml(l.description)}</td>
                <td>${l.record_id ? '#' + l.record_id : '-'}</td>
            </tr>
        `).join('');
    }

    function renderRecordsTable(records) {
        if (!records || records.length === 0) {
            el.recordsTableBody.innerHTML = '<tr><td colspan="7" class="empty-state">No records found matching query criteria.</td></tr>';
            return;
        }

        el.recordsTableBody.innerHTML = records.map(r => `
            <tr>
                <td><strong>#${r.id}</strong></td>
                <td>${escapeHtml(r.name)}</td>
                <td><span style="color: var(--color-accent-blue);">${escapeHtml(r.email)}</span></td>
                <td>${escapeHtml(r.department)}</td>
                <td><span class="badge badge-unique">UNIQUE</span></td>
                <td><small style="color: var(--color-text-muted);">${new Date(r.created_at).toLocaleString()}</small></td>
                <td>
                    <div style="display: flex; gap: 6px;">
                        <button class="btn btn-secondary btn-sm btn-edit-record" data-id="${r.id}" title="Edit Record">Edit</button>
                        <button class="btn btn-danger btn-sm btn-delete-record" data-id="${r.id}" data-name="${escapeHtml(r.name)}" title="Delete Record">Delete</button>
                    </div>
                </td>
            </tr>
        `).join('');

        // Attach action events
        document.querySelectorAll('.btn-edit-record').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const id = e.currentTarget.getAttribute('data-id');
                const rec = state.records.find(r => r.id == id);
                if (rec) openEditModal(rec);
            });
        });

        document.querySelectorAll('.btn-delete-record').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const id = e.currentTarget.getAttribute('data-id');
                const name = e.currentTarget.getAttribute('data-name');
                deleteRecordItem(id, name);
            });
        });
    }

    function renderRedundancyLogs(logs) {
        if (!logs || logs.length === 0) {
            el.redundancyLogsBody.innerHTML = '<tr><td colspan="3" class="empty-state">No redundancy warnings logged.</td></tr>';
            return;
        }

        el.redundancyLogsBody.innerHTML = logs.map(l => `
            <tr>
                <td><small style="color: var(--color-text-muted);">${new Date(l.timestamp).toLocaleString()}</small></td>
                <td><span class="badge ${getEventBadgeClass(l.event_type)}">${escapeHtml(l.event_type)}</span></td>
                <td>${escapeHtml(l.description)}</td>
            </tr>
        `).join('');
    }

    function renderFullLogsTable(logs) {
        if (!logs || logs.length === 0) {
            el.logsTableBody.innerHTML = '<tr><td colspan="4" class="empty-state">No audit logs found.</td></tr>';
            return;
        }

        el.logsTableBody.innerHTML = logs.map(l => `
            <tr>
                <td><small style="color: var(--color-text-muted);">${new Date(l.timestamp).toLocaleString()}</small></td>
                <td><span class="badge ${getEventBadgeClass(l.event_type)}">${escapeHtml(l.event_type)}</span></td>
                <td>${escapeHtml(l.description)}</td>
                <td>${l.record_id ? '#' + l.record_id : '-'}</td>
            </tr>
        `).join('');
    }

    function renderFormPreview(cls) {
        if (!cls) return;
        const code = cls.classification;
        el.addPreviewCard.className = `preview-card ${code.toLowerCase().replace('_', '')}`;
        el.addPreviewCard.style.display = 'block';

        el.addPreviewTitle.textContent = `Status: ${cls.status_message || code}`;
        el.addPreviewText.textContent = cls.description || '';
    }

    function showDuplicateWarningModal(incoming, cls) {
        el.dupIncName.textContent = incoming.name;
        el.dupIncEmail.textContent = incoming.email;
        el.dupIncDept.textContent = incoming.department;

        const matched = cls.matched_record || {};
        el.dupMatchId.textContent = `#${matched.id || cls.matched_record_id || '--'}`;
        el.dupExtName.textContent = matched.name || '-';
        el.dupExtEmail.textContent = matched.email || '-';
        el.dupExtDept.textContent = matched.department || '-';

        el.dupModalMessage.textContent = cls.description || 'Incoming entry is very similar to an existing record.';

        // Render Explainable Signals List
        const sim = cls.similarity || {};
        const reasons = cls.reasons || [];
        let html = reasons.map(r => `<li>${escapeHtml(r)}</li>`).join('');
        html += `<li style="margin-top: 6px; color: var(--color-accent-blue);"><strong>Signal Similarity Scores:</strong> Email: ${(sim.email * 100 || 0).toFixed(0)}%, Name: ${(sim.name * 100 || 0).toFixed(0)}%, Dept: ${(sim.department * 100 || 0).toFixed(0)}%</li>`;
        el.dupSignalsList.innerHTML = html;

        openModal(el.modalDuplicateWarning);
    }

    function openEditModal(rec) {
        el.editRecordId.value = rec.id;
        el.editName.value = rec.name;
        el.editEmail.value = rec.email;
        el.editDept.value = rec.department;
        openModal(el.modalEditRecord);
    }

    function updatePaginationUI(p) {
        el.recordsPaginationInfo.textContent = `Showing ${state.records.length} of ${p.total_records} records`;
        el.recordsPageIndicator.textContent = `Page ${p.page} of ${p.total_pages}`;
        el.btnPrevPage.disabled = !p.has_prev;
        el.btnNextPage.disabled = !p.has_next;
    }

    function populateDepartmentFilterOptions(records) {
        const depts = new Set(records.map(r => r.department).filter(Boolean));
        const currentVal = el.recordsDeptFilter.value;
        let html = '<option value="">All Departments</option>';
        depts.forEach(d => {
            const selected = d === currentVal ? 'selected' : '';
            html += `<option value="${escapeHtml(d)}" ${selected}>${escapeHtml(d)}</option>`;
        });
        el.recordsDeptFilter.innerHTML = html;
    }

    function getEventBadgeClass(type) {
        if (type === 'INSERT') return 'badge-unique';
        if (type.includes('REDUNDANT')) return 'badge-redundant';
        if (type.includes('POSSIBLE')) return 'badge-possible';
        return 'badge-neutral';
    }

    function openModal(modal) {
        if (modal) modal.classList.add('active');
    }

    function closeModal(modal) {
        if (modal) modal.classList.remove('active');
    }

    function resetAddForm() {
        el.formAddRecord.reset();
        el.errAddName.textContent = '';
        el.errAddEmail.textContent = '';
        el.errAddDept.textContent = '';
        el.addPreviewCard.style.display = 'none';
    }

    function validateField(fieldId) {
        if (fieldId === 'addName') {
            const val = el.addName.value.trim();
            if (!val) { el.errAddName.textContent = 'Name is required.'; return false; }
            if (val.length < 3) { el.errAddName.textContent = 'Name must be at least 3 characters.'; return false; }
            el.errAddName.textContent = ''; return true;
        }
        if (fieldId === 'addEmail') {
            const val = el.addEmail.value.trim();
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!val) { el.errAddEmail.textContent = 'Email is required.'; return false; }
            if (!emailRegex.test(val)) { el.errAddEmail.textContent = 'Valid email address required.'; return false; }
            el.errAddEmail.textContent = ''; return true;
        }
        if (fieldId === 'addDept') {
            const val = el.addDept.value.trim();
            if (!val) { el.errAddDept.textContent = 'Department is required.'; return false; }
            el.errAddDept.textContent = ''; return true;
        }
        return true;
    }

    function applyServerErrors(errs) {
        if (errs.name) el.errAddName.textContent = errs.name;
        if (errs.email) el.errAddEmail.textContent = errs.email;
        if (errs.department) el.errAddDept.textContent = errs.department;
    }

    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        el.toastContainer.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 200);
        }, 3500);
    }

    function escapeHtml(str) {
        if (!str) return '';
        return String(str).replace(/[&<>"']/g, m => {
            const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
            return map[m];
        });
    }

    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
});
