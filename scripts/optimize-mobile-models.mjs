import fs from 'node:fs/promises';
import path from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import sharp from 'sharp';

const SRC_DIR = path.resolve('public/assets/models');
const OUT_DIR = path.resolve('public/assets/models/mobile');

const PROFILES = {
  'bilili.glb': { ratio: 0.28, error: 0.008, texSize: 1024, quality: 78 },
  'ziluzinha.glb': { ratio: 0.28, error: 0.008, texSize: 1024, quality: 78 },
  'barata_comum.glb': { ratio: 0.18, error: 0.012, texSize: null },
  'barata_alada.glb': { ratio: 0.20, error: 0.012, texSize: null },
  'caixa_areia.glb': { ratio: 0.16, error: 0.012, texSize: null },
  'tigela.glb': { ratio: 0.14, error: 0.012, texSize: null },
  'petisco.glb': { ratio: 0.10, error: 0.015, texSize: null }
};

function countTriangles(doc) {
  let tris = 0;
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      const idx = prim.getIndices();
      const pos = prim.getAttribute('POSITION');
      if (idx) tris += Math.floor(idx.getCount() / 3);
      else if (pos) tris += Math.floor(pos.getCount() / 3);
    }
  }
  return tris;
}

function listNodeSignature(doc) {
  return doc.getRoot().listNodes().map((n) => ({
    name: n.getName(),
    t: n.getTranslation().map((v) => Number(v.toFixed(5)))
  }));
}

async function main() {
  await fs.mkdir(OUT_DIR, { recursive: true });
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
  const loaded = [];

  // Pass 1: Read all GLBs and resize textures with sharp BEFORE initializing Meshopt WASM
  for (const [file, cfg] of Object.entries(PROFILES)) {
    const srcPath = path.join(SRC_DIR, file);
    const srcStat = await fs.stat(srcPath);
    const doc = await io.read(srcPath);
    const beforeTris = countTriangles(doc);
    const beforeNodes = listNodeSignature(doc);

    if (cfg.texSize) {
      for (const tex of doc.getRoot().listTextures()) {
        const img = tex.getImage();
        if (!img) continue;
        const resized = await sharp(Buffer.from(img))
          .resize(cfg.texSize, cfg.texSize)
          .jpeg({ quality: cfg.quality })
          .toBuffer();
        tex.setImage(new Uint8Array(resized));
        tex.setMimeType('image/jpeg');
      }
    }

    loaded.push({ file, cfg, srcStat, doc, beforeTris, beforeNodes });
  }

  // Pass 2: Simplify geometry with MeshoptSimplifier while preserving all nodes & pivots
  const { weld, simplify, dedup } = await import('@gltf-transform/functions');
  const { MeshoptSimplifier } = await import('meshoptimizer');
  await MeshoptSimplifier.ready;
  const report = [];

  for (const item of loaded) {
    const { file, cfg, srcStat, doc, beforeTris, beforeNodes } = item;
    const outPath = path.join(OUT_DIR, file);

    await doc.transform(
      weld({ tolerance: 0.0001 }),
      simplify({
        simplifier: MeshoptSimplifier,
        ratio: cfg.ratio,
        error: cfg.error,
        lockBorder: false
      }),
      dedup()
    );

    await io.write(outPath, doc);

    const outStat = await fs.stat(outPath);
    const checkDoc = await io.read(outPath);
    const afterTris = countTriangles(checkDoc);
    const afterNodes = listNodeSignature(checkDoc);

    const sameNodes =
      beforeNodes.length === afterNodes.length &&
      beforeNodes.every((b, i) => b.name === afterNodes[i].name);

    if (!sameNodes) {
      throw new Error(`Hierarquia alterada em ${file}!`);
    }

    report.push({
      file,
      beforeTris,
      afterTris,
      reductionPct: Number(((1 - afterTris / beforeTris) * 100).toFixed(1)),
      beforeMB: Number((srcStat.size / 1048576).toFixed(2)),
      afterMB: Number((outStat.size / 1048576).toFixed(2)),
      nodes: afterNodes.length
    });
  }

  console.table(report);
  const totalBeforeTris = report.reduce((s, r) => s + r.beforeTris, 0);
  const totalAfterTris = report.reduce((s, r) => s + r.afterTris, 0);
  const totalBeforeMB = report.reduce((s, r) => s + r.beforeMB, 0);
  const totalAfterMB = report.reduce((s, r) => s + r.afterMB, 0);
  console.log(
    `Total únicos: ${totalBeforeTris.toLocaleString('pt-BR')} -> ${totalAfterTris.toLocaleString('pt-BR')} tris (${((1 - totalAfterTris / totalBeforeTris) * 100).toFixed(1)}% menor) | ${totalBeforeMB.toFixed(2)} MB -> ${totalAfterMB.toFixed(2)} MB`
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
