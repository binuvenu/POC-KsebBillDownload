const csvFile = document.getElementById('csvFile');
const csvText = document.getElementById('csvText');
const validateBtn = document.getElementById('validateBtn');
const startBtn = document.getElementById('startBtn');

const tabFile = document.getElementById('tabFile');
const tabText = document.getElementById('tabText');
const panelFile = document.getElementById('panelFile');
const panelText = document.getElementById('panelText');

const validationSummary = document.getElementById('validationSummary');
const issues = document.getElementById('issues');
const issuesList = document.getElementById('issuesList');

const processingCard = document.getElementById('processingCard');
const progressBar = document.getElementById('progressBar');
const progressText = document.getElementById('progressText');
const resultFeed = document.getElementById('resultFeed');

const finalCard = document.getElementById('finalCard');
const finalSummary = document.getElementById('finalSummary');
const zipLink = document.getElementById('zipLink');
const reportLink = document.getElementById('reportLink');
const noZipNotice = document.getElementById('noZipNotice');

let currentJobId = '';
let pollTimer = null;
let activeTab = 'file';

function show(el) { el.classList.remove('hidden'); }
function hide(el) { el.classList.add('hidden'); }

tabFile.addEventListener('click', () => {
  activeTab = 'file';
  tabFile.classList.add('active');
  tabText.classList.remove('active');
  show(panelFile);
  hide(panelText);
});

tabText.addEventListener('click', () => {
  activeTab = 'text';
  tabText.classList.add('active');
  tabFile.classList.remove('active');
  hide(panelFile);
  show(panelText);
});


function renderValidation(job) {
  validationSummary.innerHTML = `
    <p>File validated.</p>
    <p>Total Records: <strong>${job.totalRecords}</strong></p>
    <p>Valid Records: <strong>${job.validRecords}</strong></p>
    <p>Invalid Records: <strong>${job.invalidRecords}</strong></p>
  `;
  show(validationSummary);

  issuesList.innerHTML = '';
  const allIssues = [];
  (job.parseErrors || []).forEach((e) => allIssues.push(e));
  (job.invalidRows || []).forEach((row) => allIssues.push(`Row ${row.row} - ${row.error}`));

  if (allIssues.length > 0) {
    allIssues.slice(0, 50).forEach((message) => {
      const li = document.createElement('li');
      li.textContent = message;
      issuesList.appendChild(li);
    });
    show(issues);
  } else {
    hide(issues);
  }

  if (job.validRecords > 0) {
    show(startBtn);
  } else {
    hide(startBtn);
  }
}

function renderProgress(job) {
  const total = job.validRecords || 0;
  const done = job.processed || 0;
  const percent = total === 0 ? 0 : Math.floor((done / total) * 100);
  progressBar.max = total || 1;
  progressBar.value = done;
  progressText.textContent = `${done} / ${total} (${percent}%)`;

  resultFeed.innerHTML = '';
  (job.recentResults || []).slice().reverse().forEach((row) => {
    const li = document.createElement('li');
    li.className = row.Status === 'Success' ? 'ok' : 'bad';
    li.textContent = `${row.Status === 'Success' ? '✓' : '✗'} ${row.Name} - ${row.Status === 'Success' ? 'Downloaded' : (row.Error || 'Failed')}`;
    resultFeed.appendChild(li);
  });
}

function renderFinal(job) {
  finalSummary.innerHTML = `
    <p>Total Consumers: <strong>${job.totalRecords}</strong></p>
    <p>Successful: <strong>${job.successful}</strong></p>
    <p>Failed: <strong>${job.failed + job.invalidRecords}</strong></p>
  `;

  if (job.downloads && job.downloads.zip) {
    zipLink.href = job.downloads.zip;
    show(zipLink);
    hide(noZipNotice);
  } else {
    hide(zipLink);
    show(noZipNotice);
  }

  if (job.downloads && job.downloads.report) {
    reportLink.href = job.downloads.report;
    show(reportLink);
  } else {
    hide(reportLink);
  }

  show(finalCard);
}

async function fetchJob() {
  const resp = await fetch(`/api/jobs/${currentJobId}`);
  if (!resp.ok) {
    throw new Error('Failed to fetch job status');
  }
  return resp.json();
}

async function pollStatus() {
  try {
    const job = await fetchJob();
    renderProgress(job);
    if (job.status === 'Completed' || job.status === 'Completed_No_Success' || job.status === 'Failed') {
      if (pollTimer) {
        clearInterval(pollTimer);
      }
      renderFinal(job);
    }
  } catch (error) {
    console.error(error);
  }
}

validateBtn?.addEventListener('click', async () => {
  const form = new FormData();

  if (activeTab === 'file') {
    const file = csvFile.files?.[0];
    if (!file) { alert('Please choose a CSV file first.'); return; }
    form.append('file', file);
  } else {
    const text = csvText.value.trim();
    if (!text) { alert('Please paste CSV data first.'); return; }
    form.append('csv_text', text);
  }

  validateBtn.disabled = true;
  validateBtn.textContent = 'Validating...';

  try {
    const resp = await fetch('/api/jobs/upload', { method: 'POST', body: form });
    const data = await resp.json();
    if (!resp.ok) {
      const msg = data?.detail?.errors?.join('; ') || data?.detail || 'Upload failed';
      throw new Error(msg);
    }
    currentJobId = data.jobId;
    renderValidation(data);
    hide(processingCard);
    hide(finalCard);
  } catch (error) {
    alert(error.message || 'Validation failed');
  } finally {
    validateBtn.disabled = false;
    validateBtn.textContent = 'Validate';
  }
});

startBtn?.addEventListener('click', async () => {
  if (!currentJobId) {
    return;
  }

  startBtn.disabled = true;
  startBtn.textContent = 'Starting...';
  show(processingCard);
  hide(finalCard);

  try {
    const resp = await fetch(`/api/jobs/${currentJobId}/start`, { method: 'POST' });
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data?.detail || 'Failed to start processing');
    }
    renderProgress(data);
    if (pollTimer) {
      clearInterval(pollTimer);
    }
    pollTimer = setInterval(pollStatus, 1000);
  } catch (error) {
    alert(error.message || 'Failed to start processing');
  } finally {
    startBtn.disabled = false;
    startBtn.textContent = 'Start Processing';
  }
});
