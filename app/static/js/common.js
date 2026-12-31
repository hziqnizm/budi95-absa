// Shared by every page after login: sidebar, options menu, messages and requests to the server.

// fetch() with the CSRF token that the server requires for POST and DELETE.
function send(url, options = {}) {
  const token = document.querySelector('meta[name="csrf-token"]').content;
  return fetch(url, { method: 'POST', ...options, headers: { ...options.headers, 'X-CSRFToken': token } });
}

function sendJson(url, data) {
  return send(url, { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
}

// Values the server puts in the page for its script.
function pageData() {
  return JSON.parse(document.getElementById('pageData').textContent);
}

function escHtml(text) {
  const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(text).replace(/[&<>"']/g, c => entities[c]);
}

function showToast(msg, type = 'success') {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = 'toast ' + type + ' show';
  setTimeout(() => t.className = 'toast ' + type, 3000);
}

// Show the messages one after another while a slow request runs. Returns a function that stops it.
function cycleMessages(elementId, messages, interval) {
  const el = document.getElementById(elementId);
  let i = 0;
  el.textContent = messages[0];
  const timer = setInterval(() => { el.textContent = messages[++i % messages.length]; }, interval);
  return () => clearInterval(timer);
}

async function saveResponseAsFile(response, fallbackName) {
  const url = URL.createObjectURL(await response.blob());
  const name = (response.headers.get('Content-Disposition') || '').match(/filename=([^;\n]*)/);
  const link = document.createElement('a');
  link.href = url;
  link.download = name ? name[1].replace(/['"]/g, '').trim() : fallbackName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

// ── AI REPORTS ──
// Turn a Gemini report into one card per section. `sections` is a list of { key, icon, cls }.
// A heading counts only when it is alone on its line, with an optional ": LABEL".
function renderReport(body, sections) {
  const raw = body.textContent.trim();
  const keys = sections.map(s => s.key).join('|');
  const parts = raw.split(new RegExp(`^[ \\t]*(${keys})[ \\t]*(?::[ \\t]*(.*))?$`, 'gim'));

  const cards = [];
  for (let i = 1; i < parts.length; i += 3) {
    const section = sections.find(s => s.key === parts[i].toUpperCase());
    const label = (parts[i + 1] || '').trim();
    cards.push(reportCard(section, label ? `${section.key}: ${label}` : section.key, parts[i + 2]));
  }
  body.innerHTML = cards.join('') || reportCard(sections[0], 'AI ANALYSIS', raw);
  body.style.whiteSpace = 'normal';
  body.style.display = 'block';
}

function reportCard({ icon, cls }, title, content) {
  const paragraphs = content.trim().split(/\n\s*\n/).map(p => `<p>${escHtml(p.trim())}</p>`).join('');
  return `
    <div class="ai-section-card ${cls || ''}">
      <div class="ai-section-header">
        <i class="bi ${icon}"></i>
        <span class="ai-section-title">${escHtml(title.toUpperCase())}</span>
      </div>
      <div class="ai-section-content">${paragraphs}</div>
    </div>`;
}

// ── SIDEBAR ──
function toggleSidebar() {
  localStorage.setItem('sidebarCollapsed', document.body.classList.toggle('sidebar-collapsed'));
  updateToggleIcon();
}

function updateToggleIcon() {
  const collapsed = document.body.classList.contains('sidebar-collapsed');
  document.getElementById('sidebarToggleIcon').className =
    collapsed ? 'bi bi-layout-sidebar' : 'bi bi-layout-sidebar-reverse';
  document.getElementById('toggleTooltip').textContent = collapsed ? 'Expand sidebar' : 'Collapse sidebar';
}

function toggleOptionsMenu(e) {
  e.stopPropagation();
  document.getElementById('optionsMenu').classList.toggle('open');
}

document.addEventListener('click', e => {
  const menu = document.getElementById('optionsMenu');
  if (!menu.parentElement.contains(e.target)) menu.classList.remove('open');
});

updateToggleIcon();
