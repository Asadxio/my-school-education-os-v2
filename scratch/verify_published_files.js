const fs = require('fs');
const path = require('path');
const https = require('https');

const SITE_URL = 'https://myschool-education-os-prod.netlify.app';
const OUT_DIR = 'c:\\Users\\xioas\\OneDrive\\Desktop\\silly-volta\\apps\\web\\out';

// Get files recursively
function getFiles(dir, relativeTo = dir) {
  let results = [];
  const list = fs.readdirSync(dir);
  list.forEach(file => {
    const fullPath = path.join(dir, file);
    const stat = fs.statSync(fullPath);
    if (stat && stat.isDirectory()) {
      results = results.concat(getFiles(fullPath, relativeTo));
    } else {
      results.push(path.relative(relativeTo, fullPath));
    }
  });
  return results;
}

function checkUrl(urlPath) {
  return new Promise((resolve) => {
    const fullUrl = `${SITE_URL}/${urlPath.replace(/\\/g, '/')}`;
    https.request(fullUrl, { method: 'HEAD' }, (res) => {
      resolve({
        url: fullUrl,
        status: res.statusCode,
        contentLength: res.headers['content-length']
      });
    }).on('error', (e) => {
      resolve({
        url: fullUrl,
        status: 'ERROR',
        error: e.message
      });
    }).end();
  });
}

async function run() {
  if (!fs.existsSync(OUT_DIR)) {
    console.error("Build directory not found:", OUT_DIR);
    return;
  }

  const localFiles = getFiles(OUT_DIR);
  console.log(`Found ${localFiles.length} files in local build directory.`);

  // Pick key files to verify:
  // - index.html
  // - login.html (or login/index.html)
  // - CSS files
  // - JS files
  // - assets
  const cssFiles = localFiles.filter(f => f.endsWith('.css'));
  const htmlFiles = localFiles.filter(f => f.endsWith('.html'));
  const svgFiles = localFiles.filter(f => f.endsWith('.svg'));
  
  const filesToVerify = [
    ...htmlFiles.slice(0, 5),
    ...cssFiles,
    ...svgFiles
  ];

  console.log(`Verifying ${filesToVerify.length} files on the live Netlify CDN...`);
  
  for (const file of filesToVerify) {
    const res = await checkUrl(file);
    console.log(`File: ${file} | CDN Status: ${res.status} | Size: ${res.contentLength || 'N/A'}`);
  }
}

run();
