// Dashboard: upload a file, scrape TikTok comments, and manage the analysis history.

// ── UPLOAD ──
const fileInput = document.getElementById('fileInput');
const dropZone = document.getElementById('dropZone');
const analyseBtn = document.getElementById('analyseBtn');
let selectedFile = null;

function selectFile(file) {
  if (!file) return;
  selectedFile = file;
  document.getElementById('dzFileBadge').textContent = 'UPLOADED: ' + file.name;
  dropZone.classList.add('has-file');
  analyseBtn.disabled = false;
}

fileInput.addEventListener('change', e => selectFile(e.target.files[0]));
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', e => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  selectFile(e.dataTransfer.files[0]);
});

function clearForm() {
  selectedFile = null;
  fileInput.value = '';
  dropZone.classList.remove('has-file');
  document.getElementById('dzFileBadge').textContent = '';
  document.getElementById('analysisName').value = '';
  analyseBtn.disabled = true;
}

async function runAnalysis() {
  if (!selectedFile) return showToast('Please select a file first.', 'error');
  const today = new Date().toLocaleDateString('en-GB').replace(/\//g, '');
  const form = new FormData();
  form.append('file', selectedFile);
  form.append('analysis_name', document.getElementById('analysisName').value.trim() || 'Analysis ' + today);

  analyseBtn.disabled = true;
  analyseBtn.textContent = 'Analysing...';
  const stopProgress = showProgress('Reading file and running inference...');
  try {
    const res = await send('/analyse', { body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Analysis failed');
    showToast('Analysis complete!', 'success');
    openAnalysis(data.analysis_id);
  } catch (err) {
    showToast(err.message, 'error');
    analyseBtn.disabled = false;
    analyseBtn.innerHTML = '<i class="bi bi-play-fill"></i> Run Analysis';
    stopProgress();
  }
}

// The server does not report progress, so the bar only moves towards 88%.
function showProgress(msg) {
  const bar = document.getElementById('progressBar');
  const status = document.getElementById('statusText');
  let width = 0;
  bar.style.display = status.style.display = 'block';
  status.textContent = msg;
  const timer = setInterval(() => {
    width = Math.min(width + Math.random() * 8, 88);
    document.getElementById('progressFill').style.width = width + '%';
  }, 300);
  return () => {
    clearInterval(timer);
    bar.style.display = status.style.display = 'none';
  };
}

// ── TABS ──
const TABS = {
  analysis: ['New Batch Analysis', 'Upload a CSV or Excel file containing public comments about the BUDI95 program.'],
  scraping: ['TikTok Comment Scraping', 'Extract public comments from TikTok videos.'],
};

function switchDashTab(tab) {
  const isAnalysis = tab === 'analysis';
  document.getElementById('panelAnalysis').style.display = isAnalysis ? 'block' : 'none';
  document.getElementById('panelScraping').style.display = isAnalysis ? 'none' : 'block';
  document.getElementById('tabNewAnalysis').classList.toggle('active', isAnalysis);
  document.getElementById('tabScraping').classList.toggle('active', !isAnalysis);
  document.getElementById('dashPageTitle').textContent = TABS[tab][0];
  document.getElementById('dashPageSub').textContent = TABS[tab][1];
}

// ── SCRAPING ──
async function runScraping() {
  const url = document.getElementById('videoUrl').value.trim();
  const count = document.getElementById('commentsCount').value.trim();
  if (!url) return showScrapingError('Please enter a TikTok video URL.');
  if (!url.toLowerCase().includes('tiktok.com')) return showScrapingError('Please enter a valid TikTok video URL.');
  if (!/^[1-9]\d*$/.test(count)) return showScrapingError('Please enter a valid number for comments to scrape.');

  const btn = document.getElementById('scrapeBtn');
  const progress = document.getElementById('progressSection');
  btn.disabled = true;
  progress.style.display = 'flex';
  document.getElementById('errorBox').style.display = 'none';
  const stopMessages = cycleMessages('progressText', [
    'Connecting to Apify API...',
    'Starting TikTok comment scraper...',
    'Extracting comments from video...',
    'Processing and formatting data...',
    'Preparing Excel file for download...',
  ], 3000);

  const form = new FormData();
  form.append('video_url', url);
  form.append('comments_count', count);
  try {
    const res = await send('/scraping/run', { body: form });
    if (!res.ok) throw new Error((await res.json()).error || 'Scraping failed.');
    await saveResponseAsFile(res, 'tiktok_comments.xlsx');
    showToast('Comments scraped and downloaded successfully.', 'success');
  } catch (err) {
    showScrapingError(err.message);
  } finally {
    stopMessages();
    progress.style.display = 'none';
    btn.disabled = false;
  }
}

function showScrapingError(msg) {
  document.getElementById('errorBox').style.display = 'flex';
  document.getElementById('errorMsg').textContent = msg;
}

function clearScrapingForm() {
  document.getElementById('videoUrl').value = '';
  document.getElementById('commentsCount').value = '100';
  document.getElementById('errorBox').style.display = 'none';
}

// ── HISTORY ──
function openAnalysis(id) {
  window.location.href = '/results/' + id;
}

const deleteModal = document.getElementById('deleteAnalysisModal');
let deleteId = null;

function deleteAnalysis(e, id) {
  e.stopPropagation();
  deleteId = id;
  document.getElementById('deleteAnalysisName').textContent = `"${historyName(id).dataset.name}"`;
  deleteModal.classList.add('open');
}

function closeDeleteAnalysisModal() {
  deleteModal.classList.remove('open');
}

async function confirmDeleteAnalysis() {
  closeDeleteAnalysisModal();
  const res = await send('/delete/' + deleteId, { method: 'DELETE' });
  if (!res.ok) return showToast('The analysis could not be deleted.', 'error');
  document.querySelector(`[data-id="${deleteId}"]`).remove();
  showToast('Analysis deleted.', 'success');
}

deleteModal.addEventListener('click', e => {
  if (e.target === deleteModal) closeDeleteAnalysisModal();
});

// ── RENAME ──
function historyName(id) {
  return document.getElementById('hi-name-' + id);
}

function startRename(e, id) {
  e.stopPropagation();
  const nameDiv = historyName(id);
  if (nameDiv.querySelector('input')) return;
  hideHistoryTooltip();
  nameDiv.classList.add('is-editing');
  nameDiv.textContent = '';

  const input = document.createElement('input');
  input.type = 'text';
  input.className = 'hi-name-input';
  input.maxLength = 100;
  input.value = nameDiv.dataset.name;
  let cancelled = false;
  input.addEventListener('click', ev => ev.stopPropagation());
  input.addEventListener('keydown', ev => {
    if (ev.key !== 'Enter' && ev.key !== 'Escape') return;
    ev.preventDefault();
    cancelled = ev.key === 'Escape';
    if (cancelled) showHistoryName(id, nameDiv.dataset.name);
    else input.blur();
  });
  input.addEventListener('blur', () => { if (!cancelled) saveRename(id, input); });

  nameDiv.appendChild(input);
  input.focus();
  input.select();
}

async function saveRename(id, input) {
  if (input.disabled) return;
  input.disabled = true;
  try {
    const res = await sendJson(`/analysis/${id}/rename`, { name: input.value });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Failed to rename analysis.');
    showHistoryName(id, data.name);
    showToast('Analysis renamed.', 'success');
  } catch (err) {
    input.disabled = false;
    showRenameError(id, err.message);
    input.focus();
  }
}

function showHistoryName(id, name) {
  const nameDiv = historyName(id);
  nameDiv.classList.remove('is-editing');
  nameDiv.dataset.name = name;
  nameDiv.textContent = name;
}

function showRenameError(id, msg) {
  const nameDiv = historyName(id);
  const error = nameDiv.querySelector('.hi-name-error') || nameDiv.appendChild(document.createElement('div'));
  error.className = 'hi-name-error';
  error.textContent = msg;
}

// ── FULL NAME ON HOVER ──
const historyTooltip = document.getElementById('historyTooltip');
let tooltipTimer = null;

function showHistoryTooltip(nameDiv) {
  historyTooltip.textContent = nameDiv.dataset.name;
  historyTooltip.classList.add('show');
  const name = nameDiv.getBoundingClientRect();
  const maxLeft = window.innerWidth - 8 - historyTooltip.offsetWidth;
  historyTooltip.style.left = Math.max(8, Math.min(name.left, maxLeft)) + 'px';
  historyTooltip.style.top = (name.bottom + 4) + 'px';
}

function hideHistoryTooltip() {
  clearTimeout(tooltipTimer);
  historyTooltip.classList.remove('show');
}

document.querySelectorAll('.hi-name').forEach(nameDiv => {
  nameDiv.addEventListener('mouseenter', () => {
    const isCut = nameDiv.scrollWidth > nameDiv.clientWidth;
    if (!isCut || nameDiv.classList.contains('is-editing')) return;
    tooltipTimer = setTimeout(() => showHistoryTooltip(nameDiv), 350);
  });
  nameDiv.addEventListener('mouseleave', hideHistoryTooltip);
});
