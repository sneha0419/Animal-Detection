/**
 * WILDLIFE AI DRONE - Chart.js Visualizations Manager
 * Configures dark-mode Chart.js instances for Top Animals Donut, Detection Timelines,
 * Species Breakdown, Zone Threat Radar, and Drone Efficiency charts.
 */

const ChartsManager = (function () {
  let donutChartInstance = null;
  let lineChartInstance = null;
  let barChartInstance = null;
  let radarChartInstance = null;

  // Chart Global Dark Styling Defaults
  if (window.Chart) {
    Chart.defaults.color = '#94A3B8';
    Chart.defaults.font.family = "'Inter', sans-serif";
  }

  return {
    initDonutChart: function (canvasId) {
      const canvas = document.getElementById(canvasId);
      if (!canvas || !window.Chart) return;
      if (donutChartInstance) donutChartInstance.destroy();

      donutChartInstance = new Chart(canvas, {
        type: 'doughnut',
        data: {
          labels: ['Elephant', 'Deer', 'Wild Boar', 'Other'],
          datasets: [{
            data: [45, 25, 15, 15],
            backgroundColor: ['#10B981', '#F59E0B', '#EF4444', '#3B82F6'],
            borderColor: '#0F172A',
            borderWidth: 3,
            hoverOffset: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: '70%',
          plugins: {
            legend: {
              display: false // We use custom HTML legend matching input design
            },
            tooltip: {
              backgroundColor: 'rgba(15, 23, 42, 0.9)',
              titleColor: '#F8FAFC',
              bodyColor: '#10B981',
              borderColor: '#10B981',
              borderWidth: 1,
              padding: 10,
              displayColors: true,
              callbacks: {
                label: function (context) {
                  return ` ${context.label}: ${context.raw}% (${Math.round(context.raw * 0.27)} detected)`;
                }
              }
            }
          }
        }
      });
    },

    initAnalyticsCharts: function () {
      if (!window.Chart) return;

      // 1. Line Chart: Detection Trends Over Time
      const lineCanvas = document.getElementById('line-chart-trends');
      if (lineCanvas) {
        if (lineChartInstance) lineChartInstance.destroy();
        lineChartInstance = new Chart(lineCanvas, {
          type: 'line',
          data: {
            labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            datasets: [
              {
                label: 'Animals Detected',
                data: [4, 7, 3, 9, 6, 8, 5],
                borderColor: '#10B981',
                backgroundColor: 'rgba(16, 185, 129, 0.15)',
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointHoverRadius: 7
              },
              {
                label: 'Fire Incidents',
                data: [0, 1, 0, 0, 1, 0, 1],
                borderColor: '#EF4444',
                backgroundColor: 'rgba(239, 68, 68, 0.15)',
                fill: true,
                tension: 0.4,
                pointRadius: 4
              }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              x: { grid: { color: 'rgba(255, 255, 255, 0.05)' } },
              y: { grid: { color: 'rgba(255, 255, 255, 0.05)' }, beginAtZero: true }
            },
            plugins: {
              legend: { labels: { color: '#CBD5E1' } }
            }
          }
        });
      }

      // 2. Bar Chart: Species Count by Zone
      const barCanvas = document.getElementById('bar-chart-species');
      if (barCanvas) {
        if (barChartInstance) barChartInstance.destroy();
        barChartInstance = new Chart(barCanvas, {
          type: 'bar',
          data: {
            labels: ['Zone A', 'Zone B', 'Farm Buffer', 'Riverbed'],
            datasets: [
              { label: 'Elephant', data: [8, 2, 2, 0], backgroundColor: '#10B981' },
              { label: 'Deer', data: [3, 1, 3, 0], backgroundColor: '#F59E0B' },
              { label: 'Wild Boar', data: [2, 0, 1, 1], backgroundColor: '#EF4444' },
              { label: 'Tiger', data: [1, 1, 0, 0], backgroundColor: '#8B5CF6' }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              x: { stacked: true, grid: { color: 'rgba(255, 255, 255, 0.05)' } },
              y: { stacked: true, grid: { color: 'rgba(255, 255, 255, 0.05)' } }
            },
            plugins: { legend: { labels: { color: '#CBD5E1' } } }
          }
        });
      }

      // 3. Radar Chart: Threat Radar
      const radarCanvas = document.getElementById('radar-chart-threat');
      if (radarCanvas) {
        if (radarChartInstance) radarChartInstance.destroy();
        radarChartInstance = new Chart(radarCanvas, {
          type: 'radar',
          data: {
            labels: ['Wildfire Risk', 'Poaching Risk', 'Farm Encroachment', 'Extreme Heat', 'Low GPS Coverage'],
            datasets: [{
              label: 'Current Threat Index',
              data: [85, 30, 70, 60, 20],
              backgroundColor: 'rgba(239, 68, 68, 0.25)',
              borderColor: '#EF4444',
              pointBackgroundColor: '#EF4444'
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              r: {
                angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
                grid: { color: 'rgba(255, 255, 255, 0.1)' },
                pointLabels: { color: '#CBD5E1' },
                ticks: { backdropColor: 'transparent', color: '#64748B' }
              }
            }
          }
        });
      }
    }
  };
})();
