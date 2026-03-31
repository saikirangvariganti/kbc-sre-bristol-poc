// k6 Load Test — SRE API Gateway Performance Testing
// Tests: throughput, latency p99, error rate under load

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const latencyP99 = new Trend('latency_p99');

// Test configuration
export const options = {
  stages: [
    { duration: '1m', target: 50 },    // Ramp up to 50 users
    { duration: '3m', target: 200 },   // Ramp to 200 users
    { duration: '5m', target: 200 },   // Hold at 200 users
    { duration: '2m', target: 500 },   // Spike to 500 users
    { duration: '1m', target: 0 },     // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(99)<500'],  // p99 latency < 500ms
    errors: ['rate<0.01'],             // Error rate < 1%
    http_req_failed: ['rate<0.01'],    // HTTP failure rate < 1%
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8080';
const API_KEY = __ENV.API_KEY || 'test-api-key';

// Health check endpoint
export function healthCheck() {
  const res = http.get(`${BASE_URL}/api/v1/health`, {
    headers: { 'x-api-key': API_KEY },
  });

  check(res, {
    'health check status is 200': (r) => r.status === 200,
    'health check response time < 100ms': (r) => r.timings.duration < 100,
  });

  errorRate.add(res.status !== 200);
  latencyP99.add(res.timings.duration);
}

// Metrics endpoint (SRE data)
export function metricsEndpoint() {
  const res = http.get(`${BASE_URL}/api/v1/metrics/sli/availability`, {
    headers: {
      'x-api-key': API_KEY,
      'Authorization': `Bearer ${__ENV.TOKEN || 'test-token'}`,
    },
  });

  check(res, {
    'metrics status is 200': (r) => r.status === 200,
    'metrics response has data': (r) => r.json('data') !== undefined,
    'metrics response time < 500ms': (r) => r.timings.duration < 500,
  });

  errorRate.add(res.status !== 200);
  latencyP99.add(res.timings.duration);
}

// Cost report endpoint
export function costReport() {
  const res = http.get(`${BASE_URL}/api/v1/cost/summary`, {
    headers: {
      'x-api-key': API_KEY,
      'Authorization': `Bearer ${__ENV.TOKEN || 'test-token'}`,
    },
  });

  check(res, {
    'cost report status is 200': (r) => r.status === 200,
    'cost report response time < 1000ms': (r) => r.timings.duration < 1000,
  });

  errorRate.add(res.status !== 200);
}

// Default function — mixed workload
export default function () {
  const scenario = Math.random();

  if (scenario < 0.5) {
    healthCheck();
  } else if (scenario < 0.85) {
    metricsEndpoint();
  } else {
    costReport();
  }

  sleep(0.5 + Math.random() * 1.5);
}
