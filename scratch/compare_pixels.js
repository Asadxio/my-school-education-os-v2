const { chromium } = require('@playwright/test');
const fs = require('fs');
const path = require('path');

async function compare() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  
  const localPath = 'C:\\Users\\xioas\\.gemini\\antigravity\\brain\\17446cbf-faf9-46ca-bdff-e2d6ad7288c5\\dashboard_local_desktop.png';
  const prodPath = 'C:\\Users\\xioas\\.gemini\\antigravity\\brain\\17446cbf-faf9-46ca-bdff-e2d6ad7288c5\\dashboard_production_live.png';
  const diffPath = 'C:\\Users\\xioas\\.gemini\\antigravity\\brain\\17446cbf-faf9-46ca-bdff-e2d6ad7288c5\\dashboard_diff_live.png';

  if (!fs.existsSync(localPath) || !fs.existsSync(prodPath)) {
    console.error(`ERROR: Required screenshots not found.\nLocal: ${fs.existsSync(localPath)}\nProd: ${fs.existsSync(prodPath)}`);
    await browser.close();
    return;
  }

  const localBase64 = fs.readFileSync(localPath, 'base64');
  const prodBase64 = fs.readFileSync(prodPath, 'base64');

  await page.setContent(`
    <html>
      <body style="margin:0; padding:0; overflow:hidden; background: #000;">
        <canvas id="canvas-local"></canvas>
        <canvas id="canvas-prod"></canvas>
        <canvas id="canvas-diff"></canvas>
        <script>
          const imgLocal = new Image();
          const imgProd = new Image();
          
          imgLocal.src = 'data:image/png;base64,${localBase64}';
          imgProd.src = 'data:image/png;base64,${prodBase64}';
          
          Promise.all([
            new Promise(r => imgLocal.onload = r),
            new Promise(r => imgProd.onload = r)
          ]).then(() => {
            const w = imgLocal.width;
            const h = imgLocal.height;
            
            const cLocal = document.getElementById('canvas-local');
            const cProd = document.getElementById('canvas-prod');
            const cDiff = document.getElementById('canvas-diff');
            
            cLocal.width = cProd.width = cDiff.width = w;
            cLocal.height = cProd.height = cDiff.height = h;
            
            const ctxLocal = cLocal.getContext('2d');
            const ctxProd = cProd.getContext('2d');
            const ctxDiff = cDiff.getContext('2d');
            
            ctxLocal.drawImage(imgLocal, 0, 0);
            ctxProd.drawImage(imgProd, 0, 0);
            
            const dataLocal = ctxLocal.getImageData(0, 0, w, h);
            const dataProd = ctxProd.getImageData(0, 0, w, h);
            const dataDiff = ctxDiff.createImageData(w, h);
            
            let diffPixels = 0;
            for (let i = 0; i < dataLocal.data.length; i += 4) {
              const r1 = dataLocal.data[i];
              const g1 = dataLocal.data[i+1];
              const b1 = dataLocal.data[i+2];
              const a1 = dataLocal.data[i+3];
              
              const r2 = dataProd.data[i];
              const g2 = dataProd.data[i+1];
              const b2 = dataProd.data[i+2];
              const a2 = dataProd.data[i+3];
              
              const isDiff = Math.abs(r1 - r2) > 15 || Math.abs(g1 - g2) > 15 || Math.abs(b1 - b2) > 15 || Math.abs(a1 - a2) > 15;
              
              if (isDiff) {
                diffPixels++;
                dataDiff.data[i] = 255;
                dataDiff.data[i+1] = 0;
                dataDiff.data[i+2] = 0;
                dataDiff.data[i+3] = 255;
              } else {
                dataDiff.data[i] = r1;
                dataDiff.data[i+1] = g1;
                dataDiff.data[i+2] = b1;
                dataDiff.data[i+3] = 70;
              }
            }
            ctxDiff.putImageData(dataDiff, 0, 0);
            window.diffResults = {
              diffPixels,
              totalPixels: w * h,
              percentDiff: (diffPixels / (w * h)) * 100
            };
          });
        </script>
      </body>
    </html>
  `);
  
  await page.waitForFunction(() => window.diffResults !== undefined, { timeout: 15000 });
  const results = await page.evaluate(() => window.diffResults);
  console.log("Live site comparison results:", results);
  
  const canvasDiff = await page.$('#canvas-diff');
  await canvasDiff.screenshot({ path: diffPath });
  console.log("Saved diff screenshot to:", diffPath);

  await browser.close();
}

compare();
