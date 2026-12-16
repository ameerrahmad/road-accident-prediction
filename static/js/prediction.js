/* Prediction page: location picker map + AJAX quick check. */
(function () {
  const latInput = document.getElementById('latitude');
  const lngInput = document.getElementById('longitude');
  let marker;

  const map = L.map('pickMap', { scrollWheelZoom: false }).setView(
    [parseFloat(latInput.value) || 24.86, parseFloat(lngInput.value) || 67.0], 11);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '&copy; OpenStreetMap contributors'
  }).addTo(map);

  function syncMarker() {
    const lat = parseFloat(latInput.value), lng = parseFloat(lngInput.value);
    if (isNaN(lat) || isNaN(lng)) return;
    if (marker) marker.setLatLng([lat, lng]); else marker = L.marker([lat, lng]).addTo(map);
    map.setView([lat, lng], 13);
  }
  syncMarker();
  latInput.addEventListener('change', syncMarker);
  lngInput.addEventListener('change', syncMarker);

  map.on('click', function (e) {
    latInput.value = e.latlng.lat.toFixed(5);
    lngInput.value = e.latlng.lng.toFixed(5);
    if (marker) marker.setLatLng(e.latlng); else marker = L.marker(e.latlng).addTo(map);
  });

  const quickBtn = document.getElementById('quickCheckBtn');
  const column = document.getElementById('resultColumn');
  quickBtn.addEventListener('click', async function () {
    const payload = {
      latitude: latInput.value, longitude: lngInput.value,
      weather: document.getElementById('weather').value,
      traffic_density: document.getElementById('traffic_density').value,
      road_type: document.getElementById('road_type').value,
      road_surface: document.getElementById('road_surface').value,
      visibility: document.getElementById('visibility').value,
      speed_limit: document.getElementById('speed_limit').value,
      lighting: document.getElementById('lighting').value,
      day_of_week: document.getElementById('day_of_week').value,
      hour: document.getElementById('hour').value
    };
    const csrf = document.querySelector('#predictionForm input[name="_csrf"]').value;
    quickBtn.disabled = true;
    try {
      const res = await fetch(window.__PREDICT_API__, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'XMLHttpRequest', 'X-CSRF-Token': csrf },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Prediction failed');
      renderResult(data, payload);
    } catch (err) {
      column.innerHTML = `<div class="panel"><div class="panel-head"><h5>Quick check</h5></div>` +
        `<div class="alert alert-danger mb-0">${escapeHTML(err.message)}</div></div>`;
    } finally {
      quickBtn.disabled = false;
    }
  });

  function renderResult(r, p) {
    const pct = Math.round(r.risk_score * 100);
    const factors = (r.factors || []).map(f =>
      `<li><span>${escapeHTML(f.feature)}: <b>${escapeHTML(f.value)}</b></span>` +
      `<span class="badge ${f.contribution > 0 ? 'bg-soft-red' : 'bg-soft-green'}">` +
      `${f.contribution > 0 ? '+' : ''}${f.contribution.toFixed(3)} - ${escapeHTML(f.direction)}</span></li>`).join('');
    const recs = (r.recommendations || []).map(x => `<li>${escapeHTML(x)}</li>`).join('');
    column.innerHTML = `
      <div class="panel result-card">
        <div class="panel-head"><h5>Prediction result (live)</h5></div>
        <div class="risk-badge risk-${r.risk_category.toLowerCase()}">
          <div class="risk-ring" style="--p:${pct};"><span>${pct}%</span></div>
          <div><div class="risk-level">${escapeHTML(r.risk_category)} risk</div>
          <div class="risk-score">Score ${pct} / 100</div></div>
        </div>
        <div class="loc-line"><b>Geographic location</b><br>${parseFloat(p.latitude).toFixed(4)}, ${parseFloat(p.longitude).toFixed(4)}
          <span class="text-muted small">(${r.nearby_accidents} historical accidents within ~5 km)</span></div>
        <h6 class="mt-3">Severity probability profile</h6>
        ${probRow('Slight', r.severity_probs.Slight, 'bg-green')}
        ${probRow('Serious', r.severity_probs.Serious, 'bg-orange')}
        ${probRow('Fatal', r.severity_probs.Fatal, 'bg-red')}
        <h6 class="mt-3">Main contributing factors</h6>
        <ul class="factor-list">${factors || '<li>No single factor dominates for these conditions.</li>'}</ul>
        <h6 class="mt-3">Safety recommendations</h6>
        <ul class="rec-list">${recs}</ul>
        <div class="model-meta">Model severity score ${Math.round(r.model_score * 100)} · location history score ${Math.round(r.location_score * 100)}</div>
        <p class="disclaimer">${escapeHTML(r.disclaimer)}</p>
      </div>`;
  }

  function probRow(label, value, cls) {
    const pct = Math.round((value || 0) * 100);
    return `<div class="prob-row"><span>${label}</span><div class="bar">` +
      `<div class="fill ${cls}" style="width:${pct}%"></div></div><b>${pct}%</b></div>`;
  }
})();
