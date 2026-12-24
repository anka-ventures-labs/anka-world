// node lanes.mjs MAP.osm OUT.json [tagged]: lanes, junctions and who may go where from an OpenStreetMap extract.
// With `tagged` only streets that say so have pavements. Run by build.py, not by hand.
import { readFileSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'

const [map, out, pavements] = process.argv.slice(2)
let at
try {
  at = dirname(createRequire(import.meta.url).resolve('osm2streets-js/package.json'))
} catch {
  console.error('osm2streets-js is missing. Run: npm ci --prefix tools/streets')
  process.exit(1)
}
// The package is a browser module without a type, so Node must be told that it is one.
const source = readFileSync(join(at, 'osm2streets_js.js')).toString('base64')
const { initSync, JsStreetNetwork } = await import('data:text/javascript;base64,' + source)
initSync(readFileSync(join(at, 'osm2streets_js_bg.wasm')))
// It reports every short road that it folds away. build.py reports what matters.
const say = console.error
let last = ''
for (const loud of ['log', 'info', 'warn', 'debug', 'error']) console[loud] = (...words) => { last = words.join(' ') }
process.on('uncaughtException', (problem) => { say(problem.message, last.slice(0, 500)); process.exit(1) })
const net = new JsStreetNetwork(readFileSync(map, 'utf8'), '', {
  debug_each_step: false,
  dual_carriageway_experiment: false,
  sidepath_zipping_experiment: false,
  inferred_sidewalks: pavements !== 'tagged',
  inferred_kerbs: true,
  osm2lanes: false,
})
const read = (name) => JSON.parse(net[name]())
// Its shapes know stock widths only. They are here to tie its own metres to the map.
writeFileSync(out, JSON.stringify({ network: read('toJson'), plain: read('toGeojsonPlain').features.filter((f) => f.properties.type === 'intersection') }))
