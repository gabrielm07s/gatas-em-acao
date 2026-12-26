import { existsSync, mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const root = fileURLToPath(new URL('../', import.meta.url));
const env = process.env;
const clang = process.platform === 'win32' ? 'clang++.exe' : 'clang++';
const host = { win32: 'windows-x86_64', linux: 'linux-x86_64', darwin: 'darwin-x86_64' }[process.platform];
const sdk = env.ANDROID_SDK_ROOT || env.ANDROID_HOME || join(env.LOCALAPPDATA || '', 'Android', 'Sdk');
const ndk = join(sdk, 'ndk');
const versions = existsSync(ndk)
  ? readdirSync(ndk).sort((a, b) => b.localeCompare(a, 'en', { numeric: true }))
  : [];
const candidates = [
  env.WASM_CXX,
  clang,
  'clang',
  ...[env.ANDROID_NDK_HOME, ...versions.map((v) => join(ndk, v))]
    .filter(Boolean)
    .map((p) => join(p, 'toolchains', 'llvm', 'prebuilt', host, 'bin', clang))
].filter(Boolean);
const out = 'public/wasm/sim_core.wasm';
mkdirSync(join(root, 'public/wasm'), { recursive: true });
const args = [
  '--target=wasm32',
  '-std=c++17',
  '-O3',
  '-ffp-contract=off',
  '-nostdlib',
  '-fno-exceptions',
  '-fno-rtti',
  '-Wall',
  '-Wextra',
  '-Werror',
  'native/cpp/sim_core.cpp',
  '-Wl,--no-entry,--strip-all,--export-memory,--export=abi,--export=grid,--export=colliders,--export=state,--export=step',
  '-Wl,--initial-memory=262144,--max-memory=262144',
  '-o',
  out
];
let built = false;
for (const bin of candidates) {
  const check = spawnSync(bin, ['--print-targets'], { encoding: 'utf8' });
  if (!check.stdout?.includes('wasm32')) continue;
  const result = spawnSync(bin, args, { cwd: root, encoding: 'utf8' });
  if (result.status === 0) {
    const bytes = readFileSync(join(root, out));
    const { instance } = await WebAssembly.instantiate(bytes);
    if (instance.exports.abi() !== 1) throw Error('ABI incompatível');
    console.log(`Clang wasm32 · ${out} · ${bytes.length} bytes · ABI 1`);
    built = true;
    break;
  }
  console.error(result.stderr || result.error);
  if (bin === env.WASM_CXX) break;
}
if (!built) {
  console.error(
    'Falha ao compilar. Use Clang com wasm32 e wasm-ld ou defina WASM_CXX. Consulte native/cpp/README.md.'
  );
  process.exitCode = 1;
}
