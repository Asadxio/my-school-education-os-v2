import http from 'k6/http';
import { check, sleep } from 'k6';
import { uuidv4 } from 'https://jslib.k6.io/k6-utils/1.4.0/index.js';

export const options = {
  stages: [
    { duration: '2m', target: 20 },   // Warmup: ramp up to 20 VUs
    { duration: '10m', target: 50 },  // Sustained: ramp up to 50 VUs
    { duration: '2m', target: 100 },  // Spike: ramp up to 100 VUs
    { duration: '2m', target: 0 },    // Cooldown: ramp down to 0 VUs
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],   // Error rate should be less than 1%
    http_req_duration: ['p(95)<500', 'p(99)<1000'], // P95 < 500ms, P99 < 1s
  },
};

export default function () {
  const uniqueId = uuidv4();
  const headers = { 'Content-Type': 'application/json' };

  // 1. Create Lead in CRM
  const leadPayload = JSON.stringify({
    first_name: 'Load',
    last_name: 'User',
    email: `load.test.${uniqueId}@example.com`,
    source: 'loadtest'
  });

  const leadRes = http.post('http://api_gateway:80/api/v1/crm/leads', leadPayload, { headers: headers });
  check(leadRes, {
    'lead creation success': (r) => r.status === 200,
  });

  // Short pause to simulate user click/typing
  sleep(0.5);

  // 2. Admit Student in Admissions
  const studentPayload = JSON.stringify({
    first_name: 'Load',
    last_name: 'User',
    program: 'Computer Science'
  });

  const studentRes = http.post('http://api_gateway:80/api/v1/admissions/students', studentPayload, { headers: headers });
  check(studentRes, {
    'student admission success': (r) => r.status === 200,
  });

  // Sleep 1 second before next iteration
  sleep(1.0);
}
