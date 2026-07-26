const { chromium } = require('@playwright/test');
const path = require('path');
const fs = require('fs');

async function run() {
  const browser = await chromium.launch({ headless: true });
  
  try {
    const urls = {
      local: 'http://localhost:3000',
      production: 'https://myschool-education-os-prod.netlify.app'
    };

    const viewports = {
      desktop: { width: 1280, height: 720 },
      mobile: { width: 375, height: 812 }
    };

    for (const [key, baseUrl] of Object.entries(urls)) {
      console.log(`\n-------------------------------------`);
      console.log(`Testing ${key} site at ${baseUrl}...`);
      
      for (const [vpName, viewport] of Object.entries(viewports)) {
        console.log(`Configuring viewport: ${vpName} (${viewport.width}x${viewport.height})`);
        const context = await browser.newContext({ viewport });
        const page = await context.newPage();

        page.on('console', msg => {
          if (msg.type() === 'error' || msg.text().includes('Failed') || msg.text().includes('Error')) {
            console.log(`[${key} CONSOLE ${vpName}]`, msg.text());
          }
        });

        try {
          // Go to login page
          await page.goto(`${baseUrl}/login`, { waitUntil: 'networkidle', timeout: 25000 });
          await page.waitForTimeout(2000);

          // Fill credentials
          await page.fill('input[type="email"]', 'admin@myschool.com');
          await page.fill('input[type="password"]', 'password');
          
          // Submit
          await page.click('button[type="submit"]');
          
          // Wait up to 25 seconds for URL redirect and rendering of dashboard
          await page.waitForURL('**/dashboard', { timeout: 25000 });
          await page.waitForTimeout(4000); // let it render dashboard components

          // Save screenshot directly in artifacts directory
          const screenshotPath = `C:\\Users\\xioas\\.gemini\\antigravity\\brain\\17446cbf-faf9-46ca-bdff-e2d6ad7288c5\\dashboard_${key}_${vpName}.png`;
          await page.screenshot({ path: screenshotPath });
          console.log(`Saved screenshot to: ${screenshotPath}`);

        } catch (e) {
          console.error(`[${key} ERROR ${vpName}]`, e.message);
        } finally {
          await context.close();
        }
      }
    }
  } catch (e) {
    console.error("Global Error:", e);
  } finally {
    await browser.close();
    console.log("Browser closed.");
  }
}

run();
