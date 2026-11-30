// 使用已有Poppler生成PNG供Agent调用图片查看能力；成功不代表已进行视觉检查。
// 只使用Node内置模块，不启动Python，不覆盖或清理用户原有文件。
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { spawnSync } = require('node:child_process');

class PreviewError extends Error {
  constructor(code, status = 'failed') {
    super(code);
    this.code = code;
    this.status = status;
  }
}

function runTool(command, args) {
  // 不经过Shell；stdout和stderr都有64KiB上限，每次工具运行最多30秒。
  const result = spawnSync(command, args, {
    shell: false,
    windowsHide: true,
    timeout: 30000,
    maxBuffer: 65536,
    env: { ...process.env, LC_ALL: 'C', LANG: 'C' }
  });
  if (result.error) {
    if (result.error.code === 'ENOENT' || result.error.code === 'EACCES') {
      throw new PreviewError('renderer_unavailable', 'unsupported');
    }
    if (result.error.code === 'ETIMEDOUT') {
      throw new PreviewError('tool_timeout');
    }
    if (result.error.code === 'ENOBUFS') {
      throw new PreviewError('tool_output_limit');
    }
    throw new PreviewError('tool_start');
  }
  if (result.status !== 0) {
    throw new PreviewError('tool_exit');
  }
  return result.stdout;
}

function main() {
  let stage = 'arguments';
  try {
    const args = process.argv.slice(2);
    if (args.length < 2 || (args.length - 2) % 2) {
      throw new PreviewError('invalid_arguments');
    }
    const options = { '--pages': '1', '--max-size': '1600', '--pdfinfo': 'pdfinfo', '--pdftoppm': 'pdftoppm' };
    const seen = new Set();
    for (let index = 2; index < args.length; index += 2) {
      const key = args[index];
      if (!Object.hasOwn(options, key) || seen.has(key)) {
        throw new PreviewError('invalid_arguments');
      }
      seen.add(key);
      options[key] = args[index + 1];
    }
    if (!/^[1-9][0-9]{0,4}(,[1-9][0-9]{0,4}){0,5}$/.test(options['--pages'])) {
      throw new PreviewError('invalid_pages');
    }
    const pages = options['--pages'].split(',').map(Number);
    if (new Set(pages).size !== pages.length) {
      throw new PreviewError('invalid_pages');
    }
    if (!/^[0-9]{1,4}$/.test(options['--max-size'])) {
      throw new PreviewError('invalid_size');
    }
    const maxSize = Number(options['--max-size']);
    if (maxSize < 64 || maxSize > 2400) {
      throw new PreviewError('invalid_size');
    }
    stage = 'input';
    const source = fs.realpathSync(args[0]);
    const stats = fs.statSync(source);
    if (!stats.isFile() || stats.size < 8 || stats.size > 100 * 1024 * 1024) {
      throw new PreviewError('invalid_pdf_size');
    }
    const data = fs.readFileSync(source);
    if (!/^%PDF-[12]\.[0-9]/.test(data.toString('ascii', 0, 8))) {
      throw new PreviewError('invalid_pdf_signature');
    }
    const sourceHash = crypto.createHash('sha256').update(data).digest('hex');
    // 先探测两项能力；显式绝对路径与PATH查找均由操作系统按Unicode处理。
    stage = 'capability';
    runTool(options['--pdfinfo'], ['-v']);
    runTool(options['--pdftoppm'], ['-v']);
    stage = 'metadata';
    const details = runTool(options['--pdfinfo'], [source]).toString('utf8');
    const match = /^Pages:\s+([0-9]+)\s*$/m.exec(details);
    const pageCount = match ? Number(match[1]) : 0;
    if (pageCount < 1 || pageCount > 10000) {
      throw new PreviewError('invalid_page_count');
    }
    if (pages.some(page => page > pageCount)) {
      throw new PreviewError('page_out_of_range');
    }
    stage = 'output';
    const output = path.resolve(args[1]);
    fs.mkdirSync(output, { recursive: true });
    // 每次只在自己新建的子目录内写入；失败时保留文件，绝不递归删除目录。
    const owned = fs.mkdtempSync(path.join(output, 'pdf-preview-'));
    const images = [];
    for (const page of pages) {
      stage = 'render';
      const prefix = path.join(owned, 'page-' + page);
      runTool(options['--pdftoppm'], ['-f', String(page), '-l', String(page), '-singlefile', '-png',
        '-scale-to', String(maxSize), source, prefix]);
      stage = 'image';
      const target = prefix + '.png';
      const imageStats = fs.statSync(target);
      if (!imageStats.isFile() || imageStats.size < 24 || imageStats.size > 32 * 1024 * 1024) {
        throw new PreviewError('invalid_image_size');
      }
      const png = fs.readFileSync(target);
      if (!png.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])) ||
          png.toString('ascii', 12, 16) !== 'IHDR') {
        throw new PreviewError('invalid_png');
      }
      const width = png.readUInt32BE(16);
      const height = png.readUInt32BE(20);
      if (width < 1 || height < 1 || width > maxSize || height > maxSize) {
        throw new PreviewError('invalid_dimensions');
      }
      images.push({ path: target, page, width, height, size: png.length,
        sha256: crypto.createHash('sha256').update(png).digest('hex') });
    }
    stage = 'input';
    if (fs.statSync(source).size > 100 * 1024 * 1024 ||
        crypto.createHash('sha256').update(fs.readFileSync(source)).digest('hex') !== sourceHash) {
      throw new PreviewError('input_changed');
    }
    // ASCII JSON保证PowerShell旧代码页也能读取；路径解码后仍为原Unicode路径。
    const result = { status: 'rendered', pageCount, sourceSha256: sourceHash, visualInspection: false, images };
    process.stdout.write(JSON.stringify(result).replace(/[\u007f-\uffff]/g,
      char => '\\u' + char.charCodeAt(0).toString(16).padStart(4, '0')) + '\n');
  } catch (error) {
    const status = error instanceof PreviewError ? error.status : 'failed';
    const code = error instanceof PreviewError ? error.code : 'operation_failed';
    process.stdout.write(JSON.stringify({ status, stage, errorType: 'preview', code }) + '\n');
    process.exitCode = status === 'unsupported' ? 0 : 1;
  }
}

module.exports = { main };
if (require.main === module) {
  main();
}
