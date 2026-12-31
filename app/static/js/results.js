// Results page: section menu, aspect chart, predictions table and AI report.

const { analysisId, summary, aspects: ASPECTS, aspectColors } = pageData();
const SENTIMENT_COLORS = { Negative: '#A0522D', Neutral: '#B8860B', Positive: '#2D5016' };
const SENTIMENT_PILLS = { Negative: 'pill-neg', Neutral: 'pill-neu', Positive: 'pill-pos' };
const PAGE_SIZE = 25;
const container = document.querySelector('.main');

// ── SECTION MENU ──
const SECTIONS = ['summary', 'aspect-analysis', 'key-findings', 'predictions', 'export'];
let scrollspyPaused = false;

function setActiveNav(name) {
  document.querySelectorAll('.nav-item').forEach(item => {
    item.classList.toggle('active', item.id === 'nav-' + name);
  });
}

function scrollToSection(name) {
  // "summary" goes to the very top, so the cards above the section are visible.
  const top = name === 'summary' ? 0 : document.getElementById('section-' + name).offsetTop - 24;
  setActiveNav(name);
  scrollspyPaused = true;
  container.scrollTo({ top, behavior: 'smooth' });
  setTimeout(() => { scrollspyPaused = false; }, 700);
}

function updateActiveNav() {
  document.getElementById('scrollTopBtn').style.display = container.scrollTop > 400 ? 'flex' : 'none';
  if (scrollspyPaused) return;
  const toBottom = container.scrollHeight - container.scrollTop - container.clientHeight;
  if (toBottom <= 100) return setActiveNav('export');
  // The active section is the last one whose top has passed 35% of the height.
  const line = container.getBoundingClientRect().top + container.clientHeight * 0.35;
  const passed = SECTIONS.filter(name =>
    document.getElementById('section-' + name).getBoundingClientRect().top <= line);
  setActiveNav(passed.pop() || 'summary');
}

container.addEventListener('scroll', updateActiveNav, { passive: true });
updateActiveNav();

// ── ASPECT CHART ──
const TICKS = { color: '#444840', font: { family: 'JetBrains Mono', size: 11 } };
const GRID = { color: '#C5C8BD' };

function chartData(aspects) {
  return {
    labels: aspects,
    datasets: Object.entries(SENTIMENT_COLORS).map(([sentiment, color]) => ({
      label: sentiment,
      data: aspects.map(a => (summary.aspect_sentiment[a] || {})[sentiment] || 0),
      backgroundColor: color + 'CC',
      borderRadius: 0,
      borderSkipped: false,
    })),
  };
}

const aspectChart = new Chart(document.getElementById('stackedChart'), {
  type: 'bar',
  data: chartData(ASPECTS),
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { position: 'top', labels: TICKS } },
    scales: {
      x: { stacked: true, ticks: TICKS, grid: GRID },
      y: { stacked: true, ticks: TICKS, grid: GRID },
    },
  },
});

function filterAspect(aspect) {
  document.querySelectorAll('.asp-filter-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.aspect === aspect);
  });
  aspectChart.data = chartData(aspect === 'all' ? ASPECTS : [aspect]);
  aspectChart.update();
  // The total row has no aspect of its own, so it only shows with "all".
  document.querySelectorAll('.crosstab-row').forEach(row => {
    row.style.display = aspect === 'all' || row.dataset.aspect === aspect ? '' : 'none';
  });
}

// ── PREDICTIONS TABLE ──
let currentPage = 1;

async function loadComments(page) {
  currentPage = page;
  const query = new URLSearchParams({
    page,
    per_page: PAGE_SIZE,
    aspect: document.getElementById('filterAspect').value,
    sentiment: document.getElementById('filterSentiment').value,
  });
  const res = await fetch(`/api/analysis/${analysisId}/comments?${query}`);
  const data = await res.json();
  const pages = Math.ceil(data.total / PAGE_SIZE);
  document.getElementById('pageInfo').textContent = `Page ${page} of ${pages} (${data.total} total)`;
  document.getElementById('tableCount').textContent = `${data.total} records`;
  document.getElementById('prevBtn').disabled = page <= 1;
  document.getElementById('nextBtn').disabled = page >= pages;
  document.getElementById('commentsBody').innerHTML =
    data.comments.map((c, i) => commentRow(c, (page - 1) * PAGE_SIZE + i + 1)).join('') ||
    '<tr><td colspan="7" class="table-message">No records found.</td></tr>';
}

function commentRow(c, number) {
  const color = aspectColors[c.aspect] || '#3573B8';
  const video = c.video_url
    ? `<a class="video-link" href="${escHtml(c.video_url)}" target="_blank" rel="noopener" title="${escHtml(c.video_url)}">
         <i class="bi bi-play-circle"></i> View</a>`
    : '<span style="color:var(--outline); font-size:11px">—</span>';
  return `<tr>
    <td class="row-num">${number}</td>
    <td class="comment-cell">${escHtml(c.text)}</td>
    <td><span class="asp-badge" style="background:${color}22;color:${color};border:1px solid ${color}">${escHtml(c.aspect)}</span></td>
    <td><span class="pill ${SENTIMENT_PILLS[c.sentiment]}">${escHtml(c.sentiment)}</span></td>
    <td class="conf-text">${c.aspect_conf}%</td>
    <td class="conf-text">${c.sentiment_conf}%</td>
    <td>${video}</td>
  </tr>`;
}

// Load the table only when the reader reaches it.
new IntersectionObserver((entries, observer) => {
  if (!entries.some(entry => entry.isIntersecting)) return;
  observer.disconnect();
  loadComments(1);
}, { root: container, threshold: 0.1 }).observe(document.getElementById('section-predictions'));

// ── AI REPORT ──
const REPORT_SECTIONS = [
  { key: 'EXECUTIVE SUMMARY', icon: 'bi-clipboard-data' },
  { key: 'KEY ISSUE 1', icon: 'bi-exclamation-triangle', cls: 'ai-issue' },
  { key: 'KEY ISSUE 2', icon: 'bi-exclamation-triangle', cls: 'ai-issue' },
  { key: 'KEY ISSUE 3', icon: 'bi-exclamation-triangle', cls: 'ai-issue' },
  { key: 'POSITIVE SIGNALS', icon: 'bi-check-circle' },
  { key: 'POLICY RECOMMENDATIONS', icon: 'bi-lightbulb', cls: 'ai-rec' },
  { key: 'ANALYST NOTE', icon: 'bi-info-circle' },
];
const reportBody = document.getElementById('aiAnalysisBody');
let hasReport = reportBody.textContent.trim() !== '';
if (hasReport) renderReport(reportBody, REPORT_SECTIONS);

async function generateAIAnalysis() {
  const btn = document.getElementById('kfGenerateBtn');
  const label = document.getElementById('kfBtnLabel');
  const icon = document.getElementById('kfBtnIcon');
  const loading = document.getElementById('kfLoading');
  const error = document.getElementById('kfError');
  btn.disabled = true;
  icon.className = 'bi bi-hourglass-split';
  label.textContent = 'GENERATING...';
  loading.style.display = 'block';
  error.style.display = reportBody.style.display = 'none';
  document.getElementById('kfFallback').style.display = 'none';
  const stopMessages = cycleMessages('kfLoadingSub', [
    'Sending predictions to Gemini...',
    'Analysing aspect patterns...',
    'Identifying key policy issues...',
    'Generating narrative analysis...',
    'Almost done...',
  ], 2500);

  try {
    const res = await send('/regenerate-analysis/' + analysisId);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    reportBody.textContent = data.ai_analysis;
    renderReport(reportBody, REPORT_SECTIONS);
    hasReport = true;
    btn.classList.add('has-analysis');
    showToast('AI analysis generated successfully.', 'success');
  } catch (err) {
    document.getElementById('kfErrorMsg').textContent = err.message;
    error.style.display = 'flex';
    if (hasReport) reportBody.style.display = 'block';
  } finally {
    stopMessages();
    loading.style.display = 'none';
    btn.disabled = false;
    icon.className = 'bi bi-stars';
    label.textContent = hasReport ? 'REGENERATE ANALYSIS' : 'GENERATE AI ANALYSIS';
  }
}
