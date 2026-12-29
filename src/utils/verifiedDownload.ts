import { RELEASE_META, type ReleaseFileEntry } from './releaseData.ts';

export type ZipSource = 'binary' | 'base64' | 'embedded';

export interface VerifiedZipDownloadResult {
  ok: boolean;
  source?: ZipSource;
  bytes?: number;
  sha256?: string;
  error?: string;
}

export interface VerifiedFileDownloadResult {
  ok: boolean;
  source?: 'direct' | 'zip-fallback';
  bytes?: number;
  sha256?: string;
  error?: string;
}

let cachedVerifiedZip: { bytes: Uint8Array<ArrayBuffer>; source: ZipSource; sha256: string } | null = null;

function toOwnedBytes(input: Uint8Array): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(new ArrayBuffer(input.byteLength));
  out.set(input);
  return out;
}

export function decodeBase64ToBytes(b64: string): Uint8Array<ArrayBuffer> {
  const clean = b64.replace(/\s+/g, '');
  if (typeof atob === 'function') {
    const bin = atob(clean);
    const out = new Uint8Array(new ArrayBuffer(bin.length));
    for (let i = 0; i < bin.length; i += 1) {
      out[i] = bin.charCodeAt(i);
    }
    return out;
  }
  // Node.js fallback for automated tests
  const buf = Buffer.from(clean, 'base64');
  const out = new Uint8Array(new ArrayBuffer(buf.byteLength));
  out.set(buf);
  return out;
}

// Compact FIPS 180-4 SHA-256 fallback when crypto.subtle is unavailable
const SHA256_K = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]);

function sha256FallbackHex(bytes: Uint8Array): string {
  const len = bytes.length;
  const bitLenHi = Math.floor((len * 8) / 0x100000000);
  const bitLenLo = (len * 8) >>> 0;
  const paddedLen = Math.ceil((len + 9) / 64) * 64;
  const padded = new Uint8Array(paddedLen);
  padded.set(bytes);
  padded[len] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(paddedLen - 8, bitLenHi, false);
  view.setUint32(paddedLen - 4, bitLenLo, false);

  let h0 = 0x6a09e667;
  let h1 = 0xbb67ae85;
  let h2 = 0x3c6ef372;
  let h3 = 0xa54ff53a;
  let h4 = 0x510e527f;
  let h5 = 0x9b05688c;
  let h6 = 0x1f83d9ab;
  let h7 = 0x5be0cd19;

  const w = new Uint32Array(64);
  for (let offset = 0; offset < paddedLen; offset += 64) {
    for (let i = 0; i < 16; i += 1) {
      w[i] = view.getUint32(offset + i * 4, false);
    }
    for (let i = 16; i < 64; i += 1) {
      const s0 = ((w[i - 15] >>> 7) | (w[i - 15] << 25)) ^ ((w[i - 15] >>> 18) | (w[i - 15] << 14)) ^ (w[i - 15] >>> 3);
      const s1 = ((w[i - 2] >>> 17) | (w[i - 2] << 15)) ^ ((w[i - 2] >>> 19) | (w[i - 2] << 13)) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
    }
    let a = h0;
    let b = h1;
    let c = h2;
    let d = h3;
    let e = h4;
    let f = h5;
    let g = h6;
    let h = h7;

    for (let i = 0; i < 64; i += 1) {
      const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
      const ch = (e & f) ^ (~e & g);
      const temp1 = (h + S1 + ch + SHA256_K[i] + w[i]) >>> 0;
      const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const temp2 = (S0 + maj) >>> 0;

      h = g;
      g = f;
      f = e;
      e = (d + temp1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) >>> 0;
    }

    h0 = (h0 + a) >>> 0;
    h1 = (h1 + b) >>> 0;
    h2 = (h2 + c) >>> 0;
    h3 = (h3 + d) >>> 0;
    h4 = (h4 + e) >>> 0;
    h5 = (h5 + f) >>> 0;
    h6 = (h6 + g) >>> 0;
    h7 = (h7 + h) >>> 0;
  }

  return [h0, h1, h2, h3, h4, h5, h6, h7]
    .map((n) => n.toString(16).padStart(8, '0'))
    .join('');
}

export async function sha256Hex(bytes: Uint8Array): Promise<string> {
  if (globalThis.crypto?.subtle) {
    try {
      const digest = await globalThis.crypto.subtle.digest('SHA-256', toOwnedBytes(bytes));
      const view = new Uint8Array(digest);
      let hex = '';
      for (let i = 0; i < view.length; i += 1) {
        hex += view[i].toString(16).padStart(2, '0');
      }
      return hex;
    } catch {
      // Fall through to pure-JS implementation
    }
  }
  return sha256FallbackHex(bytes);
}

export function hasValidZipStructure(bytes: Uint8Array): boolean {
  if (bytes.length < 22) return false;
  // Local File Header signature: PK\x03\x04
  if (bytes[0] !== 0x50 || bytes[1] !== 0x4b || bytes[2] !== 0x03 || bytes[3] !== 0x04) {
    return false;
  }
  // End of Central Directory (EOCD) signature: PK\x05\x06
  const minOffset = Math.max(0, bytes.length - 65557);
  for (let i = bytes.length - 22; i >= minOffset; i -= 1) {
    if (bytes[i] === 0x50 && bytes[i + 1] === 0x4b && bytes[i + 2] === 0x05 && bytes[i + 3] === 0x06) {
      return true;
    }
  }
  return false;
}

export async function verifyZipBytes(
  bytes: Uint8Array,
  expectedBytes: number = RELEASE_META.zipBytes,
  expectedSha256: string = RELEASE_META.zipSha256
): Promise<{ valid: boolean; sha256: string; reason?: string }> {
  if (bytes.byteLength !== expectedBytes) {
    return {
      valid: false,
      sha256: '',
      reason: `Ukuran tidak sesuai (${bytes.byteLength} B vs ${expectedBytes} B)`,
    };
  }
  if (!hasValidZipStructure(bytes)) {
    return {
      valid: false,
      sha256: '',
      reason: 'Header/EOCD ZIP tidak valid (bukan arsip PK ZIP)',
    };
  }
  const actualSha = await sha256Hex(bytes);
  if (actualSha.toLowerCase() !== expectedSha256.toLowerCase()) {
    return {
      valid: false,
      sha256: actualSha,
      reason: `SHA-256 tidak cocok (${actualSha.slice(0, 12)}...)`,
    };
  }
  return { valid: true, sha256: actualSha };
}

export async function getVerifiedReleaseZipBytes(): Promise<{
  bytes: Uint8Array<ArrayBuffer>;
  source: ZipSource;
  sha256: string;
}> {
  if (cachedVerifiedZip) {
    return cachedVerifiedZip;
  }

  // Layer 1: Direct binary fetch (authenticated same-origin)
  try {
    const res = await fetch(`${RELEASE_META.zipHref}?t=${Date.now()}`, {
      cache: 'no-store',
      credentials: 'same-origin',
    });
    if (res.ok) {
      const buf = await res.arrayBuffer();
      const bytes = new Uint8Array(buf);
      const check = await verifyZipBytes(bytes);
      if (check.valid) {
        cachedVerifiedZip = { bytes: toOwnedBytes(bytes), source: 'binary', sha256: check.sha256 };
        return cachedVerifiedZip;
      }
    }
  } catch {
    // Fall through to Layer 2
  }

  // Layer 2: Pure ASCII Base64 fetch (immune to proxy binary/UTF-8 mangling)
  try {
    const res = await fetch(`${RELEASE_META.zipHref}.b64.txt?t=${Date.now()}`, {
      cache: 'no-store',
      credentials: 'same-origin',
    });
    if (res.ok) {
      const text = await res.text();
      if (text && !text.trimStart().startsWith('<')) {
        const bytes = decodeBase64ToBytes(text);
        const check = await verifyZipBytes(bytes);
        if (check.valid) {
          cachedVerifiedZip = { bytes, source: 'base64', sha256: check.sha256 };
          return cachedVerifiedZip;
        }
      }
    }
  } catch {
    // Fall through to Layer 3
  }

  // Layer 3: Lazy-loaded JS bundle payload (guaranteed via Vite module pipeline)
  const mod = await import('./embeddedReleaseZip.ts');
  const bytes = decodeBase64ToBytes(mod.EMBEDDED_RELEASE_ZIP_B64);
  const check = await verifyZipBytes(bytes);
  if (!check.valid) {
    throw new Error(check.reason || 'Verifikasi integritas ZIP gagal di seluruh jalur.');
  }
  cachedVerifiedZip = { bytes, source: 'embedded', sha256: check.sha256 };
  return cachedVerifiedZip;
}

export function triggerBlobDownload(bytes: Uint8Array, filename: string, mimeType: string): void {
  const blob = new Blob([toOwnedBytes(bytes)], { type: mimeType });
  const blobUrl = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = blobUrl;
  anchor.download = filename;
  anchor.rel = 'noopener';
  anchor.style.display = 'none';
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.setTimeout(() => {
    URL.revokeObjectURL(blobUrl);
  }, 60_000);
}

export async function downloadVerifiedReleaseZip(): Promise<VerifiedZipDownloadResult> {
  try {
    const verified = await getVerifiedReleaseZipBytes();
    triggerBlobDownload(verified.bytes, RELEASE_META.zipName, 'application/zip');
    return {
      ok: true,
      source: verified.source,
      bytes: verified.bytes.byteLength,
      sha256: verified.sha256,
    };
  } catch (err) {
    return {
      ok: false,
      error: err instanceof Error ? err.message : 'Gagal mengunduh ZIP terverifikasi.',
    };
  }
}

async function inflateRawBytes(compressed: Uint8Array): Promise<Uint8Array<ArrayBuffer>> {
  if (typeof DecompressionStream !== 'function') {
    throw new Error('DecompressionStream tidak tersedia di browser ini.');
  }
  const stream = new Blob([toOwnedBytes(compressed)])
    .stream()
    .pipeThrough(new DecompressionStream('deflate-raw'));
  const ab = await new Response(stream).arrayBuffer();
  return new Uint8Array(ab);
}

export async function extractFileFromZipBytes(
  zipBytes: Uint8Array,
  targetFilename: string
): Promise<Uint8Array<ArrayBuffer> | null> {
  const view = new DataView(zipBytes.buffer, zipBytes.byteOffset, zipBytes.byteLength);
  let eocdOffset = -1;
  const minOffset = Math.max(0, zipBytes.length - 65557);
  for (let i = zipBytes.length - 22; i >= minOffset; i -= 1) {
    if (view.getUint32(i, true) === 0x06054b50) {
      eocdOffset = i;
      break;
    }
  }
  if (eocdOffset < 0) return null;

  const entryCount = view.getUint16(eocdOffset + 10, true);
  const cdOffset = view.getUint32(eocdOffset + 16, true);
  const decoder = new TextDecoder('utf-8');

  let pos = cdOffset;
  for (let idx = 0; idx < entryCount; idx += 1) {
    if (pos + 46 > zipBytes.length || view.getUint32(pos, true) !== 0x02014b50) {
      break;
    }
    const method = view.getUint16(pos + 10, true);
    const compSize = view.getUint32(pos + 20, true);
    const nameLen = view.getUint16(pos + 28, true);
    const extraLen = view.getUint16(pos + 30, true);
    const commentLen = view.getUint16(pos + 32, true);
    const localOffset = view.getUint32(pos + 42, true);
    const name = decoder.decode(zipBytes.subarray(pos + 46, pos + 46 + nameLen));

    if (name === targetFilename) {
      if (localOffset + 30 > zipBytes.length || view.getUint32(localOffset, true) !== 0x04034b50) {
        return null;
      }
      const localNameLen = view.getUint16(localOffset + 26, true);
      const localExtraLen = view.getUint16(localOffset + 28, true);
      const dataStart = localOffset + 30 + localNameLen + localExtraLen;
      const compSlice = zipBytes.subarray(dataStart, dataStart + compSize);
      if (method === 0) {
        return toOwnedBytes(compSlice);
      }
      if (method === 8) {
        return inflateRawBytes(compSlice);
      }
      return null;
    }

    pos += 46 + nameLen + extraLen + commentLen;
  }

  return null;
}

export async function downloadVerifiedReleaseFile(
  file: ReleaseFileEntry
): Promise<VerifiedFileDownloadResult> {
  const mime = file.name.endsWith('.py')
    ? 'text/x-python;charset=utf-8'
    : file.name.endsWith('.md')
      ? 'text/markdown;charset=utf-8'
      : 'text/plain;charset=utf-8';

  // Layer 1: Direct authenticated fetch + exact byte & SHA-256 prefix check
  try {
    const res = await fetch(`${file.href}?t=${Date.now()}`, {
      cache: 'no-store',
      credentials: 'same-origin',
    });
    if (res.ok) {
      const bytes = new Uint8Array(await res.arrayBuffer());
      if (bytes.byteLength === file.bytes) {
        const hash = await sha256Hex(bytes);
        if (hash.startsWith(file.sha256.toLowerCase())) {
          triggerBlobDownload(bytes, file.name, mime);
          return { ok: true, source: 'direct', bytes: bytes.byteLength, sha256: hash };
        }
      }
    }
  } catch {
    // Fall through to verified ZIP extraction
  }

  // Layer 2: Extract bit-exact file from verified ZIP archive in browser
  try {
    const verifiedZip = await getVerifiedReleaseZipBytes();
    const extracted = await extractFileFromZipBytes(verifiedZip.bytes, file.name);
    if (!extracted || extracted.byteLength !== file.bytes) {
      throw new Error(`Berkas ${file.name} gagal diekstrak dari arsip terverifikasi.`);
    }
    const hash = await sha256Hex(extracted);
    if (!hash.startsWith(file.sha256.toLowerCase())) {
      throw new Error(`Checksum ${file.name} tidak cocok.`);
    }
    triggerBlobDownload(extracted, file.name, mime);
    return { ok: true, source: 'zip-fallback', bytes: extracted.byteLength, sha256: hash };
  } catch (err) {
    return {
      ok: false,
      error: err instanceof Error ? err.message : `Gagal mengunduh ${file.name}.`,
    };
  }
}
