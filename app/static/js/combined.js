// Combined analysis: monthly trend charts, monthly table, AI trend report and PDF export.

const { months: MONTHS, aspects: ASPECTS, aspectColors } = pageData();
const MONTH_KEYS = Object.keys(MONTHS);
const LOW_SAMPLE = 10;
const SENTIMENTS = [
  ['Negative', '#A0522D', m => m.neg_pct],
  ['Neutral', '#B8860B', m => m.neu_pct],
  ['Positive', '#2D5016', m => m.pos_pct],
];
const ASPECT_SERIES = ASPECTS.map(a => [a, aspectColors[a], m => aspectShare(m, a)]);

function aspectShare(month, aspect) {
  const counts = Object.values(month.aspect_sentiment[aspect]);
  return +(counts.reduce((sum, n) => sum + n, 0) / month.total * 100).toFixed(1);
}

// ── CHARTS ──
const FONT = { family: 'JetBrains Mono', size: 10 };
const TEXT = '#444840';
const FADED = 'rgba(68, 72, 64, 0.3)';

function legendLabels(chart) {
  return chart.data.datasets.map((dataset, i) => {
    const hidden = chart.getDatasetMeta(i).hidden;
    const color = hidden ? FADED : dataset.borderColor;
    return {
      text: dataset.label, fillStyle: color, strokeStyle: color, lineWidth: 2,
      hidden: false, index: i, datasetIndex: i, fontColor: hidden ? FADED : TEXT,
    };
  });
}

function toggleSeries(event, item, legend) {
  const meta = legend.chart.getDatasetMeta(item.datasetIndex);
  meta.hidden = !meta.hidden;
  legend.chart.update();
}

function trendChart(canvasId, series, title, pointOpacity) {
  return new Chart(document.getElementById(canvasId), {
    type: 'line',
    data: {
      datasets: series.map(([label, color]) => ({
        label, borderColor: color, backgroundColor: color + pointOpacity,
        tension: 0.3, pointRadius: 5, pointHoverRadius: 7, fill: false,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      layout: { padding: { right: 20 } },
      plugins: {
        legend: {
          position: 'bottom',
          labels: { font: { ...FONT, size: 11 }, color: TEXT, padding: 20, generateLabels: legendLabels },
          onClick: toggleSeries,
        },
        tooltip: { callbacks: { label: ctx => `${ctx.dataset.label}: ${ctx.parsed.y}%` } },
      },
      scales: {
        x: { ticks: { font: FONT, color: TEXT, maxRotation: 0, padding: 8 }, grid: { color: '#C5C8BD' } },
        y: {
          min: 0, max: 100,
          ticks: { font: FONT, color: TEXT, callback: v => v + '%' },
          grid: { color: '#C5C8BD' },
          title: { display: true, text: title, font: FONT, color: TEXT },
        },
      },
    },
  });
}

const sentimentChart = trendChart('sentimentTrendChart', SENTIMENTS, 'Sentiment Distribution (%)', '00');
const aspectChart = trendChart('aspectTrendChart', ASPECT_SERIES, 'Aspect Distribution (%)', '22');

function showMonths(keys) {
  const months = keys.map(key => MONTHS[key]);
  for (const [chart, series] of [[sentimentChart, SENTIMENTS], [aspectChart, ASPECT_SERIES]]) {
    chart.data.labels = months.map(m => m.month_label);
    chart.data.datasets.forEach((dataset, i) => { dataset.data = months.map(series[i][2]); });
    chart.update();
  }
  showLowSampleNote(months.filter(m => m.total < LOW_SAMPLE));
}

function showLowSampleNote(months) {
  const names = months.map(m => `${m.month_label} (n=${m.total})`).join(', ');
  ['sentimentCaveatNote', 'aspectCaveatNote'].forEach(id => {
    const note = document.getElementById(id);
    note.style.display = months.length ? 'flex' : 'none';
    note.querySelector('span').textContent =
      `Note: ${names} ${months.length === 1 ? 'shows' : 'show'} volatile percentages ` +
      'due to low comment volume and should be interpreted with caution.';
  });
}

// ── PERIOD FILTER ──
const filterFrom = document.getElementById('filterFrom');
const filterTo = document.getElementById('filterTo');

function applyTrendFilter() {
  const [first, last] = [filterFrom.value, filterTo.value].sort();
  filterFrom.value = first;
  filterTo.value = last;
  showMonths(MONTH_KEYS.filter(key => key >= first && key <= last));
}

function resetTrendFilter() {
  filterFrom.value = MONTH_KEYS[0];
  filterTo.value = MONTH_KEYS[MONTH_KEYS.length - 1];
  applyTrendFilter();
}

applyTrendFilter();

// ── MONTHLY TABLE ──
const ROWS_PER_PAGE = 5;
const monthlyRows = [...document.querySelectorAll('#monthlyTableBody tr')];
const monthlyPages = Math.ceil(monthlyRows.length / ROWS_PER_PAGE);
let monthlyPage = 1;

function changeMonthlyPage(delta) {
  monthlyPage += delta;
  monthlyRows.forEach((row, i) => {
    row.style.display = Math.floor(i / ROWS_PER_PAGE) + 1 === monthlyPage ? '' : 'none';
  });
  document.getElementById('monthlyPageInfo').textContent = `Page ${monthlyPage} of ${monthlyPages}`;
  document.getElementById('monthlyPrevBtn').disabled = monthlyPage === 1;
  document.getElementById('monthlyNextBtn').disabled = monthlyPage === monthlyPages;
}

changeMonthlyPage(0);
if (monthlyPages === 1) document.getElementById('monthlyPagination').style.display = 'none';

// ── AI TREND REPORT ──
const REPORT_SECTIONS = [
  { key: 'TREND OVERVIEW', icon: 'bi-graph-up' },
  { key: 'PEAK CONCERN PERIOD', icon: 'bi-exclamation-triangle' },
  { key: 'ASPECT TREND ANALYSIS', icon: 'bi-bar-chart' },
  { key: 'POSITIVE DEVELOPMENTS', icon: 'bi-check-circle' },
  { key: 'POLICY IMPLICATIONS', icon: 'bi-lightbulb' },
  { key: 'ANALYST NOTE', icon: 'bi-info-circle' },
];
let report = '';

async function generateNarrative() {
  const btn = document.getElementById('narrativeBtn');
  const icon = document.getElementById('narrativeBtnIcon');
  const label = document.getElementById('narrativeBtnLabel');
  const loading = document.getElementById('narrativeLoading');
  const error = document.getElementById('narrativeError');
  const body = document.getElementById('narrativeBody');
  btn.disabled = true;
  icon.className = 'bi bi-hourglass-split';
  label.textContent = 'GENERATING...';
  loading.style.display = 'flex';
  error.style.display = body.style.display = 'none';
  const stopMessages = cycleMessages('narrativeLoadingText', [
    'Analysing monthly trends...',
    'Identifying peak concern periods...',
    'Reviewing aspect patterns...',
    'Generating policy insights...',
    'Finalising narrative...',
  ], 2500);

  try {
    const res = await send('/combined/generate-narrative');
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Generation failed.');
    report = data.ai_analysis;
    body.textContent = report;
    renderReport(body, REPORT_SECTIONS);
    btn.classList.add('has-analysis');
    const note = document.getElementById('exportNote');
    note.textContent = 'AI analysis ready — PDF export available.';
    note.style.color = '#2D5016';
  } catch (err) {
    document.getElementById('narrativeErrorMsg').textContent = err.message;
    error.style.display = 'flex';
    if (report) body.style.display = 'block';
  } finally {
    stopMessages();
    loading.style.display = 'none';
    btn.disabled = false;
    icon.className = 'bi bi-stars';
    label.textContent = report ? 'REGENERATE' : 'GENERATE TREND ANALYSIS';
  }
}

// ── PDF EXPORT ──
async function exportCombinedPDF() {
  const error = document.getElementById('exportError');
  if (!report) {
    error.textContent = 'Please generate the AI Trend Analysis first before exporting.';
    error.style.display = 'block';
    return;
  }
  const btn = document.getElementById('exportPdfBtn');
  const icon = document.getElementById('exportBtnIcon');
  const label = document.getElementById('exportBtnLabel');
  btn.disabled = true;
  icon.className = 'bi bi-hourglass-split';
  label.textContent = 'GENERATING PDF...';
  error.style.display = 'none';

  const monthLabel = select => select.options[select.selectedIndex].text;
  try {
    const res = await sendJson('/combined/export-pdf', {
      sentiment_chart: sentimentChart.toBase64Image(),
      aspect_chart: aspectChart.toBase64Image(),
      ai_analysis: report,
      date_range: `${monthLabel(filterFrom)} — ${monthLabel(filterTo)}`,
      total_comments: Object.values(MONTHS).reduce((sum, m) => sum + m.total, 0),
    });
    if (!res.ok) throw new Error((await res.json()).error || 'PDF generation failed.');
    await saveResponseAsFile(res, 'BUDI95_Combined_Report.pdf');
    showToast('PDF report downloaded successfully.', 'success');
  } catch (err) {
    error.textContent = err.message;
    error.style.display = 'block';
  } finally {
    btn.disabled = false;
    icon.className = 'bi bi-file-earmark-pdf';
    label.textContent = 'DOWNLOAD PDF REPORT';
  }
}
