// AI Fitness Hub - Chart.js rendering helpers (loaded from CDN in base.html)
function renderLineChart(canvasId, labels, data, label) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === 'undefined') return null;
  return new Chart(el.getContext('2d'), {
    type: 'line',
    data: {
      labels: labels,
      datasets: [{
        label: label,
        data: data,
        borderColor: '#1f9d55',
        backgroundColor: 'rgba(31, 157, 85, 0.15)',
        tension: 0.3,
        fill: true,
      }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
  });
}

function renderBarChart(canvasId, labels, data, label) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === 'undefined') return null;
  return new Chart(el.getContext('2d'), {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{ label: label, data: data, backgroundColor: '#1f9d55' }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
  });
}

function renderDoughnutChart(canvasId, labels, data) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === 'undefined') return null;
  const palette = ['#1f9d55', '#ff7849', '#3b82f6', '#f59e0b', '#8b5cf6', '#ef4444', '#14b8a6', '#64748b'];
  return new Chart(el.getContext('2d'), {
    type: 'doughnut',
    data: { labels: labels, datasets: [{ data: data, backgroundColor: palette }] },
    options: { responsive: true, maintainAspectRatio: false },
  });
}
