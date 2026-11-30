// 提取MCP传输对象到新临时文件；终端只返回状态，不打印票据或签名URL。
const fs = require('node:fs');
const { TextDecoder } = require('node:util');
const [kind, path, ...extra] = process.argv.slice(2);
let created = false;
try {
  if (!['ticket', 'download'].includes(kind) || !path || (extra.length && (extra.length !== 2 || extra[0] !== '--input'))) {
    throw new Error('invalid_arguments');
  }
  const buffer = Buffer.alloc(4 * 1024 * 1024 + 1);
  let count = 0;
  // 直接文件输入避免PowerShell 5.1管道重编码，stdin方式继续兼容其他Shell。
  const source = extra.length ? fs.openSync(extra[1], 'r') : 0;
  try {
    while (count < buffer.length) {
      const size = fs.readSync(source, buffer, count, buffer.length - count, null);
      if (!size) {
        break;
      }
      count += size;
    }
  } finally {
    if (extra.length) {
      fs.closeSync(source);
    }
  }
  if (count > 4 * 1024 * 1024) {
    throw new Error('input_too_large');
  }
  const raw = new TextDecoder('utf-8', { fatal: true }).decode(buffer.subarray(0, count)).replace(/^\uFEFF/, '');
  const queue = [[JSON.parse(raw), 0]];
  const matches = new Map();
  let visited = 0;
  while (queue.length) {
    const [value, depth] = queue.shift();
    visited += 1;
    if (visited > 64 || depth > 8) {
      throw new Error('wrapper_too_deep');
    }
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      continue;
    }
    if (value.isError === true || Object.hasOwn(value, 'error')) {
      throw new Error('tool_error');
    }
    let candidate;
    const required = ['uploadId', 'uploadUrl', 'statusUrl', 'uploadToken', 'expiresAt', 'maxFileBytes'];
    if (kind === 'ticket' && required.every(key => Object.hasOwn(value, key))) {
      candidate = Object.fromEntries([...required, 'acceptedKind', 'receipt'].filter(key => Object.hasOwn(value, key)).map(key => [key, value[key]]));
    }
    if (kind === 'download' && typeof value.url === 'string' && value.file && Object.hasOwn(value.file, 'size') && Object.hasOwn(value.file, 'sha256')) {
      candidate = { url: value.url, file: { size: value.file.size, sha256: value.file.sha256 } };
    }
    if (candidate) {
      // JSON键顺序可能因客户端包装而变；按所有层级的已知键排序去重，不合并不同票据。
      const keys = new Set();
      JSON.stringify(candidate, (key, value) => {
        keys.add(key);
        return value;
      });
      matches.set(JSON.stringify(candidate, [...keys].sort()), candidate);
    }
    for (const key of ['structuredContent', 'result', 'handoff', 'ticket']) {
      if (value[key] && typeof value[key] === 'object') {
        queue.push([value[key], depth + 1]);
      }
    }
    for (const block of Array.isArray(value.content) ? value.content : []) {
      if (block?.type !== 'text' || typeof block.text !== 'string') {
        continue;
      }
      let parsed;
      try {
        parsed = JSON.parse(block.text);
      } catch {
        continue;
      }
      queue.push([parsed, depth + 1]);
    }
  }
  if (matches.size !== 1) {
    throw new Error('transfer_object_missing_or_ambiguous');
  }
  const file = fs.openSync(path, 'wx', 0o600);
  created = true;
  try {
    fs.writeFileSync(file, JSON.stringify([...matches.values()][0]) + '\n', 'utf8');
  } finally {
    fs.closeSync(file);
  }
  process.stdout.write(JSON.stringify({ status: 'ok', kind, saved: true }) + '\n');
} catch (error) {
  if (created) {
    fs.unlinkSync(path);
  }
  process.stdout.write(JSON.stringify({ status: 'failed', errorType: error.name, message: 'Check response shape and use a new private output path.' }) + '\n');
  process.exitCode = 1;
}
