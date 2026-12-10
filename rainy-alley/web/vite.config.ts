import { defineConfig } from 'vite';

export default defineConfig({
  server: { port: 5173, host: '127.0.0.1' },
  build: { target: 'es2022' },
  // .f16z files are gzip data we decompress ourselves: never let the server re-encode them
  assetsInclude: ['**/*.f16z'],
});
