// The registry of adapters (registries/adapters.json) says which code a version is: it must be this code.
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

const root = new URL('../../../', import.meta.url);
const { entries } = JSON.parse(await readFile(new URL('registries/adapters.json', root), 'utf8'));

for (const e of entries) {
  test(`registry: ${e.name} is the adapter in this repository`, async () => {
    const digest = createHash('sha256').update(await readFile(new URL(e.source, root))).digest('hex');
    const { VERSION, load, reader } = await import(new URL(e.source, root).href);
    assert.equal(e.version, VERSION, 'registries/adapters.json: version is not the VERSION of the module');
    assert.equal(e.sha256, digest, 'registries/adapters.json: sha256 is not that of the module. If the code changed, raise VERSION too');
    assert.equal(e.module, `https://gilyon.org/${e.source}`);
    assert.equal(typeof load, 'function');
    assert.equal(typeof reader, 'function');
  });
}
