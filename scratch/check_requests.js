const { chromium } = require('@playwright/test');
const fs = require('fs');
const path = require('path');

async function run() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 }
  });
  const page = await context.newPage();

  page.on('requestfailed', request => {
    console.log(`[REQUEST FAILED] URL: ${request.url()} | Error: ${request.failure()?.errorText}`);
  });

  page.on('response', response => {
    if (response.status() >= 400) {
      console.log(`[HTTP ERROR] Status: ${response.status()} | URL: ${response.url()}`);
    }
  });

  page.on('console', msg => {
    console.log(`[CONSOLE ${msg.type().toUpperCase()}]: ${msg.text()}`);
  });

  try {
    console.log("Navigating to production login with trailing slash...");
    await page.goto('https://myschool-education-os-prod.netlify.app/login/', { waitUntil: 'networkidle', timeout: 25000 });
    
    console.log("Filling login credentials...");
    await page.fill('input[type="email"]', 'admin@myschool.com');
    await page.fill('input[type="password"]', 'password');
    await page.click('button[type="submit"]');

    console.log("Waiting for dashboard redirect...");
    await page.waitForURL('**/dashboard/', { timeout: 25000 });
    console.log(`Redirected successfully to: ${page.url()}`);
    
    // Wait for everything to load/render
    await page.waitForTimeout(5000);

    const screenshotPath = 'C:\\Users\\xioas\\.gemini\\antigravity\\brain\\17446cbf-faf9-46ca-bdff-e2d6ad7288c5\\dashboard_production_live.png';
    await page.screenshot({ path: screenshotPath });
    console.log(`Saved live production screenshot to: ${screenshotPath}`);

    console.log("Finished page load inspection.");
  } catch (err) {
    console.error("Error during inspection:", err.message);
  } finally {
    await browser.close();
  }
}

run();
