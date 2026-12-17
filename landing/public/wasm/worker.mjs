// Occam 100% client-side WebAssembly Worker (Pyodide 0.26 + spaCy 3.8 + en_core_web_sm)

let dispatch = null
let bootPromise = null

function postBoot(pct, stage, detail = '') {
  self.postMessage({ type: 'boot', pct, stage, detail })
}

async function fetchWheelWithProgress(url, onChunk) {
  const res = await fetch(url)
  if (!res.ok) throw new Error(`Failed to fetch ${url} (HTTP ${res.status})`)
  if (!res.body) {
    const buf = await res.arrayBuffer()
    onChunk(buf.byteLength)
    return new Uint8Array(buf)
  }
  const reader = res.body.getReader()
  const chunks = []
  let total = 0
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    chunks.push(value)
    total += value.byteLength
    onChunk(value.byteLength)
  }
  const merged = new Uint8Array(total)
  let offset = 0
  for (const c of chunks) {
    merged.set(c, offset)
    offset += c.byteLength
  }
  return merged
}

async function boot() {
  const t0 = performance.now()
  postBoot(6, 'Fetching WASM manifest', '100% browser-local · zero server calls')

  const manifestUrl = new URL('./manifest.json', import.meta.url)
  const manifestRes = await fetch(manifestUrl)
  if (!manifestRes.ok) throw new Error(`Manifest HTTP ${manifestRes.status}`)
  const manifest = await manifestRes.json()

  postBoot(12, 'Booting Python 3.12 WebAssembly', `Pyodide v${manifest.pyodideVersion}`)
  const { loadPyodide } = await import(`${manifest.pyodideCdn}pyodide.mjs`)
  const pyodide = await loadPyodide({ indexURL: manifest.pyodideCdn })

  postBoot(28, 'Loading compiled runtime extensions', 'numpy · pydantic_core · pyyaml')
  const [, wheelBuffers] = await Promise.all([
    pyodide.loadPackage(manifest.pyodidePackages),
    (async () => {
      const expectedTotal = manifest.wheels.reduce((acc, w) => acc + (w.bytes || 0), 0) || 13_800_000
      let received = 0
      let lastPost = 0
      const onBytes = (delta) => {
        received += delta
        const now = performance.now()
        if (now - lastPost > 60 || received >= expectedTotal) {
          lastPost = now
          const ratio = Math.min(received / expectedTotal, 1)
          const mb = (received / (1024 * 1024)).toFixed(1)
          const totalMb = (expectedTotal / (1024 * 1024)).toFixed(1)
          postBoot(
            Math.round(30 + ratio * 52),
            'Downloading spaCy WASM + en_core_web_sm',
            `${mb} / ${totalMb} MB (NER-stripped)`,
          )
        }
      }
      return Promise.all(
        manifest.wheels.map((w) => fetchWheelWithProgress(new URL(`./${w.name}`, import.meta.url), onBytes)),
      )
    })(),
  ])

  postBoot(86, 'Unpacking wheels into WASM memory', `${wheelBuffers.length} archives`)
  const sitePackages = pyodide.runPython('import site; site.getsitepackages()[0]')
  for (const buf of wheelBuffers) {
    pyodide.unpackArchive(buf, 'wheel', { extractDir: sitePackages })
  }

  postBoot(93, 'Compiling syntax-tree rules on en_core_web_sm', 'DependencyMatcher + extractors')
  pyodide.runPython(`
import importlib
import json
importlib.invalidate_caches()
from occam.playground import Playground

_occam_app = Playground("en_core_web_sm")

def _occam_dispatch(method: str, raw_params: str) -> str:
    params = json.loads(raw_params) if raw_params else {}
    if method == "boot_info":
        return json.dumps({
            "health": _occam_app.health(),
            "rules": _occam_app.rules()["rules"],
        })
    if method == "check":
        return json.dumps(
            _occam_app.check(
                str(params.get("text") or ""),
                str(params.get("mode") or "auto"),
                str(params.get("uiScope") or "text"),
            )
        )
    if method == "explain":
        return json.dumps(
            _occam_app.explain(
                str(params.get("text") or ""),
                params.get("ruleId"),
                params.get("pairedTitle"),
                params.get("treeExpr"),
            )
        )
    raise ValueError(f"Unknown method: {method}")
`)

  dispatch = pyodide.globals.get('_occam_dispatch')
  const info = JSON.parse(dispatch('boot_info', '{}'))
  const bootMs = Math.round(performance.now() - t0)

  postBoot(100, 'Engine armed', `${info.health.model} · ${info.health.rules} rules`)
  self.postMessage({
    type: 'ready',
    health: info.health,
    rules: info.rules,
    bootMs,
  })
}

function ensureBoot() {
  if (!bootPromise) {
    bootPromise = boot().catch((err) => {
      self.postMessage({
        type: 'boot-error',
        error: err instanceof Error ? err.message : String(err),
      })
      throw err
    })
  }
  return bootPromise
}

self.onmessage = async (event) => {
  const msg = event.data
  if (!msg || typeof msg !== 'object') return

  if (msg.type === 'init') {
    try {
      await ensureBoot()
    } catch {
      /* reported via boot-error */
    }
    return
  }

  if (msg.type === 'rpc') {
    const { id, method, params } = msg
    try {
      await ensureBoot()
      const raw = dispatch(method, JSON.stringify(params ?? {}))
      self.postMessage({ type: 'rpc-ok', id, result: JSON.parse(raw) })
    } catch (err) {
      self.postMessage({
        type: 'rpc-err',
        id,
        error: err instanceof Error ? err.message : String(err),
      })
    }
  }
}
