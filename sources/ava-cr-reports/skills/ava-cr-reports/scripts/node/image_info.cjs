// 读取常见图片头，不重编码素材；64MiB上限限制内存使用。
const fs = require('node:fs/promises');
const crypto = require('node:crypto');

async function main() {
  try {
    if (process.argv.length !== 3 || (await fs.stat(process.argv[2])).size > 64 * 1024 * 1024) {
      throw new Error('INVALID_INPUT');
    }
    const data = await fs.readFile(process.argv[2]);
    let width = 0;
    let height = 0;
    let kind;
    if (data.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))) {
      kind = 'png';
      width = data.readUInt32BE(16);
      height = data.readUInt32BE(20);
    } else if (data.toString('ascii', 0, 2) === 'BM') {
      kind = 'bmp';
      const header = data.readUInt32LE(14);
      if (header === 12) {
        width = data.readUInt16LE(18);
        height = data.readUInt16LE(20);
      } else if (header >= 40) {
        width = data.readInt32LE(18);
        height = Math.abs(data.readInt32LE(22));
      }
    } else if (data[0] === 255 && data[1] === 216) {
      kind = 'jpg';
      let offset = 2;
      while (offset + 4 <= data.length) {
        if (data[offset++] !== 255) {
          break;
        }
        while (data[offset] === 255) {
          offset++;
        }
        const marker = data[offset++];
        if ([217, 218].includes(marker)) {
          break;
        }
        if (marker === 1 || marker >= 208 && marker <= 215) {
          continue;
        }
        const length = data.readUInt16BE(offset);
        if (length < 2) {
          break;
        }
        if ([192, 193, 194, 195, 197, 198, 199, 201, 202, 203, 205, 206, 207].includes(marker)) {
          height = data.readUInt16BE(offset + 3);
          width = data.readUInt16BE(offset + 5);
          break;
        }
        offset += length;
      }
    }
    if (!(width > 0 && height > 0)) {
      throw new Error('UNSUPPORTED_IMAGE');
    }
    process.stdout.write(JSON.stringify({ status: 'ok', kind, width, height, size: data.length,
      sha256: crypto.createHash('sha256').update(data).digest('hex') }) + '\n');
  } catch {
    process.stdout.write(JSON.stringify({ status: 'failed', message: '无法读取PNG/JPEG/BMP尺寸。' }) + '\n');
    process.exitCode = 1;
  }
}
module.exports = { main };
if (require.main === module) {
  main();
}
