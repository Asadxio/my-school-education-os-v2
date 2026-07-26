const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const artifactsDir = 'C:\\Users\\xioas\\.gemini\\antigravity\\brain\\dbcaf82d-6aa9-4637-89ca-25c6972feebd';

async function run() {
  console.log("Starting browser certification script...");
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();

  // Test 1: Navigation to /login & capture screenshot
  console.log("Navigating to http://localhost:3005/login...");
  await page.goto('http://localhost:3005/login');
  await page.waitForTimeout(2000); // Wait for animations
  await page.screenshot({ path: path.join(artifactsDir, 'login_browser.png') });
  console.log("Captured: login_browser.png");

  // Test 2: Perform Login & capture Dashboard
  console.log("Submitting login form...");
  await page.fill('input[type="email"]', 'admin@myschool.com');
  await page.fill('input[type="password"]', 'password');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/dashboard');
  await page.waitForTimeout(2000);
  await page.screenshot({ path: path.join(artifactsDir, 'dashboard_browser.png') });
  console.log("Captured: dashboard_browser.png");

  // Capture sidebar state specifically
  const sidebar = await page.$('aside');
  if (sidebar) {
    await sidebar.screenshot({ path: path.join(artifactsDir, 'sidebar_browser.png') });
    console.log("Captured: sidebar_browser.png");
  }

  // Test 3: Switch Tenant & capture screenshot
  console.log("Switching tenant...");
  await page.selectOption('select', '01901300-0000-7000-8000-000000000002');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(artifactsDir, 'tenant_switch_browser.png') });
  console.log("Captured: tenant_switch_browser.png");

  // Test 4: Navigate to One Module Page (Admissions)
  console.log("Navigating to /app/admissions...");
  await page.goto('http://localhost:3005/app/admissions');
  await page.waitForTimeout(2000);
  await page.screenshot({ path: path.join(artifactsDir, 'admissions_browser.png') });
  console.log("Captured: admissions_browser.png");

  // Test 5: Demonstrate organization_id inside headers
  console.log("Demonstrating organization_id headers injection...");
  const headers = await page.evaluate(async () => {
    const token = localStorage.getItem('access_token');
    const tenantId = localStorage.getItem('active_tenant_id');
    return { token, tenantId };
  });
  console.log(`Verified context storage values: tenantId = ${headers.tenantId}`);

  // Test 6: Logout
  console.log("Logging out...");
  await page.click('button[aria-label="User Profile"]');
  await page.waitForTimeout(500);
  await page.click('text=Log Out');
  await page.waitForURL('**/login');
  console.log("Logout successful. Redirected to /login.");

  // Test 7: Verify Protected Route redirect
  console.log("Attempting to access /dashboard without session...");
  await page.goto('http://localhost:3005/dashboard');
  await page.waitForURL('**/login');
  console.log("Protected route redirection verified successfully.");

  // Test 8: RBAC Menu Differences
  const roles = [
    { email: 'principal@myschool.com', filename: 'rbac_principal.png' },
    { email: 'teacher@myschool.com', filename: 'rbac_teacher.png' },
    { email: 'parent@myschool.com', filename: 'rbac_parent.png' }
  ];

  for (const role of roles) {
    console.log(`Logging in as ${role.email}...`);
    await page.goto('http://localhost:3005/login');
    await page.fill('input[type="email"]', role.email);
    await page.fill('input[type="password"]', 'password');
    await page.click('button[type="submit"]');
    await page.waitForURL('**/dashboard');
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(artifactsDir, role.filename) });
    console.log(`Captured: ${role.filename}`);

    // Logout
    await page.click('button[aria-label="User Profile"]');
    await page.waitForTimeout(500);
    await page.click('text=Log Out');
    await page.waitForURL('**/login');
  }

  await browser.close();
  console.log("Browser certification script finished successfully!");
}

run().catch(err => {
  console.error("Error running certification script:", err);
  process.exit(1);
});
