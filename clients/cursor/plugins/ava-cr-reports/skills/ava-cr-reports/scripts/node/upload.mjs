// ESM环境入口，与CommonJS使用同一传输实现。
import transfer from './http.cjs';
await transfer.main(transfer.upload);
