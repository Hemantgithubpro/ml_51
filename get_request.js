
const https = require('https');
const http = require('http');

// Embedded default URL (can override via first CLI arg)
const DEFAULT_URL = 'https://hollie-uninvestigative-maxton.ngrok-free.dev/recommend/personalized/700350';
const urlToGet = process.argv[2] || DEFAULT_URL;
const timeoutMs = 10_000; // 10s timeout

// Optional custom headers: pass as KEY:VALUE pairs after the URL
// Example: node get_request.js https://api.github.com Accept:application/vnd.github+json User-Agent:MyAgent
const headerPairs = process.argv.slice(3);
const headers = { 'User-Agent': 'node-http/1' };
for (const pair of headerPairs) {
  const idx = pair.indexOf(':');
  if (idx === -1) {
    console.error(`Ignoring malformed header '${pair}' (expected Key:Value)`);
    continue;
  }
  const k = pair.slice(0, idx).trim();
  const v = pair.slice(idx + 1).trim();
  headers[k] = v;
}

function chooseModule(urlStr) {
  return urlStr.startsWith('https://') ? https : http;
}

function detectCharset(contentType) {
  if (!contentType) return null;
  const lower = contentType.toLowerCase();
  const match = /charset=([^;]+)/i.exec(lower);
  return match ? match[1].trim() : null;
}

function performGet(urlStr) {
  const mod = chooseModule(urlStr);
  const req = mod.request(urlStr, { method: 'GET', headers }, (res) => {
    const chunks = [];
    res.on('data', (d) => chunks.push(d));
    res.on('end', () => {
      const raw = Buffer.concat(chunks);
      const ctype = res.headers['content-type'] || '';
      const charset = detectCharset(ctype) || 'utf-8';
      let text;
      try {
        text = raw.toString(charset);
      } catch (e) {
        text = raw.toString('utf-8');
      }
      console.log(`HTTP ${res.statusCode}`);
      Object.entries(res.headers).forEach(([k, v]) => {
        if (Array.isArray(v)) v = v.join(', ');
        console.log(`${k}: ${v}`);
      });
      console.log('\n' + text);
    });
  });

  req.on('error', (err) => {
    if (err.code === 'ENOTFOUND') {
      console.error(`Network error: host not found (${err.hostname || ''})`);
    } else if (err.code === 'ETIMEDOUT') {
      console.error('Network error: request timed out');
    } else {
      console.error(`Request error: ${err.message}`);
    }
    process.exitCode = 1;
  });

  req.setTimeout(timeoutMs, () => {
    console.error('Network error: timeout exceeded');
    req.destroy(new Error('Timeout'));
  });

  req.end();
}

performGet(urlToGet);
