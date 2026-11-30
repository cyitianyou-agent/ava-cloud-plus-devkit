// HTTPS传输的共同实现：允许系统环境代理，验证证书，不跟随重定向。
// 不调用其他运行时、不读取OAuth配置；票据由stdin或显式指定的私有文件提供。
const https = require('node:https');
const http = require('node:http');
const tls = require('node:tls');
const fs = require('node:fs');
const fsp = require('node:fs/promises');
const crypto = require('node:crypto');
const path = require('node:path');
const { pipeline } = require('node:stream/promises');
const { Readable, Transform } = require('node:stream');
const { TextDecoder } = require('node:util');

function endpoint(value) {
  const url = new URL(value);
  if (url.protocol !== 'https:' || url.username || url.password || url.hash) {
    throw new Error('HTTPS_REQUIRED');
  }
  return url;
}

function proxyFor(url) {
  const bypass = (process.env.NO_PROXY || process.env.no_proxy || '').split(',');
  for (const item of bypass) {
    const rule = item.trim().toLowerCase();
    const host = url.hostname.toLowerCase();
    if (rule === '*' || rule === host || rule.startsWith('.') && (host === rule.slice(1) || host.endsWith(rule))) {
      return null;
    }
  }
  const value = process.env.HTTPS_PROXY || process.env.https_proxy || process.env.ALL_PROXY || process.env.all_proxy;
  if (!value) {
    return null;
  }
  const proxy = new URL(value);
  if (!['http:', 'https:'].includes(proxy.protocol)) {
    throw new Error('UNSUPPORTED_PROXY');
  }
  return proxy;
}

async function request(value, options = {}, body) {
  const url = endpoint(value);
  const proxy = proxyFor(url);
  let agent;
  if (proxy) {
    agent = new https.Agent();
    agent.createConnection = (_, done) => {
      const headers = { Host: url.host };
      if (proxy.username || proxy.password) {
        headers['Proxy-Authorization'] = 'Basic ' + Buffer.from(decodeURIComponent(proxy.username) + ':' + decodeURIComponent(proxy.password)).toString('base64');
      }
      const connect = (proxy.protocol === 'https:' ? https : http).request(proxy, {
        method: 'CONNECT', path: url.hostname + ':' + (url.port || 443), headers, timeout: 15000
      });
      connect.on('connect', (response, socket, head) => {
        if (response.statusCode !== 200 || head.length) {
          socket.destroy();
          done(new Error('PROXY_CONNECT_FAILED'));
          return;
        }
        const secure = tls.connect({ socket, servername: url.hostname, minVersion: 'TLSv1.2' });
        secure.once('secureConnect', () => done(null, secure));
        secure.once('error', done);
      });
      connect.on('timeout', () => connect.destroy(new Error('PROXY_TIMEOUT')));
      connect.on('error', done);
      connect.end();
    };
  }
  return await new Promise((resolve, reject) => {
    const req = https.request(url, { ...options, agent, minVersion: 'TLSv1.2', timeout: 120000 }, response => {
      response.once('end', () => agent?.destroy());
      response.once('close', () => agent?.destroy());
      resolve(response);
    });
    req.on('timeout', () => req.destroy(new Error('HTTP_TIMEOUT')));
    req.on('error', error => {
      agent?.destroy();
      reject(error);
    });
    if (body) {
      pipeline(body, req).catch(reject);
    } else {
      req.end();
    }
  });
}

async function responseJson(response) {
  if (response.statusCode !== 200) {
    response.destroy();
    throw new Error('HTTP_' + response.statusCode);
  }
  const chunks = [];
  let size = 0;
  for await (const chunk of response) {
    size += chunk.length;
    if (size > 1024 * 1024) {
      throw new Error('RESPONSE_TOO_LARGE');
    }
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

async function hash(file) {
  const digest = crypto.createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) {
    digest.update(chunk);
  }
  return digest.digest('hex');
}

async function upload(ticket, file) {
  if (ticket.receipt?.fileId && ticket.receipt.transfer?.fileConfirmed) {
    return { status: 'fileReceived', uploadId: ticket.uploadId, fileId: ticket.receipt.fileId };
  }
  const url = endpoint(ticket.uploadUrl);
  if (!/^[0-9a-f-]{36}$/i.test(ticket.uploadId) || !url.pathname.endsWith('/api/v1/client-uploads/' + ticket.uploadId)
      || url.search || ticket.uploadUrl !== ticket.statusUrl || !(Date.parse(ticket.expiresAt) > Date.now())
      || !/^[A-Za-z0-9._~+/=-]+$/.test(ticket.uploadToken)) {
    throw new Error('INVALID_TICKET');
  }
  const headers = { Authorization: 'Bearer ' + ticket.uploadToken };
  process.stderr.write('stage: receipt\n');
  const receipt = await responseJson(await request(ticket.statusUrl, { headers }));
  if (receipt.fileId) {
    return receipt;
  }
  const ext = path.extname(file).slice(1).toLowerCase();
  const kind = ticket.acceptedKind || 'rpt';
  if (!(ext === kind || ['jpg', 'jpeg'].includes(ext) && ['jpg', 'jpeg'].includes(kind))) {
    throw new Error('FILE_KIND_MISMATCH');
  }
  const stat = await fsp.stat(file);
  if (!stat.isFile() || stat.size < 1 || stat.size > ticket.maxFileBytes) {
    throw new Error('FILE_SIZE_INVALID');
  }
  const boundary = 'ava-' + crypto.randomUUID();
  const prefix = Buffer.from('--' + boundary + '\r\nContent-Disposition: form-data; name="file"; filename="upload.' + ext + '"\r\nContent-Type: application/octet-stream\r\n\r\n');
  const suffix = Buffer.from('\r\n--' + boundary + '--\r\n');
  async function* chunks() {
    yield prefix;
    yield* fs.createReadStream(file);
    yield suffix;
  }
  headers['Content-Type'] = 'multipart/form-data; boundary=' + boundary;
  headers['Content-Length'] = prefix.length + stat.size + suffix.length;
  process.stderr.write('stage: upload\n');
  const receipt2 = await responseJson(await request(ticket.uploadUrl, { method: 'POST', headers }, Readable.from(chunks())));
  if (!receipt2.fileId) {
    throw new Error('RECEIPT_UNKNOWN');
  }
  return receipt2;
}

async function download(ticket, file) {
  endpoint(ticket.url);
  const size = ticket.file?.size;
  const expected = ticket.file?.sha256;
  if (!Number.isSafeInteger(size) || size < 0 || !/^[0-9a-f]{64}$/.test(expected)) {
    throw new Error('INVALID_METADATA');
  }
  file = path.resolve(file);
  async function exists(value) {
    try {
      return await fsp.lstat(value);
    } catch (error) {
      if (error.code !== 'ENOENT') {
        throw error;
      }
      return null;
    }
  }
  const final = await exists(file);
  if (final) {
    if (!final.isSymbolicLink() && final.isFile() && final.size === size && await hash(file) === expected) {
      return { status: 'ok', savedToClient: true, size, sha256: expected };
    }
    throw new Error('DESTINATION_EXISTS');
  }
  const partial = file + '.part';
  const prior = await exists(partial);
  if (prior && (!prior.isFile() || prior.isSymbolicLink() || prior.size > size)) {
    throw new Error('INVALID_PARTIAL');
  }
  let start = prior?.size || 0;
  if (!prior || start !== size) {
    const headers = { 'Accept-Encoding': 'identity' };
    if (start) {
      headers.Range = 'bytes=' + start + '-';
    }
    process.stderr.write('stage: download\n');
    const response = await request(ticket.url, { headers });
    if (response.statusCode === 206) {
      const match = /^bytes (\d+)-(\d+)\/(\d+)$/.exec(response.headers['content-range'] || '');
      if (!match || Number(match[1]) !== start || Number(match[3]) !== size || Number(match[2]) !== size - 1) {
        response.destroy();
        throw new Error('INVALID_RANGE');
      }
    } else if (response.statusCode === 200) {
      start = 0;
    } else {
      response.destroy();
      throw new Error('HTTP_' + response.statusCode);
    }
    let total = start;
    const bounded = new Transform({ transform(chunk, _, done) {
      total += chunk.length;
      done(total > size ? new Error('SIZE_EXCEEDED') : null, chunk);
    } });
    await pipeline(response, bounded, fs.createWriteStream(partial, { flags: start ? 'a' : 'w' }));
  }
  if ((await fsp.stat(partial)).size !== size || await hash(partial) !== expected) {
    throw new Error('VERIFICATION_FAILED');
  }
  await fsp.rename(partial, file);
  return { status: 'ok', savedToClient: true, size, sha256: expected };
}

async function main(operation) {
  try {
    if (process.argv.length !== 3 && !(process.argv.length === 5 && process.argv[3] === '--ticket-file')) {
      throw new Error('EXPECTED_PATH');
    }
    const input = process.argv.length === 5 ? fs.createReadStream(process.argv[4]) : process.stdin;
    const chunks = [];
    let size = 0;
    for await (const chunk of input) {
      size += chunk.length;
      if (size > 1024 * 1024) {
        throw new Error('TICKET_TOO_LARGE');
      }
      chunks.push(chunk);
    }
    // 先组合字节再解码，避免多字节中文恰好跨stream chunk边界被替换。
    const text = new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks)).replace(/^\uFEFF/, '');
    const result = await operation(JSON.parse(text), process.argv[2]);
    process.stdout.write(JSON.stringify(result) + '\n');
  } catch (error) {
    // 原异常可能包含签名URL或代理口令，只公开预定义代码。
    const code = /^[A-Z][A-Z_0-9]+$/.test(error.message) ? error.message : 'TRANSFER_FAILED';
    process.stdout.write(JSON.stringify({ status: 'failed', errorCode: code, message: '保留原上传或文件身份查询状态；检查出口、有效期和校验结果。' }) + '\n');
    process.exitCode = 1;
  }
}

module.exports = { upload, download, main, hash };
