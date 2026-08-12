/**
 * Data Redundancy Removal System - Frontend Application Controller.
 * 
 * Manages API calls, real-time input validation, modal popups, dynamic table rendering,
 * search filtering, pagination, live metrics, and toast notifications.
 */

document.addEventListener('DOMContentLoaded', () => {
    // State Management
    const state = {
        records: [],
        currentPage: 1,
        perPage: 10,
        totalPages: 1,
        totalRecords: 0,
        searchQuery: '',
        pendingRecord: null, // Holds incoming payload for Possible Duplicate override confirmation
        isEditing: false
    };

    // DOM Elements
    const elements = {
        // Form & Inputs
        recordForm: document.getElementById('recordForm'),
        inputName: document.getElementById('inputName'),
        inputEmail: document.getElementById('inputEmail'),
        inputDepartment: document.getElementById('inputDepartment'),
        btnSubmitRecord: document.getElementById('btnSubmitRecord'),
        btnResetForm: document.getElementById('btnResetForm'),
        
        // Form Errors & Preview
        errorName: document.getElementById('errorName'),
        errorEmail: document.getElementById('errorEmail'),
        errorDepartment: document.getElementById('errorDepartment'),
        previewBox: document.getElementById('previewBox'),
        previewIcon: document.getElementById('previewIcon'),
        previewTitle: document.getElementById('previewTitle'),
        previewText: document.getElementById('previewText'),

        // Stats
        statTotalRecords: document.getElementById('statTotalRecords'),
        statUniqueRecords: document.getElementById('statUniqueRecords'),
        statPrevented: document.getElementById('statPrevented'),
        statPossibleDups: document.getElementById('statPossibleDups'),

        // Table & Search
        recordsTableBody: document.getElementById('recordsTableBody'),
        searchInput: document.getElementById('searchInput'),
        btnClearSearch: document.getElementById('btnClearSearch'),
        perPageSelect: document.getElementById('perPageSelect'),
        paginationInfo: document.getElementById('paginationInfo'),
        pageIndicator: document.getElementById('pageIndicator'),
        btnPrevPage: document.getElementById('btnPrevPage'),
        btnNextPage: document.getElementById('btnNextPage'),

        // Duplicate Warning Modal
        duplicateModal: document.getElementById('duplicateModal'),
        dupModalReason: document.getElementById('dupModalReason'),
        dupSimilarityBadge: document.getElementById('dupSimilarityBadge'),
        dupIncomingName: document.getElementById('dupIncomingName'),
        dupIncomingEmail: document.getElementById('dupIncomingEmail'),
        dupIncomingDept: document.getElementById('dupIncomingDept'),
        dupExistingId: document.getElementById('dupExistingId'),
        dupExistingName: document.getElementById('dupExistingName'),
        dupExistingEmail: document.getElementById('dupExistingEmail'),
        dupExistingDept: document.getElementById('dupExistingDept'),
        btnForceSave: document.getElementById('btnForceSave'),
        btnCancelDup: document.getElementById('btnCancelDup'),

        // Edit Modal
        editModal: document.getElementById('editModal'),
        editForm: document.getElementById('editForm'),
        editRecordId: document.getElementById('editRecordId'),
        editName: document.getElementById('editName'),
        editEmail: document.getElementById('editEmail'),
        editDepartment: document.getElementById('editDepartment'),

        // Logs Modal
        logsModal: document.getElementById('logsModal'),
        btnViewLogs: document.getElementById('btnViewLogs'),
        logsTableBody: document.getElementById('logsTableBody'),

        // Toast Container
        toastContainer: document.getElementById('toastContainer')
    };

    // ==========================================
    // INITIALIZATION & EVENT LISTENERS
    // ==========================================
    init();

    function init() {
        fetchDashboardStats();
        fetchRecords();
        setupEventListeners();
    }

    function setupEventListeners() {
        // Record Form Submit
        elements.recordForm.addEventListener('submit', handleFormSubmit);
        elements.btnResetForm.addEventListener('click', resetForm);

        // Real-time Validation & Classification Preview
        const debouncePreview = debounce(checkRedundancyPreview, 400);
        elements.inputName.addEventListener('input', () => { validateField('name'); debouncePreview(); });
        elements.inputEmail.addEventListener('input', () => { validateField('email'); debouncePreview(); });
        elements.inputDepartment.addEventListener('input', () => { validateField('department'); debouncePreview(); });

        // Search & Filter Listeners
        elements.searchInput.addEventListener('input', debounce((e) => {
            state.searchQuery = e.target.value.trim();
            state.currentPage = 1;
            elements.btnClearSearch.classList.toggle('hidden', !state.searchQuery);
            fetchRecords();
        }, 300));

        elements.btnClearSearch.addEventListener('click', () => {
            elements.searchInput.value = '';
            state.searchQuery = '';
            state.currentPage = 1;
            elements.btnClearSearch.classList.add('hidden');
            fetchRecords();
        });

        elements.perPageSelect.addEventListener('change', (e) => {
            state.perPage = parseInt(e.target.value);
            state.currentPage = 1;
            fetchRecords();
        });

        // Pagination Buttons
        elements.btnPrevPage.addEventListener('click', () => {
            if (state.currentPage > 1) {
                state.currentPage--;
                fetchRecords();
            }
        });

        elements.btnNextPage.addEventListener('click', () => {
            if (state.currentPage < state.totalPages) {
                state.currentPage++;
                fetchRecords();
            }
        });

        // Modal Action Handlers
        elements.btnForceSave.addEventListener('click', () => {
            if (state.pendingRecord) {
                saveRecord(state.pendingRecord, true);
                closeModal(elements.duplicateModal);
            }
        });

        elements.editForm.addEventListener('submit', handleEditSubmit);
        elements.btnViewLogs.addEventListener('click', fetchActivityLogs);

        // Close Modal Handlers (clicks on close buttons or backdrops)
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
    }

    // ==========================================
    // API CALLS & REFRESH LOGIC
    // ==========================================

    async function fetchDashboardStats() {
        try {
            const response = await fetch('/api/stats');
            const result = await response.json();

            if (result.status === 'success') {
                const data = result.data;
                elements.statTotalRecords.textContent = data.total_records;
                elements.statUniqueRecords.textContent = data.unique_records;
                elements.statPrevented.textContent = data.prevented_duplicates;
                elements.statPossibleDups.textContent = data.possible_duplicates_detected;
            }
        } catch (err) {
            console.error("Error fetching stats:", err);
        }
    }

    async function fetchRecords() {
        showTableLoading();
        try {
            const url = new URL('/api/records', window.location.origin);
            url.searchParams.append('page', state.currentPage);
            url.searchParams.append('per_page', state.perPage);
            if (state.searchQuery) {
                url.searchParams.append('q', state.searchQuery);
            }

            const response = await fetch(url);
            const result = await response.json();

            if (result.status === 'success') {
                state.records = result.data;
                const p = result.pagination;
                state.currentPage = p.page;
                state.totalPages = p.total_pages;
                state.totalRecords = p.total_records;

                renderTableRows(state.records);
                updatePaginationUI(p);
            } else {
                showToast("Failed to fetch records.", "error");
            }
        } catch (err) {
            console.error("Error fetching records:", err);
            showToast("Server connection error.", "error");
        }
    }

    async function checkRedundancyPreview() {
        const payload = getFormData();
        if (!payload.name || !payload.email || !payload.department) {
            hidePreviewBox();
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
                showPreviewBox(result.classification);
            } else {
                hidePreviewBox();
            }
        } catch (err) {
            hidePreviewBox();
        }
    }

    async function handleFormSubmit(e) {
        e.preventDefault();
        
        // Client Validation
        const isNameValid = validateField('name');
        const isEmailValid = validateField('email');
        const isDeptValid = validateField('department');

        if (!isNameValid || !isEmailValid || !isDeptValid) {
            showToast("Please fix validation errors.", "warning");
            return;
        }

        const payload = getFormData();
        await saveRecord(payload, false);
    }

    async function saveRecord(payload, force = false) {
        payload.force = force;
        setSubmittingState(true);

        try {
            const response = await fetch('/api/records', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const result = await response.json();
            setSubmittingState(false);

            if (response.status === 201 && result.status === 'success') {
                showToast("Record verified and saved successfully!", "success");
                resetForm();
                fetchRecords();
                fetchDashboardStats();
            } else if (response.status === 409 || result.status === 'redundant') {
                showToast("Duplicate Record Rejected: Record already exists.", "error");
                showPreviewBox(result.classification);
                fetchDashboardStats();
            } else if (result.status === 'possible_duplicate' && result.requires_override) {
                state.pendingRecord = payload;
                showDuplicateWarningModal(payload, result.classification);
                fetchDashboardStats();
            } else if (response.status === 400 && result.errors) {
                applyServerValidationErrors(result.errors);
                showToast("Validation failed.", "error");
            } else {
                showToast(result.message || "An error occurred.", "error");
            }
        } catch (err) {
            setSubmittingState(false);
            console.error("Save Record Error:", err);
            showToast("Server communication failure.", "error");
        }
    }

    async function handleEditSubmit(e) {
        e.preventDefault();
        const recordId = elements.editRecordId.value;
        const payload = {
            name: elements.editName.value.trim(),
            email: elements.editEmail.value.trim(),
            department: elements.editDepartment.value.trim()
        };

        try {
            const response = await fetch(`/api/records/${recordId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const result = await response.json();

            if (response.status === 200 && result.status === 'success') {
                showToast("Record updated successfully!", "success");
                closeModal(elements.editModal);
                fetchRecords();
                fetchDashboardStats();
            } else if (response.status === 409 || result.status === 'redundant') {
                showToast("Update rejected: Duplicate record detected.", "error");
            } else if (result.status === 'possible_duplicate') {
                showToast("Possible duplicate detected during update.", "warning");
            } else {
                showToast(result.message || "Failed to update record.", "error");
            }
        } catch (err) {
            console.error("Edit Error:", err);
            showToast("Server error during update.", "error");
        }
    }

    async function deleteRecordItem(recordId, name) {
        if (!confirm(`Are you sure you want to delete record ID #${recordId} ('${name}')?`)) {
            return;
        }

        try {
            const response = await fetch(`/api/records/${recordId}`, {
                method: 'DELETE'
            });

            const result = await response.json();
            if (result.status === 'success') {
                showToast(`Record #${recordId} deleted.`, "success");
                fetchRecords();
                fetchDashboardStats();
            } else {
                showToast(result.message || "Delete failed.", "error");
            }
        } catch (err) {
            console.error("Delete Error:", err);
            showToast("Server error during deletion.", "error");
        }
    }

    async function fetchActivityLogs() {
        try {
            const response = await fetch('/api/logs?page=1&per_page=30');
            const result = await response.json();

            if (result.status === 'success') {
                renderLogsRows(result.data);
                openModal(elements.logsModal);
            }
        } catch (err) {
            console.error("Fetch Logs Error:", err);
            showToast("Failed to fetch activity logs.", "error");
        }
    }

    // ==========================================
    // UI RENDERERS & HELPERS
    // ==========================================

    function renderTableRows(records) {
        if (!records || records.length === 0) {
            elements.recordsTableBody.innerHTML = `
                <tr>
                    <td colspan="7" style="text-align: center; color: var(--text-muted); padding: 30px;">
                        <i class="fa-solid fa-folder-open" style="font-size: 2rem; margin-bottom: 8px;"></i><br>
                        No records found. Submit a new record to get started.
                    </td>
                </tr>
            `;
            return;
        }

        elements.recordsTableBody.innerHTML = records.map(r => {
            const formattedDate = new Date(r.created_at).toLocaleString();
            return `
                <tr>
                    <td><strong>#${r.id}</strong></td>
                    <td>${escapeHtml(r.name)}</td>
                    <td><span style="color: var(--accent-blue);">${escapeHtml(r.email)}</span></td>
                    <td>${escapeHtml(r.department)}</td>
                    <td><span class="badge badge-success"><i class="fa-solid fa-check"></i> Unique</span></td>
                    <td><small style="color: var(--text-muted);">${formattedDate}</small></td>
                    <td>
                        <div style="display: flex; gap: 8px;">
                            <button class="btn btn-sm btn-secondary btn-edit" data-id="${r.id}" title="Edit Record">
                                <i class="fa-solid fa-pen"></i>
                            </button>
                            <button class="btn btn-sm btn-danger btn-delete" data-id="${r.id}" data-name="${escapeHtml(r.name)}" title="Delete Record">
                                <i class="fa-solid fa-trash-can"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        }).join('');

        // Attach action listeners to newly rendered table rows
        document.querySelectorAll('.btn-edit').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const id = e.currentTarget.getAttribute('data-id');
                const item = state.records.find(r => r.id == id);
                if (item) openEditModal(item);
            });
        });

        document.querySelectorAll('.btn-delete').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const id = e.currentTarget.getAttribute('data-id');
                const name = e.currentTarget.getAttribute('data-name');
                deleteRecordItem(id, name);
            });
        });
    }

    function renderLogsRows(logs) {
        if (!logs || logs.length === 0) {
            elements.logsTableBody.innerHTML = '<tr><td colspan="4">No activity logs recorded yet.</td></tr>';
            return;
        }

        elements.logsTableBody.innerHTML = logs.map(l => {
            const date = new Date(l.timestamp).toLocaleString();
            let badgeClass = 'badge-info';
            if (l.event_type.includes('REDUNDANT')) badgeClass = 'badge-danger';
            if (l.event_type.includes('POSSIBLE')) badgeClass = 'badge-warning';
            if (l.event_type === 'INSERT') badgeClass = 'badge-success';

            return `
                <tr>
                    <td><small style="color: var(--text-muted);">${date}</small></td>
                    <td><span class="badge ${badgeClass}">${l.event_type}</span></td>
                    <td>${escapeHtml(l.description)}</td>
                    <td>${l.record_id ? '#' + l.record_id : '-'}</td>
                </tr>
            `;
        }).join('');
    }

    function updatePaginationUI(p) {
        elements.paginationInfo.textContent = `Showing ${state.records.length} of ${p.total_records} records`;
        elements.pageIndicator.textContent = `Page ${p.page} of ${p.total_pages}`;
        elements.btnPrevPage.disabled = !p.has_prev;
        elements.btnNextPage.disabled = !p.has_next;
    }

    function showTableLoading() {
        elements.recordsTableBody.innerHTML = `
            <tr class="table-loading">
                <td colspan="7" style="text-align: center; padding: 24px;">
                    <i class="fa-solid fa-circle-notch fa-spin"></i> Loading...
                </td>
            </tr>
        `;
    }

    function showPreviewBox(classification) {
        if (!classification) return;
        const code = classification.classification;
        elements.previewBox.className = `preview-box ${code.toLowerCase()}`;
        elements.previewBox.classList.remove('hidden');

        if (code === 'UNIQUE') {
            elements.previewIcon.className = 'fa-solid fa-circle-check';
            elements.previewTitle.textContent = 'Status: Unique Record';
        } else if (code === 'REDUNDANT') {
            elements.previewIcon.className = 'fa-solid fa-ban';
            elements.previewTitle.textContent = 'Status: Duplicate Record Detected';
        } else if (code === 'POSSIBLE_DUPLICATE') {
            elements.previewIcon.className = 'fa-solid fa-triangle-exclamation';
            elements.previewTitle.textContent = 'Status: Possible Duplicate Detected';
        }
        elements.previewText.textContent = classification.description;
    }

    function hidePreviewBox() {
        elements.previewBox.classList.add('hidden');
    }

    function showDuplicateWarningModal(incoming, classification) {
        elements.dupIncomingName.textContent = incoming.name;
        elements.dupIncomingEmail.textContent = incoming.email;
        elements.dupIncomingDept.textContent = incoming.department;

        const matched = classification.matched_record || {};
        elements.dupExistingId.textContent = `#${matched.id || classification.matched_record_id || 'N/A'}`;
        elements.dupExistingName.textContent = matched.name || '-';
        elements.dupExistingEmail.textContent = matched.email || '-';
        elements.dupExistingDept.textContent = matched.department || '-';

        elements.dupModalReason.textContent = classification.description;
        const confidence = classification.confidence || classification.similarity_score || 0;
        const scorePct = Math.round(confidence * 100);
        elements.dupSimilarityBadge.textContent = `Confidence: ${scorePct}%`;

        // Render explainable reasons list & signal breakdown
        const dupReasonsList = document.getElementById('dupReasonsList');
        if (dupReasonsList) {
            const sim = classification.similarity || {};
            const reasons = classification.reasons || [];
            
            let html = reasons.map(r => `<li>${escapeHtml(r)}</li>`).join('');
            html += `<li style="margin-top: 4px; color: var(--accent-blue);"><strong>Signal Scores:</strong> Email: ${(sim.email * 100).toFixed(0)}%, Name: ${(sim.name * 100).toFixed(0)}%, Department: ${(sim.department * 100).toFixed(0)}%</li>`;
            dupReasonsList.innerHTML = html;
        }

        openModal(elements.duplicateModal);
    }

    function openEditModal(record) {
        elements.editRecordId.value = record.id;
        elements.editName.value = record.name;
        elements.editEmail.value = record.email;
        elements.editDepartment.value = record.department;
        openModal(elements.editModal);
    }

    function openModal(modal) {
        modal.classList.remove('hidden');
    }

    function closeModal(modal) {
        modal.classList.add('hidden');
    }

    function getFormData() {
        return {
            name: elements.inputName.value.trim(),
            email: elements.inputEmail.value.trim(),
            department: elements.inputDepartment.value.trim()
        };
    }

    function resetForm() {
        elements.recordForm.reset();
        elements.errorName.textContent = '';
        elements.errorEmail.textContent = '';
        elements.errorDepartment.textContent = '';
        hidePreviewBox();
    }

    function validateField(fieldName) {
        if (fieldName === 'name') {
            const val = elements.inputName.value.trim();
            if (!val) {
                elements.errorName.textContent = 'Name is required.';
                return false;
            } else if (val.length < 3) {
                elements.errorName.textContent = 'Name must be at least 3 characters.';
                return false;
            } else {
                elements.errorName.textContent = '';
                return true;
            }
        }

        if (fieldName === 'email') {
            const val = elements.inputEmail.value.trim();
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!val) {
                elements.errorEmail.textContent = 'Email is required.';
                return false;
            } else if (!emailRegex.test(val)) {
                elements.errorEmail.textContent = 'Valid email address required.';
                return false;
            } else {
                elements.errorEmail.textContent = '';
                return true;
            }
        }

        if (fieldName === 'department') {
            const val = elements.inputDepartment.value.trim();
            if (!val) {
                elements.errorDepartment.textContent = 'Department is required.';
                return false;
            } else {
                elements.errorDepartment.textContent = '';
                return true;
            }
        }

        return true;
    }

    function applyServerValidationErrors(errors) {
        if (errors.name) elements.errorName.textContent = errors.name;
        if (errors.email) elements.errorEmail.textContent = errors.email;
        if (errors.department) elements.errorDepartment.textContent = errors.department;
    }

    function setSubmittingState(isSubmitting) {
        elements.btnSubmitRecord.disabled = isSubmitting;
        elements.btnSubmitRecord.innerHTML = isSubmitting 
            ? '<i class="fa-solid fa-spinner fa-spin"></i> Verifying...' 
            : '<i class="fa-solid fa-paper-plane"></i> Submit & Verify';
    }

    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `
            <i class="fa-solid ${type === 'success' ? 'fa-circle-check' : type === 'error' ? 'fa-circle-xmark' : 'fa-circle-info'}"></i>
            <span>${escapeHtml(message)}</span>
        `;

        elements.toastContainer.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    function escapeHtml(str) {
        if (!str) return '';
        return str.replace(/[&<>"']/g, match => {
            const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
            return map[match];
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
