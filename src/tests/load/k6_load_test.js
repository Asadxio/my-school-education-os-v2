import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 50 },  // Ramp up to 50 users
    { duration: '1m', target: 50 },   // Sustain 50 users for 1 minute
    { duration: '30s', target: 0 },   // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500', 'p(99)<1000'], // 95% of requests should be below 500ms
  },
};

export default function () {
  // We simulate a basic health check and a query to the GraphQL gateway
  const res_health = http.get('http://localhost:8000/health');
  check(res_health, {
    'health status is 200': (r) => r.status === 200,
  });

  const query = `
    query {
      __schema {
        types {
          name
        }
      }
    }
  `;
  
  const headers = { 'Content-Type': 'application/json' };
  
  const res_gql = http.post('http://localhost:8000/graphql', JSON.stringify({ query: query }), { headers: headers });
  check(res_gql, {
    'graphql status is 200': (r) => r.status === 200,
  });

  sleep(1);
}
