import fs from 'node:fs';
import path from 'node:path';
import type { Plugin } from 'vite';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const DATA_DIR = path.resolve(__dirname, 'data');

const MIME_TYPES: Record<string, string> = {
  '.json': 'application/json; charset=utf-8',
  '.geojson': 'application/geo+json; charset=utf-8',
  '.pdf': 'application/pdf',
  '.sql': 'text/plain; charset=utf-8',
  '.db': 'application/octet-stream',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
};

function serveAndCopyDataDir(): Plugin {
  return {
    name: 'integral-geo-data-dir',
    configureServer(server) {
      server.middlewares.use('/data', (req, res, next) => {
        const reqPath = (req.url || '/').split('?')[0] || '/';
        const safeRel = path.normalize(reqPath).replace(/^(\.\.(\/|\\|$))+/, '');
        const fullPath = path.join(DATA_DIR, safeRel);
        if (!fullPath.startsWith(DATA_DIR) || !fs.existsSync(fullPath) || fs.statSync(fullPath).isDirectory()) {
          next();
          return;
        }
        const ext = path.extname(fullPath).toLowerCase();
        res.setHeader('Content-Type', MIME_TYPES[ext] || 'application/octet-stream');
        fs.createReadStream(fullPath).pipe(res);
      });
    },
    configurePreviewServer(server) {
      server.middlewares.use('/data', (req, res, next) => {
        const reqPath = (req.url || '/').split('?')[0] || '/';
        const safeRel = path.normalize(reqPath).replace(/^(\.\.(\/|\\|$))+/, '');
        const fullPath = path.join(DATA_DIR, safeRel);
        if (!fullPath.startsWith(DATA_DIR) || !fs.existsSync(fullPath) || fs.statSync(fullPath).isDirectory()) {
          next();
          return;
        }
        const ext = path.extname(fullPath).toLowerCase();
        res.setHeader('Content-Type', MIME_TYPES[ext] || 'application/octet-stream');
        fs.createReadStream(fullPath).pipe(res);
      });
    },
    closeBundle() {
      const distDataDir = path.resolve(__dirname, 'dist', 'data');
      if (fs.existsSync(DATA_DIR)) {
        fs.cpSync(DATA_DIR, distDataDir, { recursive: true });
      }
    },
  };
}

export default defineConfig({
  plugins: [react(), serveAndCopyDataDir()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: {
      modules: {
        classNameStrategy: 'non-scoped',
      },
    },
  },
});
