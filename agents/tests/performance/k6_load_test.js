// K6 Load Tests for HelpNet Platform
// Target: 1000 concurrent users, 2s response time
// Run: k6 run --vus 100 --duration 5m performance/k6_load_test.js

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const responseTime = new Trend('response_time');

// Test configuration
export const options = {
    stages: [
        { duration: '1m', target: 50 },   // Ramp up to 50 users
        { duration: '2m', target: 100 },  // Ramp up to 100 users
        { duration: '3m', target: 200 },  // Ramp up to 200 users
        { duration: '2m', target: 100 },  // Ramp down to 100 users
        { duration: '1m', target: 0 },    // Ramp down to 0
    ],
    thresholds: {
        http_req_duration: ['p(95)<2000', 'p(99)<5000'], // 95% under 2s, 99% under 5s
        http_req_failed: ['rate<0.05'],  // Error rate < 5%
        errors: ['rate<0.05'],
    },
};

const BASE_URL = __ENV.API_BASE_URL || 'http://localhost:8080/v1';

// Test data
const testUser = {
    phone: '15000000000',
    code: '123456',
};

let authToken = '';

export function setup() {
    // Setup: Login and get auth token
    const loginRes = http.post(
        `${BASE_URL}/auth/login`,
        JSON.stringify(testUser),
        { headers: { 'Content-Type': 'application/json' } }
    );

    if (loginRes.status === 200) {
        const data = JSON.parse(loginRes.body);
        authToken = data.data.token;
    }

    return { token: authToken };
}

export default function(data) {
    const headers = {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${data.token || authToken}`,
    };

    // Test 1: Product Listing (40% weight)
    const productRes = http.get(`${BASE_URL}/products?page=1&page_size=20`, { headers });
    check(productRes, {
        'product list status 200': (r) => r.status === 200,
        'product list response time < 1s': (r) => r.timings.duration < 1000,
    }) || errorRate.add(1);

    sleep(1);

    // Test 2: Product Detail (30% weight)
    if (productRes.status === 200) {
        const products = JSON.parse(productRes.body).data.items;
        if (products.length > 0) {
            const productId = products[0].id;
            const detailRes = http.get(`${BASE_URL}/products/${productId}`, { headers });
            check(detailRes, {
                'product detail status 200': (r) => r.status === 200,
                'product detail response time < 500ms': (r) => r.timings.duration < 500,
            }) || errorRate.add(1);
        }
    }

    sleep(Math.random() * 2 + 1); // Random think time 1-3s

    // Test 3: Search Products (20% weight)
    const searchRes = http.get(`${BASE_URL}/products?keyword=苹果&page=1`, { headers });
    check(searchRes, {
        'search status 200': (r) => r.status === 200,
        'search response time < 1s': (r) => r.timings.duration < 1000,
    }) || errorRate.add(1);

    sleep(1);

    // Test 4: User Profile (10% weight)
    const profileRes = http.get(`${BASE_URL}/user/profile`, { headers });
    check(profileRes, {
        'profile status 200': (r) => r.status === 200,
        'profile response time < 500ms': (r) => r.timings.duration < 500,
    }) || errorRate.add(1);

    sleep(Math.random() * 2 + 1);
}

export function teardown(data) {
    // Cleanup if needed
}
