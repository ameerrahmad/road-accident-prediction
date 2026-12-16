/* Model performance page: feature importance + per-class metric charts. */
(function () {
  const metrics = window.__METRICS__;
  if (!metrics) return;

  const importance = metrics.feature_importance || [];
  new Chart(document.getElementById('featureImportanceChart'), {
    type: 'bar',
    data: {
      labels: importance.map(f => f.feature),
      datasets: [{ label: 'Importance', data: importance.map(f => f.importance), backgroundColor: CHART_COLORS.blue }]
    },
    options: {
      indexAxis: 'y', maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { ticks: { precision: 3 } } }
    }
  });

  const perClass = metrics.per_class || [];
  new Chart(document.getElementById('perClassChart'), {
    type: 'bar',
    data: {
      labels: perClass.map(c => c.severity),
      datasets: [
        { label: 'Precision', data: perClass.map(c => c.precision), backgroundColor: CHART_COLORS.blue },
        { label: 'Recall', data: perClass.map(c => c.recall), backgroundColor: CHART_COLORS.green },
        { label: 'F1', data: perClass.map(c => c.f1), backgroundColor: CHART_COLORS.orange }
      ]
    },
    options: { maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } },
      scales: { y: { min: 0, max: 1 } } }
  });
})();
