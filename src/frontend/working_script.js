// API Configuration
const API_BASE_URL = 'http://localhost:8001';

// Global state
let currentJobs = [];
let currentHistory = [];
let selectedJob = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing app...');
    initializeApp();
});

async function initializeApp() {
    console.log('Initializing app...');
    setupEventListeners();
    await loadSystemStatus();
    await loadJobs();
    await loadHistory();
    
    // Auto-refresh every 30 seconds
    setInterval(async () => {
        await loadSystemStatus();
        if (document.querySelector('#jobs-tab').classList.contains('active')) {
            await loadJobs();
        }
    }, 30000);
}

function setupEventListeners() {
    console.log('Setting up event listeners...');
    
    // Tab navigation
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            switchTab(e.target.dataset.tab);
        });
    });

    // Job form
    const jobForm = document.getElementById('job-form');
    if (jobForm) {
        jobForm.addEventListener('submit', handleJobSubmit);
    }
    
    const resetBtn = document.getElementById('reset-form');
    if (resetBtn) {
        resetBtn.addEventListener('click', resetJobForm);
    }
    
    const taskTypeSelect = document.getElementById('task-type');
    if (taskTypeSelect) {
        taskTypeSelect.addEventListener('change', handleTaskTypeChange);
    }

    // Filters and refresh buttons
    const taskTypeFilter = document.getElementById('task-type-filter');
    if (taskTypeFilter) {
        taskTypeFilter.addEventListener('change', loadJobs);
    }
    
    const statusFilter = document.getElementById('status-filter');
    if (statusFilter) {
        statusFilter.addEventListener('change', loadJobs);
    }
    
    const refreshJobs = document.getElementById('refresh-jobs');
    if (refreshJobs) {
        refreshJobs.addEventListener('click', loadJobs);
    }
    
    const refreshHistory = document.getElementById('refresh-history');
    if (refreshHistory) {
        refreshHistory.addEventListener('click', loadHistory);
    }

    // Modal
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', closeModal);
    });
    
    const jobModal = document.getElementById('job-modal');
    if (jobModal) {
        jobModal.addEventListener('click', (e) => {
            if (e.target.id === 'job-modal') closeModal();
        });
    }
    
    const editJobBtn = document.getElementById('edit-job');
    if (editJobBtn) {
        editJobBtn.addEventListener('click', editJob);
    }
    
    const deleteJobBtn = document.getElementById('delete-job');
    if (deleteJobBtn) {
        deleteJobBtn.addEventListener('click', deleteJob);
    }
}

function switchTab(tabName) {
    console.log('Switching to tab:', tabName);
    
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    const activeBtn = document.querySelector(`[data-tab="${tabName}"]`);
    if (activeBtn) {
        activeBtn.classList.add('active');
    }

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    const activeTab = document.getElementById(`${tabName}-tab`);
    if (activeTab) {
        activeTab.classList.add('active');
    }

    // Load data for the active tab
    if (tabName === 'jobs') {
        loadJobs();
    } else if (tabName === 'history') {
        loadHistory();
    }
}

// System Status
async function loadSystemStatus() {
    console.log('Loading system status...');
    try {
        const [healthResponse, schedulerResponse] = await Promise.all([
            fetch(`${API_BASE_URL}/health`),
            fetch(`${API_BASE_URL}/scheduler/status`)
        ]);

        const health = await healthResponse.json();
        const scheduler = await schedulerResponse.json();

        console.log('Health:', health);
        console.log('Scheduler:', scheduler);

        updateSystemStatus(health, scheduler);
    } catch (error) {
        console.error('Failed to load system status:', error);
        updateSystemStatus({ status: 'unhealthy' }, { is_running: false });
    }
}

function updateSystemStatus(health, scheduler) {
    const systemStatus = document.getElementById('system-status');
    const schedulerStatus = document.getElementById('scheduler-status');

    if (systemStatus) {
        systemStatus.textContent = health.status || 'Unknown';
        systemStatus.className = `status-value ${health.status === 'healthy' ? 'healthy' : 'unhealthy'}`;
    }

    if (schedulerStatus) {
        schedulerStatus.textContent = scheduler.is_running ? 'Running' : 'Stopped';
        schedulerStatus.className = `status-value ${scheduler.is_running ? 'running' : 'unhealthy'}`;
    }
}

// Jobs Management
async function loadJobs() {
    console.log('Loading jobs...');
    const container = document.getElementById('jobs-container');
    if (!container) return;
    
    container.innerHTML = '<div class="loading"><div class="spinner"></div></div>';

    try {
        const taskTypeFilter = document.getElementById('task-type-filter');
        const statusFilter = document.getElementById('status-filter');
        
        const taskType = taskTypeFilter ? taskTypeFilter.value : '';
        const isActive = statusFilter ? statusFilter.value : '';
        
        let url = `${API_BASE_URL}/jobs?size=50`;
        if (taskType) url += `&task_type=${taskType}`;
        if (isActive) url += `&is_active=${isActive}`;

        console.log('Fetching jobs from:', url);
        const response = await fetch(url);
        const data = await response.json();

        console.log('Jobs data:', data);
        currentJobs = data.jobs || [];
        renderJobs(currentJobs);
    } catch (error) {
        console.error('Failed to load jobs:', error);
        container.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><h3>Failed to load jobs</h3></div>';
        showToast('Failed to load jobs', 'error');
    }
}

function renderJobs(jobs) {
    const container = document.getElementById('jobs-container');
    if (!container) return;

    if (jobs.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-clock"></i>
                <h3>No jobs found</h3>
                <p>Create your first scheduled job to get started</p>
            </div>
        `;
        return;
    }

    container.innerHTML = jobs.map(job => `
        <div class="job-card ${job.is_active ? 'active' : 'inactive'}" onclick="showJobDetails(${job.id})">
            <div class="job-header">
                <div>
                    <div class="job-title">${escapeHtml(job.name)}</div>
                    <span class="job-type">${job.task_type}</span>
                </div>
                <span class="job-status ${job.is_active ? 'active' : 'inactive'}">
                    ${job.is_active ? 'Active' : 'Inactive'}
                </span>
            </div>
            <div class="job-details">
                <div class="job-detail">
                    <span class="job-detail-label">Schedule:</span>
                    <span class="job-detail-value">${job.cron_expression}</span>
                </div>
                <div class="job-detail">
                    <span class="job-detail-label">Created:</span>
                    <span class="job-detail-value">${formatDate(job.created_at)}</span>
                </div>
                <div class="job-detail">
                    <span class="job-detail-label">Updated:</span>
                    <span class="job-detail-value">${formatDate(job.updated_at)}</span>
                </div>
            </div>
            <div class="job-actions" onclick="event.stopPropagation()">
                <button class="btn btn-small btn-primary" onclick="editJob(${job.id})">
                    <i class="fas fa-edit"></i> Edit
                </button>
                <button class="btn btn-small btn-danger" onclick="deleteJob(${job.id})">
                    <i class="fas fa-trash"></i> Delete
                </button>
            </div>
        </div>
    `).join('');
}

async function showJobDetails(jobId) {
    console.log('Showing job details for:', jobId);
    try {
        const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`);
        const job = await response.json();

        selectedJob = job;
        
        const modalBody = document.getElementById('modal-body');
        if (modalBody) {
            modalBody.innerHTML = `
                <div class="job-details">
                    <div class="job-detail">
                        <span class="job-detail-label">Name:</span>
                        <span class="job-detail-value">${escapeHtml(job.name)}</span>
                    </div>
                    <div class="job-detail">
                        <span class="job-detail-label">Task Type:</span>
                        <span class="job-detail-value">${job.task_type}</span>
                    </div>
                    <div class="job-detail">
                        <span class="job-detail-label">CRON Expression:</span>
                        <span class="job-detail-value">${job.cron_expression}</span>
                    </div>
                    <div class="job-detail">
                        <span class="job-detail-label">Status:</span>
                        <span class="job-detail-value">${job.is_active ? 'Active' : 'Inactive'}</span>
                    </div>
                    <div class="job-detail">
                        <span class="job-detail-label">Created:</span>
                        <span class="job-detail-value">${formatDate(job.created_at)}</span>
                    </div>
                    <div class="job-detail">
                        <span class="job-detail-label">Updated:</span>
                        <span class="job-detail-value">${formatDate(job.updated_at)}</span>
                    </div>
                    <div class="job-detail">
                        <span class="job-detail-label">Configuration:</span>
                        <pre class="job-detail-value">${JSON.stringify(job.config, null, 2)}</pre>
                    </div>
                </div>
            `;
        }

        const modalTitle = document.getElementById('modal-title');
        if (modalTitle) {
            modalTitle.textContent = `Job: ${job.name}`;
        }
        
        const jobModal = document.getElementById('job-modal');
        if (jobModal) {
            jobModal.classList.add('show');
        }
    } catch (error) {
        console.error('Failed to load job details:', error);
        showToast('Failed to load job details', 'error');
    }
}

// History Management
async function loadHistory() {
    console.log('Loading history...');
    const container = document.getElementById('history-container');
    if (!container) return;
    
    container.innerHTML = '<div class="loading"><div class="spinner"></div></div>';

    try {
        const response = await fetch(`${API_BASE_URL}/runs?size=50`);
        const data = await response.json();

        console.log('History data:', data);
        currentHistory = data.runs || [];
        renderHistory(currentHistory);
    } catch (error) {
        console.error('Failed to load history:', error);
        container.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><h3>Failed to load history</h3></div>';
        showToast('Failed to load execution history', 'error');
    }
}

function renderHistory(history) {
    const container = document.getElementById('history-container');
    if (!container) return;

    if (history.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-history"></i>
                <h3>No execution history</h3>
                <p>Job execution history will appear here</p>
            </div>
        `;
        return;
    }

    container.innerHTML = history.map(run => `
        <div class="history-item ${run.status}">
            <div class="history-header">
                <span class="history-job-name">Job ID: ${run.job_id}</span>
                <span class="history-status ${run.status}">${run.status}</span>
            </div>
            <div class="history-details">
                <div class="history-detail">
                    <span class="history-detail-label">Started:</span>
                    <span class="history-detail-value">${formatDate(run.started_at)}</span>
                </div>
                <div class="history-detail">
                    <span class="history-detail-label">Completed:</span>
                    <span class="history-detail-value">${run.completed_at ? formatDate(run.completed_at) : 'N/A'}</span>
                </div>
                <div class="history-detail">
                    <span class="history-detail-label">Duration:</span>
                    <span class="history-detail-value">${run.duration_seconds ? `${run.duration_seconds.toFixed(2)}s` : 'N/A'}</span>
                </div>
                ${run.error_message ? `
                <div class="history-detail">
                    <span class="history-detail-label">Error:</span>
                    <span class="history-detail-value">${escapeHtml(run.error_message)}</span>
                </div>
                ` : ''}
            </div>
        </div>
    `).join('');
}

// Job Form Handling
function handleTaskTypeChange() {
    const taskType = document.getElementById('task-type');
    const configContainer = document.getElementById('config-container');
    
    if (!taskType || !configContainer) return;
    
    const taskTypeValue = taskType.value;
    
    if (!taskTypeValue) {
        configContainer.innerHTML = '';
        return;
    }

    const configs = {
        healthcheck: `
            <div class="form-group">
                <label for="config-url">URL</label>
                <input type="url" id="config-url" required placeholder="https://example.com/health">
            </div>
            <div class="form-group">
                <label for="config-timeout">Timeout (seconds)</label>
                <input type="number" id="config-timeout" value="30" min="1" max="300">
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-verify-ssl" checked>
                    Verify SSL
                </label>
            </div>
        `,
        email_send: `
            <div class="form-group">
                <label for="config-smtp-host">SMTP Host</label>
                <input type="text" id="config-smtp-host" required placeholder="smtp.gmail.com">
            </div>
            <div class="form-group">
                <label for="config-smtp-port">SMTP Port</label>
                <input type="number" id="config-smtp-port" value="587" min="1" max="65535">
            </div>
            <div class="form-group">
                <label for="config-username">Username</label>
                <input type="text" id="config-username" required>
            </div>
            <div class="form-group">
                <label for="config-password">Password</label>
                <input type="password" id="config-password" required>
            </div>
            <div class="form-group">
                <label for="config-to">To (comma-separated emails)</label>
                <input type="text" id="config-to" required placeholder="user@example.com, admin@example.com">
            </div>
            <div class="form-group">
                <label for="config-subject">Subject</label>
                <input type="text" id="config-subject" required>
            </div>
            <div class="form-group">
                <label for="config-body">Body</label>
                <textarea id="config-body" rows="4" required></textarea>
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-is-html">
                    HTML Format
                </label>
            </div>
        `,
        run_script: `
            <div class="form-group">
                <label for="config-script-path">Script Path</label>
                <input type="text" id="config-script-path" required placeholder="/path/to/script.py">
            </div>
            <div class="form-group">
                <label for="config-args">Arguments (comma-separated)</label>
                <input type="text" id="config-args" placeholder="arg1, arg2, arg3">
            </div>
            <div class="form-group">
                <label for="config-working-dir">Working Directory</label>
                <input type="text" id="config-working-dir" placeholder="/path/to/working/dir">
            </div>
            <div class="form-group">
                <label for="config-timeout">Timeout (seconds)</label>
                <input type="number" id="config-timeout" value="300" min="1" max="3600">
            </div>
        `,
        fetch_api: `
            <div class="form-group">
                <label for="config-url">API URL</label>
                <input type="url" id="config-url" required placeholder="https://api.example.com/data">
            </div>
            <div class="form-group">
                <label for="config-headers">Headers (JSON format)</label>
                <textarea id="config-headers" rows="3" placeholder='{"Authorization": "Bearer token"}'></textarea>
            </div>
            <div class="form-group">
                <label for="config-params">Parameters (JSON format)</label>
                <textarea id="config-params" rows="3" placeholder='{"limit": 100, "page": 1}'></textarea>
            </div>
            <div class="form-group">
                <label for="config-timeout">Timeout (seconds)</label>
                <input type="number" id="config-timeout" value="30" min="1" max="300">
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-verify-ssl" checked>
                    Verify SSL
                </label>
            </div>
        `,
        cleanup: `
            <div class="form-group">
                <label for="config-target-dir">Target Directory</label>
                <input type="text" id="config-target-dir" required placeholder="/path/to/cleanup">
            </div>
            <div class="form-group">
                <label for="config-days-old">Delete files older than (days)</label>
                <input type="number" id="config-days-old" required value="7" min="1">
            </div>
            <div class="form-group">
                <label for="config-pattern">File Pattern</label>
                <input type="text" id="config-pattern" value="*" placeholder="*.log">
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-recursive">
                    Recursive
                </label>
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-dry-run">
                    Dry Run (preview only)
                </label>
            </div>
        `
    };

    configContainer.innerHTML = configs[taskTypeValue] || '';
}

async function handleJobSubmit(e) {
    e.preventDefault();
    console.log('Submitting job...');
    
    const taskTypeSelect = document.getElementById('task-type');
    if (!taskTypeSelect) return;
    
    const taskType = taskTypeSelect.value;
    
    try {
        const config = buildJobConfig(taskType);
        
        const jobNameInput = document.getElementById('job-name');
        const cronExpressionInput = document.getElementById('cron-expression');
        const isActiveInput = document.getElementById('is-active');
        
        if (!jobNameInput || !cronExpressionInput || !isActiveInput) {
            throw new Error('Required form elements not found');
        }
        
        const jobData = {
            name: jobNameInput.value,
            task_type: taskType,
            cron_expression: cronExpressionInput.value,
            config: config,
            is_active: isActiveInput.checked
        };

        console.log('Job data:', jobData);

        const response = await fetch(`${API_BASE_URL}/jobs`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(jobData)
        });

        if (response.ok) {
            showToast('Job created successfully!', 'success');
            resetJobForm();
            switchTab('jobs');
            await loadJobs();
        } else {
            const error = await response.json();
            showToast(error.message || 'Failed to create job', 'error');
        }
    } catch (error) {
        console.error('Failed to create job:', error);
        showToast('Failed to create job: ' + error.message, 'error');
    }
}

function buildJobConfig(taskType) {
    const config = {};
    
    switch (taskType) {
        case 'healthcheck':
            const urlInput = document.getElementById('config-url');
            const timeoutInput = document.getElementById('config-timeout');
            const verifySslInput = document.getElementById('config-verify-ssl');
            
            if (urlInput) config.url = urlInput.value;
            if (timeoutInput) config.timeout = parseInt(timeoutInput.value);
            if (verifySslInput) config.verify_ssl = verifySslInput.checked;
            break;
            
        case 'email_send':
            const smtpHostInput = document.getElementById('config-smtp-host');
            const smtpPortInput = document.getElementById('config-smtp-port');
            const usernameInput = document.getElementById('config-username');
            const passwordInput = document.getElementById('config-password');
            const toInput = document.getElementById('config-to');
            const subjectInput = document.getElementById('config-subject');
            const bodyInput = document.getElementById('config-body');
            const isHtmlInput = document.getElementById('config-is-html');
            
            if (smtpHostInput) config.smtp_host = smtpHostInput.value;
            if (smtpPortInput) config.smtp_port = parseInt(smtpPortInput.value);
            if (usernameInput) config.username = usernameInput.value;
            if (passwordInput) config.password = passwordInput.value;
            if (toInput) config.to = toInput.value.split(',').map(s => s.trim());
            if (subjectInput) config.subject = subjectInput.value;
            if (bodyInput) config.body = bodyInput.value;
            if (isHtmlInput) config.is_html = isHtmlInput.checked;
            break;
            
        case 'run_script':
            const scriptPathInput = document.getElementById('config-script-path');
            const argsInput = document.getElementById('config-args');
            const workingDirInput = document.getElementById('config-working-dir');
            const scriptTimeoutInput = document.getElementById('config-timeout');
            
            if (scriptPathInput) config.script_path = scriptPathInput.value;
            if (argsInput) {
                const args = argsInput.value;
                config.args = args ? args.split(',').map(s => s.trim()) : [];
            }
            if (workingDirInput) config.working_dir = workingDirInput.value || null;
            if (scriptTimeoutInput) config.timeout = parseInt(scriptTimeoutInput.value);
            break;
            
        case 'fetch_api':
            const apiUrlInput = document.getElementById('config-url');
            const headersInput = document.getElementById('config-headers');
            const paramsInput = document.getElementById('config-params');
            const apiTimeoutInput = document.getElementById('config-timeout');
            const apiVerifySslInput = document.getElementById('config-verify-ssl');
            
            if (apiUrlInput) config.url = apiUrlInput.value;
            if (headersInput) {
                const headers = headersInput.value;
                config.headers = headers ? JSON.parse(headers) : null;
            }
            if (paramsInput) {
                const params = paramsInput.value;
                config.params = params ? JSON.parse(params) : null;
            }
            if (apiTimeoutInput) config.timeout = parseInt(apiTimeoutInput.value);
            if (apiVerifySslInput) config.verify_ssl = apiVerifySslInput.checked;
            break;
            
        case 'cleanup':
            const targetDirInput = document.getElementById('config-target-dir');
            const daysOldInput = document.getElementById('config-days-old');
            const patternInput = document.getElementById('config-pattern');
            const recursiveInput = document.getElementById('config-recursive');
            const dryRunInput = document.getElementById('config-dry-run');
            
            if (targetDirInput) config.target_dir = targetDirInput.value;
            if (daysOldInput) config.days_old = parseInt(daysOldInput.value);
            if (patternInput) config.pattern = patternInput.value;
            if (recursiveInput) config.recursive = recursiveInput.checked;
            if (dryRunInput) config.dry_run = dryRunInput.checked;
            break;
    }
    
    return config;
}

function resetJobForm() {
    const jobForm = document.getElementById('job-form');
    if (jobForm) {
        jobForm.reset();
    }
    
    const configContainer = document.getElementById('config-container');
    if (configContainer) {
        configContainer.innerHTML = '';
    }
}

// Modal Management
function closeModal() {
    const jobModal = document.getElementById('job-modal');
    if (jobModal) {
        jobModal.classList.remove('show');
    }
    selectedJob = null;
}

function editJob(jobId) {
    if (typeof jobId === 'object') {
        jobId = selectedJob?.id;
    }
    
    if (!jobId) return;
    
    // Switch to create tab and populate form
    switchTab('create');
    showToast('Edit functionality coming soon!', 'info');
}

async function deleteJob(jobId) {
    if (typeof jobId === 'object') {
        jobId = selectedJob?.id;
    }
    
    if (!jobId) return;
    
    if (!confirm('Are you sure you want to delete this job?')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            showToast('Job deleted successfully!', 'success');
            closeModal();
            await loadJobs();
        } else {
            const error = await response.json();
            showToast(error.message || 'Failed to delete job', 'error');
        }
    } catch (error) {
        console.error('Failed to delete job:', error);
        showToast('Failed to delete job', 'error');
    }
}

// Utility Functions
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    container.appendChild(toast);
    
    // Show toast
    setTimeout(() => toast.classList.add('show'), 100);
    
    // Remove toast after 5 seconds
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => {
            if (container.contains(toast)) {
                container.removeChild(toast);
            }
        }, 300);
    }, 5000);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}