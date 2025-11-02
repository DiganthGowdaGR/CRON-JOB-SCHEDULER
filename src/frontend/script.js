// API Configuration
const API_BASE_URL = 'http://localhost:8001';

// Global state
let currentJobs = [];
let currentHistory = [];
let selectedJob = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

async function initializeApp() {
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
    // Tab navigation
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            switchTab(e.target.dataset.tab);
        });
    });

    // Job form
    document.getElementById('job-form').addEventListener('submit', handleJobSubmit);
    document.getElementById('reset-form').addEventListener('click', resetJobForm);
    document.getElementById('task-type').addEventListener('change', handleTaskTypeChange);

    // Filters and refresh buttons
    document.getElementById('task-type-filter').addEventListener('change', loadJobs);
    document.getElementById('status-filter').addEventListener('change', loadJobs);
    document.getElementById('refresh-jobs').addEventListener('click', loadJobs);
    document.getElementById('refresh-history').addEventListener('click', loadHistory);

    // Modal
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', closeModal);
    });
    document.getElementById('job-modal').addEventListener('click', (e) => {
        if (e.target.id === 'job-modal') closeModal();
    });
    document.getElementById('edit-job').addEventListener('click', editJob);
    document.getElementById('delete-job').addEventListener('click', deleteJob);
}

function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');

    // Load data for the active tab
    if (tabName === 'jobs') {
        loadJobs();
    } else if (tabName === 'history') {
        loadHistory();
    }
}

// System Status
async function loadSystemStatus() {
    try {
        const [healthResponse, schedulerResponse] = await Promise.all([
            fetch(`${API_BASE_URL}/health`),
            fetch(`${API_BASE_URL}/scheduler/status`)
        ]);

        const health = await healthResponse.json();
        const scheduler = await schedulerResponse.json();

        updateSystemStatus(health, scheduler);
    } catch (error) {
        console.error('Failed to load system status:', error);
        updateSystemStatus({ status: 'unhealthy' }, { is_running: false });
    }
}

function updateSystemStatus(health, scheduler) {
    const systemStatus = document.getElementById('system-status');
    const schedulerStatus = document.getElementById('scheduler-status');

    systemStatus.textContent = health.status || 'Unknown';
    systemStatus.className = `status-value ${health.status === 'healthy' ? 'healthy' : 'unhealthy'}`;

    schedulerStatus.textContent = scheduler.is_running ? 'Running' : 'Stopped';
    schedulerStatus.className = `status-value ${scheduler.is_running ? 'running' : 'unhealthy'}`;
}

// Jobs Management
async function loadJobs() {
    const container = document.getElementById('jobs-container');
    container.innerHTML = '<div class="loading"><div class="spinner"></div></div>';

    try {
        const taskType = document.getElementById('task-type-filter').value;
        const isActive = document.getElementById('status-filter').value;
        
        let url = `${API_BASE_URL}/jobs?size=50`;
        if (taskType) url += `&task_type=${taskType}`;
        if (isActive) url += `&is_active=${isActive}`;

        const response = await fetch(url);
        const data = await response.json();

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
    try {
        const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`);
        const job = await response.json();

        selectedJob = job;
        
        const modalBody = document.getElementById('modal-body');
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

        document.getElementById('modal-title').textContent = `Job: ${job.name}`;
        document.getElementById('job-modal').classList.add('show');
    } catch (error) {
        console.error('Failed to load job details:', error);
        showToast('Failed to load job details', 'error');
    }
}

// Job Form Handling
function handleTaskTypeChange() {
    const taskType = document.getElementById('task-type').value;
    const configContainer = document.getElementById('config-container');
    
    if (!taskType) {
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

    configContainer.innerHTML = configs[taskType] || '';
}

async function handleJobSubmit(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const taskType = document.getElementById('task-type').value;
    
    try {
        const config = buildJobConfig(taskType);
        
        const jobData = {
            name: document.getElementById('job-name').value,
            task_type: taskType,
            cron_expression: document.getElementById('cron-expression').value,
            config: config,
            is_active: document.getElementById('is-active').checked
        };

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
        showToast('Failed to create job', 'error');
    }
}

function buildJobConfig(taskType) {
    const config = {};
    
    switch (taskType) {
        case 'healthcheck':
            config.url = document.getElementById('config-url').value;
            config.timeout = parseInt(document.getElementById('config-timeout').value);
            config.verify_ssl = document.getElementById('config-verify-ssl').checked;
            break;
            
        case 'email_send':
            config.smtp_host = document.getElementById('config-smtp-host').value;
            config.smtp_port = parseInt(document.getElementById('config-smtp-port').value);
            config.username = document.getElementById('config-username').value;
            config.password = document.getElementById('config-password').value;
            config.to = document.getElementById('config-to').value.split(',').map(s => s.trim());
            config.subject = document.getElementById('config-subject').value;
            config.body = document.getElementById('config-body').value;
            config.is_html = document.getElementById('config-is-html').checked;
            break;
            
        case 'run_script':
            config.script_path = document.getElementById('config-script-path').value;
            const args = document.getElementById('config-args').value;
            config.args = args ? args.split(',').map(s => s.trim()) : [];
            config.working_dir = document.getElementById('config-working-dir').value || null;
            config.timeout = parseInt(document.getElementById('config-timeout').value);
            break;
            
        case 'fetch_api':
            config.url = document.getElementById('config-url').value;
            const headers = document.getElementById('config-headers').value;
            const params = document.getElementById('config-params').value;
            config.headers = headers ? JSON.parse(headers) : null;
            config.params = params ? JSON.parse(params) : null;
            config.timeout = parseInt(document.getElementById('config-timeout').value);
            config.verify_ssl = document.getElementById('config-verify-ssl').checked;
            break;
            
        case 'cleanup':
            config.target_dir = document.getElementById('config-target-dir').value;
            config.days_old = parseInt(document.getElementById('config-days-old').value);
            config.pattern = document.getElementById('config-pattern').value;
            config.recursive = document.getElementById('config-recursive').checked;
            config.dry_run = document.getElementById('config-dry-run').checked;
            break;
    }
    
    return config;
}

function resetJobForm() {
    document.getElementById('job-form').reset();
    document.getElementById('config-container').innerHTML = '';
}

// History Management
async function loadHistory() {
    const container = document.getElementById('history-container');
    container.innerHTML = '<div class="loading"><div class="spinner"></div></div>';

    try {
        const response = await fetch(`${API_BASE_URL}/runs?size=50`);
        const data = await response.json();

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

// Modal Management
function closeModal() {
    document.getElementById('job-modal').classList.remove('show');
    selectedJob = null;
}

function editJob(jobId) {
    if (typeof jobId === 'object') {
        jobId = selectedJob?.id;
    }
    
    if (!jobId) return;
    
    // Switch to create tab and populate form
    switchTab('create');
    // TODO: Populate form with job data for editing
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
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    container.appendChild(toast);
    
    // Show toast
    setTimeout(() => toast.classList.add('show'), 100);
    
    // Remove toast after 5 seconds
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => container.removeChild(toast), 300);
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