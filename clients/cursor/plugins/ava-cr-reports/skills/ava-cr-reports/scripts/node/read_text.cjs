// 中文终端乱码时分页读取UTF-8说明，以ASCII JSON输出；不改变宿主或安全策略。
const fs = require('node:fs');
const { TextDecoder } = require('node:util');

try {
  const args = process.argv.slice(2);
  const path = args.shift();
  let offset = 0;
  let limit = 100;
  while (args.length) {
    const flag = args.shift();
    const value = args.shift();
    if (!/^[0-9]+$/.test(value || '')) {
      throw new Error('invalid_page');
    }
    if (flag === '--offset') {
      offset = Number(value);
    } else if (flag === '--limit') {
      limit = Number(value);
    } else {
      throw new Error('unknown_argument');
    }
  }
  if (!path || !Number.isSafeInteger(offset) || !Number.isSafeInteger(limit) || limit < 1 || limit > 200) {
    throw new Error('invalid_page');
  }
  // 最多读取4MiB；不以替换字符修复损坏的UTF-8，以免误读操作约束。
  const file = fs.openSync(path, 'r');
  let data;
  try {
    const buffer = Buffer.alloc(4 * 1024 * 1024 + 1);
    let count = 0;
    while (count < buffer.length) {
      const size = fs.readSync(file, buffer, count, buffer.length - count, null);
      if (!size) {
        break;
      }
      count += size;
    }
    if (count > 4 * 1024 * 1024) {
      throw new Error('text_too_large');
    }
    data = buffer.subarray(0, count);
  } finally {
    fs.closeSync(file);
  }
  const text = new TextDecoder('utf-8', { fatal: true }).decode(data).replace(/^\uFEFF/, '');
  const lines = text.length ? text.split(/\r\n|\n|\r/) : [];
  if (lines.length && lines[lines.length - 1] === '') {
    lines.pop();
  }
  const page = [];
  let length = 0;
  for (const line of lines.slice(offset, offset + limit)) {
    if (length + line.length > 24000) {
      if (!page.length) {
        throw new Error('line_too_long');
      }
      break;
    }
    page.push(line);
    length += line.length;
  }
  const end = offset + page.length;
  const output = JSON.stringify({ status: 'ok', offset, lines: page, nextOffset: end < lines.length ? end : null });
  process.stdout.write(output.replace(/[\u007f-\uffff]/g, char => '\\u' + char.charCodeAt(0).toString(16).padStart(4, '0')) + '\n');
} catch (error) {
  process.stdout.write(JSON.stringify({ status: 'failed', errorType: error.name }) + '\n');
  process.exitCode = 1;
}
