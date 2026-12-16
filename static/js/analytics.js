/* Analytics page charts and tables. */
(function () {
  async function init() {
    const [monthly, road, surface, lighting, day, weather, top] = await Promise.all([
      fetchJSON('/api/analytics/monthly-severity'),
      fetchJSON('/api/analytics/road-type'),
      fetchJSON('/api/analytics/surface'),
      fetchJSON('/api/analytics/lighting'),
      fetchJSON('/api/analytics/day-of-week'),
      fetchJSON('/api/analytics/weather-severity'),
      fetchJSON('/api/analytics/top-locations')
    ]);

    new Chart(document.getElementById('monthlySeverityChart'), {
      type: 'bar',
      data: { labels: monthly.labels, datasets: [
        { label: 'Slight', data: monthly.slight, backgroundColor: CHART_COLORS.green },
        { label: 'Serious', data: monthly.serious, backgroundColor: CHART_COLORS.orange },
        { label: 'Fatal', data: monthly.fatal, backgroundColor: CHART_COLORS.red }
      ] },
      options: {
        maintainAspectRatio: false, scales: { x: { stacked: true }, y: { stacked: true } },
        plugins: { legend: { position: 'bottom' } }
      }
    });

    new Chart(document.getElementById('roadTypeChart'), {
      type: 'bar',
      data: { labels: road.labels, datasets: [
        { label: 'Accidents', data: road.totals, backgroundColor: CHART_COLORS.blue },
        { label: 'Fatal', data: road.fatal, backgroundColor: CHART_COLORS.red }
      ] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    new Chart(document.getElementById('surfaceChart'), {
      type: 'doughnut',
      data: { labels: surface.labels, datasets: [{ data: surface.values, backgroundColor: PALETTE }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    new Chart(document.getElementById('lightingChart'), {
      type: 'bar',
      data: { labels: lighting.labels, datasets: [{ label: 'Accidents', data: lighting.values, backgroundColor: CHART_COLORS.purple }] },
      options: { indexAxis: 'y', maintainAspectRatio: false, plugins: { legend: { display: false } } }
    });

    new Chart(document.getElementById('dayChart'), {
      type: 'radar',
      data: { labels: day.labels, datasets: [{ label: 'Accidents', data: day.values,
        borderColor: CHART_COLORS.teal, backgroundColor: 'rgba(20,184,166,.2)' }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
    });

    document.getElementById('weatherSeverityBody').innerHTML = weather.records.map(w =>
      `<tr><td>${escapeHTML(w.weather)}</td><td>${w.accident_count}</td><td>${w.serious_count}</td>` +
      `<td>${w.fatal_count}</td><td>${w.avg_severity}</td></tr>`).join('');

    document.getElementById('topZonesBody').innerHTML = top.locations.map(z =>
      `<tr><td>${z.latitude}</td><td>${z.longitude}</td><td>${z.accident_count}</td><td>${z.fatal_count}</td>` +
      `<td><span class="badge severity-${escapeHTML((z.risk_category || 'low').toLowerCase())}">${escapeHTML(z.risk_category)}</span></td>` +
      `<td><a class="btn btn-sm btn-outline-primary" href="/predict?lat=${z.latitude}&lng=${z.longitude}">Predict here</a></td></tr>`
    ).join('');
  }

  init().catch(err => console.error('Analytics charts failed:', err));
})();
