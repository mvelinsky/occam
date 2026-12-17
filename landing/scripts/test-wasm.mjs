import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { loadPyodide } from 'pyodide'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const wasmDir = path.resolve(__dirname, '../public/wasm')
const manifest = JSON.parse(fs.readFileSync(path.join(wasmDir, 'manifest.json'), 'utf8'))

const t0 = performance.now()
const pyodide = await loadPyodide()
await pyodide.loadPackage(manifest.pyodidePackages)

const sitePackages = pyodide.runPython('import site; site.getsitepackages()[0]')
for (const w of manifest.wheels) {
  const buf = fs.readFileSync(path.join(wasmDir, w.name))
  pyodide.unpackArchive(new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength), 'wheel', {
    extractDir: sitePackages,
  })
}

pyodide.runPython(`
import importlib, json
importlib.invalidate_caches()
from occam.playground import Playground

_occam_app = Playground("en_core_web_sm")

def _occam_dispatch(method: str, raw_params: str) -> str:
    params = json.loads(raw_params) if raw_params else {}
    if method == "boot_info":
        return json.dumps({"health": _occam_app.health(), "rules": _occam_app.rules()["rules"]})
    if method == "check":
        return json.dumps(_occam_app.check(str(params.get("text") or ""), str(params.get("mode") or "auto"), str(params.get("uiScope") or "text")))
    if method == "explain":
        return json.dumps(_occam_app.explain(str(params.get("text") or ""), params.get("ruleId"), params.get("pairedTitle"), params.get("treeExpr")))
    raise ValueError(method)
`)

const dispatch = pyodide.globals.get('_occam_dispatch')
const bootInfo = JSON.parse(dispatch('boot_info', '{}'))
assert.equal(bootInfo.health.ok, true)
assert.equal(bootInfo.health.model, 'en_core_web_sm')
assert.ok(bootInfo.rules.length >= 30, `Expected >=30 rules, got ${bootInfo.rules.length}`)

const proseCheck = JSON.parse(
  dispatch(
    'check',
    JSON.stringify({
      mode: 'markdown',
      text: 'It is not merely a syntax linter — it is a weapon. Each model produces fewer buzzwords, and the ones that remain are harder to spot by eye.',
    }),
  ),
)
assert.ok(proseCheck.findings.length >= 2, `Expected >=2 prose findings, got ${proseCheck.findings.length}`)

const uiCheck = JSON.parse(
  dispatch(
    'check',
    JSON.stringify({
      mode: 'ui',
      text: '<h2 data-occam="title">Workspace Settings</h2><p data-occam="subtitle">Manage your workspace settings from this page.</p>',
    }),
  ),
)
assert.ok(uiCheck.findings.length >= 1, `Expected >=1 UI finding, got ${uiCheck.findings.length}`)

const cleanCheck = JSON.parse(
  dispatch(
    'check',
    JSON.stringify({
      mode: 'markdown',
      text: '# Loopback Daemon\n\nOccam loads spaCy once in a background process and reuses the pipeline across runs.\n\nSingle-file checks finish in 55 ms.',
    }),
  ),
)
assert.equal(cleanCheck.findings.length, 0, `Expected 0 clean findings, got ${JSON.stringify(cleanCheck.findings)}`)

const explainRes = JSON.parse(
  dispatch(
    'explain',
    JSON.stringify({
      text: 'The ones that remain are harder to spot by eye.',
      treeExpr: "verb > 'by' > 'eye'",
    }),
  ),
)
assert.equal(explainRes.dsl_error, null)
assert.ok(explainRes.sentences[0].matched_tokens.length >= 3)

console.log(
  `✓ Occam WASM verified in ${Math.round(performance.now() - t0)} ms (${bootInfo.rules.length} rules, check=${proseCheck.ms} ms, explain=${explainRes.ms} ms)`,
)
