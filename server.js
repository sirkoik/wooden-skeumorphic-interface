#!/usr/bin/env node
/*
 * Woodland UI: a small web server for the kit and its demos. Node 18 or later, no dependencies.
 *
 *   npm start                        http://localhost:8000
 *   npm start -- --port 3000         another port (or set PORT)
 *   npm start -- --host 0.0.0.0      also reachable from other devices on your network, such as a phone
 *   npm start -- --quiet             without a line for each request
 *
 * Every file goes out with Cache-Control: no-cache and an ETag: the browser checks each time, so an
 * edit shows on the next reload, and a file that hasn't changed comes back as a quick 304.
 * Only files inside this folder are served, and never hidden ones such as .git.
 */
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const ROOT = __dirname;
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.py': 'text/plain; charset=utf-8'
};

function option(name, fallback) {
  const args = process.argv.slice(2);
  const i = args.indexOf('--' + name);
  if (i > -1) return args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true;
  const eq = args.find(a => a.startsWith('--' + name + '='));
  return eq ? eq.slice(name.length + 3) : fallback;
}

const port = Number(option('port', process.env.PORT || 8000));
// Only this computer by default, so Windows doesn't ask to let the server through its firewall.
const host = String(option('host', process.env.HOST || '127.0.0.1'));
const quiet = option('quiet', false) === true;

if (!Number.isInteger(port) || port < 0 || port > 65535) {
  console.error('The port must be a number from 0 to 65535.');
  process.exit(1);
}

function page(res, status, title, text) {
  const body = '<!doctype html><html lang="en"><meta charset="utf-8"><title>' + title + '</title>' +
    '<body style="font: 18px/1.5 Georgia, serif; margin: 15vh auto; max-width: 32em; padding: 0 1em; color: #3a200d; background: #efdcb8">' +
    '<h1 style="font-weight: 600">' + title + '</h1><p>' + text + '</p><p><a href="/" style="color: #2e5a1c">Woodland UI</a></p></body></html>';
  res.writeHead(status, { 'Content-Type': 'text/html; charset=utf-8', 'Content-Length': Buffer.byteLength(body), 'Cache-Control': 'no-cache' });
  res.end(res.req.method === 'HEAD' ? undefined : body);
}

function log(req, status) {
  if (!quiet) console.log(status + ' ' + req.method + ' ' + req.url);
}

const server = http.createServer((req, res) => {
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405, { Allow: 'GET, HEAD' });
    res.end();
    return log(req, 405);
  }

  let pathname;
  try {
    pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  } catch (e) {
    page(res, 400, 'Bad request', 'That address could not be read.');
    return log(req, 400);
  }

  // Inside this folder only, and nothing hidden (.git, .gitignore, …).
  const file = path.join(ROOT, pathname);
  const inside = file === ROOT || file.startsWith(ROOT + path.sep);
  const hidden = path.relative(ROOT, file).split(path.sep).some(part => part.startsWith('.'));
  if (pathname.includes('\0') || !inside || hidden) {
    page(res, 404, 'Not found', 'There is no page at this address.');
    return log(req, 404);
  }

  fs.stat(file, (err, stat) => {
    if (!err && stat.isDirectory()) {
      // A folder: send its index.html, at an address ending in a slash so its links resolve.
      if (!pathname.endsWith('/')) {
        const query = req.url.includes('?') ? req.url.slice(req.url.indexOf('?')) : '';
        res.writeHead(301, { Location: encodeURI(pathname + '/') + query });
        res.end();
        return log(req, 301);
      }
      return fs.stat(path.join(file, 'index.html'), (e2, s2) => {
        if (!e2 && s2.isFile()) return sendFile(req, res, path.join(file, 'index.html'), s2);
        listFolder(req, res, file, pathname);
      });
    }
    sendFile(req, res, file, err ? null : stat);
  });
});

// A folder without an index.html, such as demos/, gets a list of what's in it.
function listFolder(req, res, folder, pathname) {
  fs.readdir(folder, { withFileTypes: true }, (err, entries) => {
    if (err) {
      page(res, 404, 'Not found', 'There is no page at this address.');
      return log(req, 404);
    }
    const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
    const items = entries.filter(e => !e.name.startsWith('.') && e.name !== '__pycache__')
      .sort((a, b) => (b.isDirectory() - a.isDirectory()) || a.name.localeCompare(b.name))
      .map(e => {
        const name = e.name + (e.isDirectory() ? '/' : '');
        return '<li><a href="' + esc(encodeURIComponent(e.name)) + (e.isDirectory() ? '/' : '') + '" style="color: #2e5a1c">' + esc(name) + '</a></li>';
      });
    const up = pathname === '/' ? '' : '<li><a href="../" style="color: #2e5a1c">../</a></li>';
    page(res, 200, esc(pathname), '</p><ul style="padding-left: 1.2em">' + up + items.join('') + '</ul><p>');
    log(req, 200);
  });
}

function sendFile(req, res, file, known) {
  const go = stat => {
    const etag = 'W/"' + stat.size.toString(16) + '-' + Math.floor(stat.mtimeMs).toString(16) + '"';
    const headers = {
      'Content-Type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream',
      'Cache-Control': 'no-cache',
      'ETag': etag,
      'Last-Modified': stat.mtime.toUTCString(),
      'X-Content-Type-Options': 'nosniff'
    };
    if (req.headers['if-none-match'] === etag) {
      res.writeHead(304, headers);
      res.end();
      return log(req, 304);
    }
    headers['Content-Length'] = stat.size;
    res.writeHead(200, headers);
    log(req, 200);
    if (req.method === 'HEAD') return res.end();
    fs.createReadStream(file).on('error', () => res.destroy()).pipe(res);
  };
  if (known && known.isFile()) return go(known);
  fs.stat(file, (err, stat) => {
    if (err || !stat.isFile()) {
      page(res, 404, 'Not found', 'There is no page at this address.');
      return log(req, 404);
    }
    go(stat);
  });
}

server.on('error', err => {
  if (err.code === 'EADDRINUSE') {
    console.error('Port ' + port + ' is already in use. Try another one: npm start -- --port ' + (port + 1));
  } else if (err.code === 'EACCES') {
    console.error('Not allowed to use port ' + port + '. Try one above 1024: npm start -- --port 8000');
  } else {
    console.error(err.message);
  }
  process.exit(1);
});

server.listen(port, host, () => {
  const actual = server.address().port;
  const everywhere = host === '0.0.0.0' || host === '::';
  console.log('Woodland UI is at http://localhost:' + actual + '/');
  if (everywhere) {
    const addresses = Object.values(os.networkInterfaces()).flat()
      .filter(a => a && a.family === 'IPv4' && !a.internal).map(a => a.address);
    addresses.forEach(a => console.log('  and on your network at http://' + a + ':' + actual + '/'));
    if (addresses.length) console.log('  (over these, browsers keep tilt and local weather off: they need HTTPS or localhost)');
  } else if (host !== '127.0.0.1' && host !== 'localhost') {
    console.log('  and at http://' + host + ':' + actual + '/');
  }
  console.log('Press Ctrl+C to stop.');
});

process.on('SIGINT', () => process.exit(0));
process.on('SIGTERM', () => process.exit(0));
