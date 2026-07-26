// Render 30-day uptime bars dynamically
document.addEventListener('DOMContentLoaded', () => {
  const serviceGraphIds = [
    'gateway-graph',
    'academics-graph',
    'admissions-graph',
    'finance-graph',
    'keycloak-graph',
    'postgres-graph'
  ];

  serviceGraphIds.forEach(id => {
    const container = document.getElementById(id);
    if (!container) return;

    for (let i = 0; i < 30; i++) {
      const bar = document.createElement('div');
      bar.classList.add('uptime-bar');

      // Add a couple of warning/outage bars historically to look realistic
      if (id === 'gateway-graph' && i === 12) {
        bar.classList.add('outage');
        bar.title = 'Day 13: Outage - 1h 12m duration';
      } else if (id === 'admissions-graph' && i === 22) {
        bar.classList.add('warning');
        bar.title = 'Day 23: Minor degradation - 14m duration';
      } else {
        bar.title = `Day ${i + 1}: 100% operational`;
      }

      container.appendChild(bar);
    }
  });
});
