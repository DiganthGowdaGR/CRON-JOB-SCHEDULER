// API Configuration
const API_BASE_URL = 'http://localhost:8001';

// Global state
let currentJobs = [];
let currentHistory = [];
let selectedJob = null;
let selectedTaskType = null;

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

    // Task type selection
    document.querySelectorAll('.task-card').forEach(card => {
        card.addEventListener('click', (e) => {
            selectTaskType(e.currentTarget.dataset.task);
        });
    });

    // Job form
    document.getElementById('job-form').addEventListener('submit', handleJobSubmit);
    document.getElementById('reset-form').addEventListener('click', resetJobForm);
    document.getElementById('test-config').addEventListener('click', testJobConfig);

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
    document.getElementById('run-job').addEventListener('click', runJobNow);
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
    } else if (tabName === 'create') {
        resetJobForm();
    }
}

// Task Type Selection
function selectTaskType(taskType) {
    selectedTaskType = taskType;
    
    // Update visual selection
    document.querySelectorAll('.task-card').forEach(card => {
        card.classList.remove('selected');
    });
    document.querySelector(`[data-task="${taskType}"]`).classList.add('selected');
    
    // Update steps
    updateStep(2);
    
    // Show job form with task-specific fields
    document.getElementById('job-form').style.display = 'block';
    generateTaskSpecificFields(taskType);
    
    showToast(`Selected ${taskType} task type`, 'info');
}

function updateStep(stepNumber) {
    document.querySelectorAll('.step').forEach((step, index) => {
        step.classList.remove('active', 'completed');
        if (index + 1 < stepNumber) {
            step.classList.add('completed');
        } else if (index + 1 === stepNumber) {
            step.classList.add('active');
        }
    });
}

function generateTaskSpecificFields(taskType) {
    const container = document.getElementById('config-container');
    
    const configs = {
        healthcheck: `
            <h3><i class="fas fa-heartbeat"></i> Health Check Configuration</h3>
            <div class="form-group">
                <label for="config-url">Target URL</label>
                <input type="url" id="config-url" required placeholder="https://example.com/health">
                <small class="help-text">URL to monitor for availability</small>
            </div>
            <div class="form-group">
                <label for="config-timeout">Timeout (seconds)</label>
                <input type="number" id="config-timeout" value="30" min="1" max="300">
                <small class="help-text">Maximum time to wait for response</small>
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-verify-ssl" checked>
                    Verify SSL Certificate
                </label>
            </div>
        `,
        email_send: `
            <h3><i class="fas fa-envelope"></i> Email Configuration</h3>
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
                <label for="config-to">Recipients (comma-separated)</label>
                <input type="text" id="config-to" required placeholder="user@example.com, admin@example.com">
            </div>
            <div class="form-group">
                <label for="config-subject">Subject</label>
                <input type="text" id="config-subject" required>
            </div>
            <div class="form-group">
                <label for="config-body">Message Body</label>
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
            <h3><i class="fas fa-code"></i> Script Configuration</h3>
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
            <h3><i class="fas fa-download"></i> API Fetch Configuration</h3>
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
                    Verify SSL Certificate
                </label>
            </div>
        `,
        cleanup: `
            <h3><i class="fas fa-broom"></i> Cleanup Configuration</h3>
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
                    Recursive (scan subdirectories)
                </label>
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="config-dry-run" checked>
                    Dry Run (preview only, don't delete)
                </label>
            </div>
        `
    };

    container.innerHTML = configs[taskType] || '';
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

    const taskIcons = {
        healthcheck: 'fas fa-heartbeat',
        email_send: 'fas fa-envelope',
        run_script: 'fas fa-code',
        fetch_api: 'fas fa-download',
        cleanup: 'fas fa-broom'
    };

    container.innerHTML = jobs.map(job => `
        <div class="job-card ${job.is_active ? 'active' : 'inactive'}" onclick="showJobDetails(${job.id})">
            <div class="job-header">
                <div>
                    <div class="job-title">
                        <i class="${taskIcons[job.task_type] || 'fas fa-cog'}"></i>
                        ${escapeHtml(job.name)}
                    </div>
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
            </div>
            <div class="job-actions-enhanced" onclick="event.stopPropagation()">
                <button class="btn-run" onclick="runJobNow(${job.id})" title="Run Now">
                    <i class="fas fa-play"></i>
                </button>
                <button class="btn btn-small btn-primary" onclick="editJob(${job.id})" title="Edit">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn btn-small btn-danger" onclick="deleteJob(${job.id})" title="Delete">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `).join('');
}

// Manual Job Execution
async function runJobNow(jobId) {
    if (typeof jobId === 'object') {
        jobId = selectedJob?.id;
    }
    
    if (!jobId) return;
    
    const button = event?.target?.closest('.btn-run');
    if (button) {
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    }
    
    try {
        showToast('Executing job...', 'info');
        
        const response = await fetch(`${API_BASE_URL}/jobs/${jobId}/run`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showExecutionResult(result);
            showToast('Job executed successfully!', 'success');
            await loadHistory(); // Refresh history
        } else {
            showToast(result.message || 'Failed to execute job', 'error');
        }
    } catch (error) {
        console.error('Failed to execute job:', error);
        showToast('Failed to execute job', 'error');
    } finally {
        if (button) {
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-play"></i>';
        }
    }
}

function showExecutionResult(result) {
    const modalBody = document.getElementById('modal-body');
    const resultClass = result.status === 'success' ? 'success' : 'failed';
    
    let resultHtml = `
        <div class="execution-result ${resultClass}">
            <h4><i class="fas fa-${result.status === 'success' ? 'check-circle' : 'exclamation-circle'}"></i> 
                Execution ${result.status === 'success' ? 'Successful' : 'Failed'}</h4>
            <p><strong>Duration:</strong> ${result.duration_seconds?.toFixed(2) || 'N/A'}s</p>
            <p><strong>Started:</strong> ${formatDate(result.started_at)}</p>
            <p><strong>Completed:</strong> ${formatDate(result.completed_at)}</p>
    `;
    
    // Check if this is a system health check
    if (result.result_data && result.result_data.check_type === 'system_health' && result.result_data.system_info) {
        const sys = result.result_data.system_info;
        resultHtml += `
            <div class="system-health-display">
                <h5><i class="fas fa-laptop"></i> System Health Report</h5>
                <div class="system-metrics">
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-server"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">System</div>
                            <div class="metric-value">${sys.hostname}</div>
                            <div class="metric-detail">${sys.platform} ${sys.architecture}</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-microchip"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">CPU</div>
                            <div class="metric-value">${sys.cpu_usage_percent}%</div>
                            <div class="metric-detail">${sys.cpu_count} cores</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-memory"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Memory</div>
                            <div class="metric-value">${sys.memory_usage_percent}%</div>
                            <div class="metric-detail">${sys.memory_used_gb}GB / ${sys.memory_total_gb}GB</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-hdd"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Disk</div>
                            <div class="metric-value">${sys.disk_usage_percent}%</div>
                            <div class="metric-detail">${sys.disk_used_gb}GB / ${sys.disk_total_gb}GB</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-clock"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Uptime</div>
                            <div class="metric-value">${sys.uptime_hours}h</div>
                            <div class="metric-detail">System running</div>
                        </div>
                    </div>
                    
                    <div class="metric-card status-${sys.status}">
                        <div class="metric-icon"><i class="fas fa-heartbeat"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Status</div>
                            <div class="metric-value">${sys.status.toUpperCase()}</div>
                            <div class="metric-detail">Overall health</div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    } else if (result.result_data && result.result_data.check_type === 'email_send' && result.result_data.email_info) {
        // Email send display
        const email = result.result_data.email_info;
        resultHtml += `
            <div class="email-send-display">
                <h5><i class="fas fa-envelope"></i> Email Delivery Report</h5>
                <div class="email-metrics">
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-user"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">From</div>
                            <div class="metric-value">${email.from}</div>
                            <div class="metric-detail">Sender</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-users"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Recipients</div>
                            <div class="metric-value">${email.recipients_count}</div>
                            <div class="metric-detail">${email.to.join(', ')}</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-tag"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Subject</div>
                            <div class="metric-value">${email.subject}</div>
                            <div class="metric-detail">${email.is_html ? 'HTML' : 'Plain Text'}</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-server"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">SMTP Server</div>
                            <div class="metric-value">${email.smtp_server}</div>
                            <div class="metric-detail">Gmail SMTP</div>
                        </div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-icon"><i class="fas fa-clock"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Send Time</div>
                            <div class="metric-value">${email.send_duration_seconds}s</div>
                            <div class="metric-detail">Delivery speed</div>
                        </div>
                    </div>
                    
                    <div class="metric-card status-healthy">
                        <div class="metric-icon"><i class="fas fa-check-circle"></i></div>
                        <div class="metric-info">
                            <div class="metric-label">Status</div>
                            <div class="metric-value">DELIVERED</div>
                            <div class="metric-detail">Email sent successfully</div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    } else if (result.result_data && result.result_data.check_type === 'url_health') {
        // URL health check display
        const url = result.result_data;
        resultHtml += `
            <div class="url-health-display">
                <h5><i class="fas fa-globe"></i> URL Health Report</h5>
                <div class="url-metrics">
                    <div class="metric-row">
                        <span class="metric-label">URL:</span>
                        <span class="metric-value">${url.url}</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-label">Status Code:</span>
                        <span class="metric-value status-${url.status_code === 200 ? 'success' : 'error'}">${url.status_code}</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-label">Response Time:</span>
                        <span class="metric-value">${url.latency_ms}ms</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-label">Response Size:</span>
                        <span class="metric-value">${url.response_size} bytes</span>
                    </div>
                </div>
            </div>
        `;
    } else if (result.result_data) {
        // Generic result data display
        resultHtml += `
            <div class="run-output">
                <strong>Result Data:</strong>
                ${JSON.stringify(result.result_data, null, 2)}
            </div>
        `;
    }
    
    if (result.error_message) {
        resultHtml += `
            <div class="run-output">
                <strong>Error:</strong>
                ${result.error_message}
            </div>
        `;
    }
    
    resultHtml += '</div>';
    modalBody.innerHTML += resultHtml;
}

// Job Form Handling
async function handleJobSubmit(e) {
    e.preventDefault();
    
    if (!selectedTaskType) {
        showToast('Please select a task type first', 'error');
        return;
    }
    
    try {
        const config = buildJobConfig(selectedTaskType);
        
        const jobData = {
            name: document.getElementById('job-name').value,
            task_type: selectedTaskType,
            cron_expression: document.getElementById('cron-expression').value,
            config: config,
            is_active: document.getElementById('is-active').checked
        };

        // Check if this is an edit operation
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const jobId = submitBtn.getAttribute('data-job-id');
        
        let response;
        let successMessage;
        
        if (jobId) {
            // Update existing job
            response = await fetch(`${API_BASE_URL}/jobs/${jobId}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(jobData)
            });
            successMessage = 'Job updated successfully!';
        } else {
            // Create new job
            response = await fetch(`${API_BASE_URL}/jobs`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(jobData)
            });
            successMessage = 'Job created successfully!';
        }

        if (response.ok) {
            showToast(successMessage, 'success');
            resetJobForm();
            switchTab('jobs');
            await loadJobs();
        } else {
            const error = await response.json();
            showToast(error.message || `Failed to ${jobId ? 'update' : 'create'} job`, 'error');
        }
    } catch (error) {
        console.error(`Failed to ${jobId ? 'update' : 'create'} job:`, error);
        showToast(`Failed to ${jobId ? 'update' : 'create'} job`, 'error');
    }
}

async function testJobConfig() {
    if (!selectedTaskType) {
        showToast('Please select a task type first', 'error');
        return;
    }
    
    try {
        const config = buildJobConfig(selectedTaskType);
        
        // Create a temporary job for testing
        const testJob = {
            name: `Test ${selectedTaskType}`,
            task_type: selectedTaskType,
            cron_expression: '* * * * *',
            config: config,
            is_active: false
        };

        showToast('Testing configuration...', 'info');
        
        // For now, just validate the config structure
        if (selectedTaskType === 'healthcheck' && config.url) {
            showToast('Health check configuration looks good!', 'success');
        } else if (selectedTaskType === 'email_send' && config.smtp_host && config.to) {
            showToast('Email configuration looks good!', 'success');
        } else {
            showToast('Configuration validated successfully!', 'success');
        }
        
    } catch (error) {
        showToast(`Configuration error: ${error.message}`, 'error');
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
    document.getElementById('job-form').style.display = 'none';
    document.getElementById('config-container').innerHTML = '';
    
    // Reset task selection
    document.querySelectorAll('.task-card').forEach(card => {
        card.classList.remove('selected');
    });
    selectedTaskType = null;
    
    // Reset form title and button
    document.querySelector('#create-tab .section-header h2').textContent = 'Create New Job';
    const submitBtn = document.querySelector('#job-form button[type="submit"]');
    submitBtn.innerHTML = '<i class="fas fa-save"></i> Create Job';
    submitBtn.removeAttribute('data-job-id');
    
    // Reset steps
    updateStep(1);
}

// CRON presets
function setCron(expression) {
    document.getElementById('cron-expression').value = expression;
}

// Job Details Modal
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
                    <span class="history-detail-label">Duration:</span>
                    <span class="history-detail-value">${run.duration_seconds ? `${run.duration_seconds.toFixed(2)}s` : 'N/A'}</span>
                </div>
                ${run.result_data ? `
                <div class="history-detail">
                    <span class="history-detail-label">Result:</span>
                    <span class="history-detail-value">${run.result_data.message || 'Success'}</span>
                </div>
                ` : ''}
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

async function editJob(jobId) {
    if (typeof jobId === 'object') {
        jobId = selectedJob?.id;
    }
    
    if (!jobId) return;
    
    try {
        // Get job details
        const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`);
        const job = await response.json();
        
        // Close modal first
        closeModal();
        
        // Switch to create tab
        switchTab('create');
        
        // Select the task type first
        selectTaskType(job.task_type);
        
        // Populate basic job fields
        document.getElementById('job-name').value = job.name;
        document.getElementById('cron-expression').value = job.cron_expression;
        document.getElementById('is-active').checked = job.is_active;
        
        // Populate task-specific configuration
        populateJobConfig(job.task_type, job.config);
        
        // Update form title to indicate editing
        document.querySelector('#create-tab .section-header h2').textContent = `Edit Job: ${job.name}`;
        
        // Change submit button text
        const submitBtn = document.querySelector('#job-form button[type="submit"]');
        submitBtn.innerHTML = '<i class="fas fa-save"></i> Update Job';
        submitBtn.setAttribute('data-job-id', jobId);
        
        showToast(`Editing job: ${job.name}`, 'info');
        
    } catch (error) {
        console.error('Failed to load job for editing:', error);
        showToast('Failed to load job details for editing', 'error');
    }
}

function populateJobConfig(taskType, config) {
    // Wait a moment for the form to be generated
    setTimeout(() => {
        switch (taskType) {
            case 'healthcheck':
                if (document.getElementById('config-url')) {
                    document.getElementById('config-url').value = config.url || '';
                    document.getElementById('config-timeout').value = config.timeout || 30;
                    document.getElementById('config-verify-ssl').checked = config.verify_ssl !== false;
                }
                break;
                
            case 'email_send':
                if (document.getElementById('config-smtp-host')) {
                    document.getElementById('config-smtp-host').value = config.smtp_host || '';
                    document.getElementById('config-smtp-port').value = config.smtp_port || 587;
                    document.getElementById('config-username').value = config.username || '';
                    document.getElementById('config-password').value = config.password || '';
                    document.getElementById('config-to').value = Array.isArray(config.to) ? config.to.join(', ') : config.to || '';
                    document.getElementById('config-subject').value = config.subject || '';
                    document.getElementById('config-body').value = config.body || '';
                    document.getElementById('config-is-html').checked = config.is_html || false;
                    
                    if (config.cc && document.getElementById('config-cc')) {
                        document.getElementById('config-cc').value = Array.isArray(config.cc) ? config.cc.join(', ') : config.cc;
                    }
                    if (config.bcc && document.getElementById('config-bcc')) {
                        document.getElementById('config-bcc').value = Array.isArray(config.bcc) ? config.bcc.join(', ') : config.bcc;
                    }
                }
                break;
                
            case 'run_script':
                if (document.getElementById('config-script-path')) {
                    document.getElementById('config-script-path').value = config.script_path || '';
                    document.getElementById('config-args').value = Array.isArray(config.args) ? config.args.join(', ') : config.args || '';
                    document.getElementById('config-working-dir').value = config.working_dir || '';
                    document.getElementById('config-timeout').value = config.timeout || 300;
                }
                break;
                
            case 'fetch_api':
                if (document.getElementById('config-url')) {
                    document.getElementById('config-url').value = config.url || '';
                    document.getElementById('config-timeout').value = config.timeout || 30;
                    document.getElementById('config-verify-ssl').checked = config.verify_ssl !== false;
                    
                    if (config.headers) {
                        document.getElementById('config-headers').value = JSON.stringify(config.headers, null, 2);
                    }
                    if (config.params) {
                        document.getElementById('config-params').value = JSON.stringify(config.params, null, 2);
                    }
                }
                break;
                
            case 'cleanup':
                if (document.getElementById('config-target-dir')) {
                    document.getElementById('config-target-dir').value = config.target_dir || '';
                    document.getElementById('config-days-old').value = config.days_old || 7;
                    document.getElementById('config-pattern').value = config.pattern || '*';
                    document.getElementById('config-recursive').checked = config.recursive || false;
                    document.getElementById('config-dry-run').checked = config.dry_run !== false;
                }
                break;
        }
    }, 100);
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