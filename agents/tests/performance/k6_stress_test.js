// K6 Stress Tests for HelpNet Platform
// Purpose: Find breaking points and test system recovery
// Run: k6 run --vus 500 --duration 10m performance/k6_stress_test.js

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

const BASE_URL = __ENV.API_BASE_URL || 'http://localhost:8080/v1';

// Stress test: gradually increase to find breaking point
export const options = {
    stages: [
        { duration: '2m', target: 100 },   // Normal load
        { duration: '2m', target: 500 },   # High load
        { duration: '2m', target: 1000 },  # Extreme load
        { duration: '2m', target: 2000 },  # Breaking point attempt
        { duration: '2m', target: 0 },     // Recovery test
    ],
    thresholds: {
        // We expect higher error rates during stress testing
        http_req_failed: ['rate<0.2'],  # Allow up to 20% errors
    },
};

const testProduct = {
    title: 'Stress Test Product',
    description: 'Load testing product',
    price: 29.99,
    stock: 100,
    category_id: 1,
};

let authToken = '';

export function setup() {
    const loginRes = http.post(
        `${BASE_URL}/auth/login`,
        JSON.stringify({ phone: '15000000000', code: '123456' }),
        { headers: { 'Content-Type': 'application/json' } }
    );

    if (loginRes.status === 200) {
        authToken = JSON.parse(loginRes.body).data.token;
    }

    return { token: authToken };
}

export default function(data) {
    const headers = {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${data.token}`,
    };

    // Mix of read and write operations
    const scenario = Math.random();

    if (scenario < 0.7) {
        // Read operation (70%)
        const res = http.get(`${BASE_URL}/products?page=1&page_size=20`, { headers });
        check(res, { 'status OK': (r) => r.status < 500 });
    } else if (scenario < 0.9) {
        // Search (20%)
        const res = http.get(`${BASE_URL}/products?keyword=苹果`, { headers });
        check(res, { 'status OK': (r) => r.status < 500 });
    } else {
        // Write operation (10%) - Create product
        const res = http.post(`${BASE_URL}/products`, JSON.stringify(testProduct), { headers });
        check(res, { 'create status OK': (r) => r.status < 500 });
    }

    sleep(Math.random() * 0.5 + 0.5);
}

export function teardown(data) {
    // Verify system recovery after stress
    const recoveryCheck = http.get(`${BASE_URL}/health`);
    console.log(`Recovery check status: ${recoveryCheck.status}`);
}
