import {defineConfig} from 'vite';

export default defineConfig({
  base: process.env.VITE_BASE || './',
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/three')) return 'three';
        },
      },
    },
  },
});
