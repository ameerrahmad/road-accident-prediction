/* Dashboard charts driven by the Flask JSON endpoints. */
(function () {
  const base = '';

  async function init() {
    const [monthly, severity, hourly, weather, top, risk] = await Promise.all([
      fetchJSON(base + '/api/dashboard/monthly'),
      fetchJSON(base + '/api/dashboard/severity'),
      fetchJSON(base + '/api/dashboard/hourly'),
      fetchJSON(base + '/api/dashboard/weather'),
      fetchJSON(base + '/api/dashboard/top-locations'),
      fetchJSON(base + '/api/dashboard/prediction-risk')
    ]);

    new Chart(document.getElementById('monthlyChart'), {
      type: 'line',
      data: {
        labels: monthly.labels,
        datasets: [
          { label: 'All accidents', data: monthly.totals, borderColor: CHART_COLORS.blue,
            backgroundColor: 'rgba(59,130,246,.15)', fill: true, tension: .35 },
          { label: 'Fatal', data: monthly.fatal, borderColor: CHART_COLORS.red, tension: .35 },
          { label: 'Serious', data: monthly.serious, borderColor: CHART_COLORS.orange, tension: .35 }
        ]
      },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    new Chart(document.getElementById('severityChart'), {
      type: 'doughnut',
      data: { labels: severity.labels, datasets: [{ data: severity.values,
        backgroundColor: [CHART_COLORS.green, CHART_COLORS.orange, CHART_COLORS.red] }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    new Chart(document.getElementById('hourlyChart'), {
      type: 'bar',
      data: { labels: hourly.labels, datasets: [
        { label: 'Accidents', data: hourly.totals, backgroundColor: CHART_COLORS.blue },
        { label: 'Fatal', data: hourly.fatal, backgroundColor: CHART_COLORS.red }
      ] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    new Chart(document.getElementById('weatherChart'), {
      type: 'bar',
      data: { labels: weather.labels, datasets: [
        { label: 'Accidents', data: weather.totals, backgroundColor: CHART_COLORS.teal },
        { label: 'Fatal', data: weather.fatal, backgroundColor: CHART_COLORS.red }
      ] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    new Chart(document.getElementById('predictionRiskChart'), {
      type: 'polarArea',
      data: { labels: risk.labels, datasets: [{ data: risk.values,
        backgroundColor: [CHART_COLORS.green + 'cc', CHART_COLORS.orange + 'cc', CHART_COLORS.red + 'cc'] }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    const body = document.getElementById('topLocationsBody');
    body.innerHTML = top.locations.map(loc => (
      `<tr><td>${escapeHTML(loc.latitude)}</td><td>${escapeHTML(loc.longitude)}</td>` +
      `<td>${loc.accident_count}</td><td>${loc.fatal_count}</td>` +
      `<td><span class="badge severity-${escapeHTML((loc.risk_category || 'low').toLowerCase())}">${escapeHTML(loc.risk_category)}</span></td></tr>`
    )).join('') || '<tr><td colspan="5" class="text-muted">No location data yet.</td></tr>';
  }

  init().catch(err => console.error('Dashboard charts failed:', err));
})();
