/* Shared dashboard chrome behaviour. */
(function () {
  var toggle = document.getElementById('sidebarToggle');
  var sidebar = document.getElementById('sidebar');
  if (toggle && sidebar) {
    toggle.addEventListener('click', function () { sidebar.classList.toggle('open'); });
    document.addEventListener('click', function (e) {
      if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && e.target !== toggle && !toggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }

  // Chart.js defaults tuned for the dark navy dashboard.
  if (window.Chart) {
    Chart.defaults.color = '#93a4c8';
    Chart.defaults.borderColor = 'rgba(147,164,200,0.15)';
    Chart.defaults.font.family = '"Segoe UI", Inter, system-ui, sans-serif';
    Chart.defaults.plugins.legend.labels.boxWidth = 12;
  }
})();

/* Shared helper for authenticated JSON fetches. */
async function fetchJSON(url) {
  const res = await fetch(url, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } });
  if (!res.ok) { throw new Error('Request failed (' + res.status + ')'); }
  return res.json();
}

function escapeHTML(value) {
  return String(value == null ? '' : value).replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
}

const CHART_COLORS = {
  blue: '#3b82f6', green: '#22c55e', orange: '#f59e0b', red: '#ef4444',
  slate: '#64748b', purple: '#8b5cf6', teal: '#14b8a6', pink: '#ec4899'
};
const PALETTE = [CHART_COLORS.blue, CHART_COLORS.orange, CHART_COLORS.red, CHART_COLORS.green,
  CHART_COLORS.purple, CHART_COLORS.teal, CHART_COLORS.pink, CHART_COLORS.slate];
