import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

let sharedLoader = null;

/** Create a GLTFLoader configured with Meshopt decompression. */
export function createGLTFLoader() {
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  return loader;
}

/** Shared GLTFLoader singleton for browser and test runtimes. */
export function getGLTFLoader() {
  if (!sharedLoader) sharedLoader = createGLTFLoader();
  return sharedLoader;
}

/** Load a GLB with lightweight retry for transient mobile / CDN network drops. */
export async function loadGLB(url, { retries = 2, delayMs = 450 } = {}) {
  const loader = getGLTFLoader();
  let lastError;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      return await loader.loadAsync(url);
    } catch (error) {
      lastError = error;
      if (attempt < retries) {
        await new Promise((resolve) => setTimeout(resolve, delayMs * (attempt + 1)));
      }
    }
  }
  throw lastError;
}

/** Parse an ArrayBuffer / Uint8Array GLB (used by Node.js verification suites). */
export async function parseGLB(bytes, path = '') {
  await MeshoptDecoder.ready;
  const buffer = bytes instanceof ArrayBuffer
    ? bytes
    : bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  return getGLTFLoader().parseAsync(buffer, path);
}
