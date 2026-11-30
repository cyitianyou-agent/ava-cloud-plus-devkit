// CommonJS环境入口；不选择或启动其他运行时。
const { main, upload } = require('./http.cjs');
main(upload);
