/* Interactive accident risk map: markers, heatmap and high-risk zones. */
(function () {
  const map = L.map('riskMap').setView([30.3753, 69.3451], 6);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '&copy; OpenStreetMap contributors'
  }).addTo(map);

  const accidentsLayer = L.layerGroup().addTo(map);
  const zoneLayer = L.layerGroup();
  let heatLayer = null;

  function predictHref(props) {
    const params = new URLSearchParams({
      lat: props.coordinates ? props.coordinates[1] : props.lat,
      lng: props.coordinates ? props.coordinates[0] : props.lng,
      weather: props.weather || 'Clear',
      road_type: props.road_type || 'Urban Road',
      road_surface: props.road_surface || 'Dry',
      visibility: props.visibility || 'Good',
      speed_limit: props.speed_limit || 60,
      lighting: props.lighting || 'Daylight',
      day_of_week: props.day_of_week || 'Monday',
      hour: props.hour != null ? props.hour : 9,
      traffic_density: props.traffic_density || 'Medium'
    });
    return '/predict?' + params.toString();
  }

  function loadAccidents(severity) {
    const url = severity ? window.__MAP_API__ + '?severity=' + encodeURIComponent(severity)
                         : window.__MAP_API__;
    return fetchJSON(url).then(function (geojson) {
      accidentsLayer.clearLayers();
      L.geoJSON(geojson, {
        pointToLayer: function (feature, latlng) {
          return L.circleMarker(latlng, {
            radius: feature.properties.severity === 'Fatal' ? 7 : 5,
            color: feature.properties.color, weight: 1.5,
            fillColor: feature.properties.color, fillOpacity: 0.65
          });
        },
        onEachFeature: function (feature, layer) {
          const p = feature.properties;
          layer.bindPopup(
            `<b>${p.severity} accident</b><br>${escapeHTML(p.occurred_at || '')}` +
            `<br>Weather: ${escapeHTML(p.weather)} · Surface: ${escapeHTML(p.road_surface)}` +
            `<br>Road: ${escapeHTML(p.road_type)} · Speed: ${p.speed_limit} km/h` +
            `<br>Lighting: ${escapeHTML(p.lighting)} · ${escapeHTML(p.day_of_week)} ${String(p.hour).padStart(2, '0')}:00` +
            `<br><a href="${predictHref(p)}"><b>Predict risk for these conditions &rarr;</b></a>`
          );
        }
      }).addTo(accidentsLayer);
    });
  }

  function loadZones() {
    return fetchJSON(window.__ZONES_API__).then(function (data) {
      zoneLayer.clearLayers();
      data.zones.forEach(function (z) {
        if (z.risk_category !== 'High') return;
        L.circle([z.latitude, z.longitude], {
          radius: 900, color: '#ef4444', fillColor: '#ef4444', fillOpacity: 0.18, weight: 1.5
        }).bindPopup(
          `<b>High-risk zone</b><br>${z.accident_count} historical accidents` +
          `<br>${z.fatal_count} fatal · ${z.serious_count} serious` +
          `<br>Risk score ${z.risk_score}` +
          `<br><a href="${predictHref({ lat: z.latitude, lng: z.longitude })}"><b>Predict risk here &rarr;</b></a>`
        ).addTo(zoneLayer);
      });
    });
  }

  function loadHeat() {
    return fetchJSON(window.__HEAT_API__).then(function (data) {
      if (heatLayer) map.removeLayer(heatLayer);
      heatLayer = L.heatLayer(data.points, {
        radius: 18, blur: 22, maxZoom: 12,
        gradient: { 0.2: '#22c55e', 0.5: '#f59e0b', 0.8: '#ef4444' }
      }).addTo(map);
    });
  }

  function refreshAll() {
    const severity = document.getElementById('severityFilter').value;
    const wantsAccidents = document.getElementById('toggleAccidents').checked;
    const wantsHeat = document.getElementById('toggleHeat').checked;
    const wantsZones = document.getElementById('toggleZones').checked;

    const jobs = [loadAccidents(severity)];
    if (wantsZones) jobs.push(loadZones());
    if (wantsHeat) jobs.push(loadHeat());

    Promise.all(jobs).catch(function (err) { console.error('Map layers failed:', err); })
      .finally(function () {
        if (wantsAccidents) map.addLayer(accidentsLayer); else map.removeLayer(accidentsLayer);
        if (heatLayer) { if (wantsHeat) map.addLayer(heatLayer); else map.removeLayer(heatLayer); }
        if (wantsZones) map.addLayer(zoneLayer); else map.removeLayer(zoneLayer);
      });
  }

  document.getElementById('severityFilter').addEventListener('change', refreshAll);
  document.getElementById('toggleAccidents').addEventListener('change', refreshAll);
  document.getElementById('toggleHeat').addEventListener('change', refreshAll);
  document.getElementById('toggleZones').addEventListener('change', refreshAll);

  refreshAll();
})();
