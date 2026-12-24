// tools/play/stream: the real server and the real host, headless, with a place of ten lines and an encoder that only counts pictures.
import { spawn } from 'node:child_process'
import { chmodSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { request } from 'node:http'
import { createServer } from 'node:net'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

if (typeof WebSocket === 'undefined') {
  console.log('SKIPPED stream: this Node has no WebSocket')
  process.exit()
}
const engine = join(dirname(fileURLToPath(import.meta.url)), '..')
const work = mkdtempSync(join(tmpdir(), 'stream-'))
const put = (path, text) => (writeFileSync(join(work, path), text), join(work, path))
for (const folder of ['place', 'bin']) mkdirSync(join(work, folder))
put('place/project.godot', 'config_version=5\n[application]\nconfig/name="Stream"\nrun/main_scene="res://main.tscn"\n')
put('place/main.tscn', '[gd_scene format=3]\n[ext_resource type="Script" path="res://main.gd" id="1"]\n[node name="Main" type="Node3D"]\nscript = ExtResource("1")\n')
put('place/main.gd', `extends Node3D
var held := false
func _process(_dt):
	if Input.is_physical_key_pressed(KEY_W) != held:
		held = not held
		print("HELD ", held)
func _unhandled_input(event):
	if event is InputEventKey: print("KEY ", event.keycode == KEY_W, " ", event.pressed)
	if event is InputEventMouseMotion: print("LOOK ", event.relative.round(), " ", event.button_mask)
	if event is InputEventMouseButton: print("BUTTON ", event.button_index, " ", event.pressed)
func _notification(what):
	if what == NOTIFICATION_WM_CLOSE_REQUEST: print("SAVED ", OS.get_cmdline_user_args().has("--mine"))
`)
// Speaks as ffmpeg does: a header, how it is coded, then a whole picture for every tenth.
put('bin/ffmpeg.mjs', `const tag = (...body) => { const b = Buffer.from(body), head = Buffer.alloc(11), end = Buffer.alloc(4); head[0] = 9; head.writeUIntBE(b.length, 1, 3); end.writeUInt32BE(11 + b.length); return Buffer.concat([head, b, end]) }
const args = process.argv, [w, h] = args[args.indexOf('-s') + 1].split('x').map(Number)
process.stdout.write(Buffer.from('464c5601010000000900000000', 'hex'))
process.stdout.write(tag(0x17, 0, 0, 0, 0, 1, 77, 0, 31))
let had = 0, n = 0
process.stdin.on('data', (d) => { for (had += d.length; had >= w * h * 4; had -= w * h * 4) process.stdout.write(tag(n++ % 10 ? 0x27 : 0x17, 1, 0, 0, 0, 42)) })
`)
const script = (name, text) => chmodSync(put('bin/' + name, '#!/bin/sh\n' + text + '\n'), 0o755)
script('ffmpeg', `exec "${process.execPath}" "${join(work, 'bin/ffmpeg.mjs')}" "$@"`)
script('godot', `exec "${process.env.GODOT || 'godot'}" --headless --no-header "$@"`)

const port = await new Promise((ok) => {
  const one = createServer().listen(0, '127.0.0.1', () => {
    const { port } = one.address()
    one.close(() => ok(port))
  })
})
// prettier-ignore
const server = spawn(process.execPath, [join(engine, 'tools/play/stream/serve.mjs'), join(work, 'place'), '--port', port, '--name', 'A <place>', '--touch', 'E:Use', '--size', '64x36',
  '--home', join(work, 'home'), '--idle', '1', '--', '--mine'].map(String), { env: { ...process.env, PATH: join(work, 'bin') + ':' + process.env.PATH, GODOT: join(work, 'bin/godot') } })
let log = ''
for (const from of [server.stdout, server.stderr]) from.on('data', (data) => (log += data))
let bad = 0
const check = (ok, words) => ok || (bad++, console.log('WRONG', words))
const until = async (ok, words, seconds = 20) => {
  for (let i = 0; i < seconds * 50; i++) {
    if (ok()) return true
    await new Promise((next) => setTimeout(next, 20))
  }
  check(false, words)
}
const get = (headers, path = '/') =>
  new Promise((ok, no) => {
    const ask = request({ host: '127.0.0.1', port, path, headers }, (answer) => {
      let text = ''
      answer.on('data', (d) => (text += d)).on('end', () => ok([answer.statusCode, text]))
    })
    ask.on('error', no).on('upgrade', (answer, socket) => (socket.destroy(), ok([101, '']))).end()
  })
const come = () => {
  const one = { got: [], words: [], socket: new WebSocket(`ws://127.0.0.1:${port}/play`, { headers: { origin: `http://127.0.0.1:${port}` } }) }
  one.socket.binaryType = 'arraybuffer'
  one.socket.onmessage = ({ data }) => {
    const all = Buffer.from(data)
    if (all[0] === 4) one.words.push(JSON.parse(all.subarray(1)))
    else one.got.push(all)
  }
  one.socket.onerror = () => {}
  one.say = (what) => one.socket.send(typeof what === 'string' ? what : JSON.stringify(what))
  return one
}
try {
  await until(() => log.includes('http://'), 'it starts')
  const [code, page] = await get({})
  check(code === 200 && page.includes('"name":"A \\u003cplace>"') && page.includes('[["E","Use"]]'), 'the page knows the place')
  check((await get({}, '/serve.mjs'))[0] === 404, 'nothing else is served')
  const knock = (host, origin) => get({ connection: 'Upgrade', upgrade: 'websocket', 'sec-websocket-key': 'x', host, ...(origin && { origin }) }, '/play')
  check((await knock(`127.0.0.1:${port}`, 'http://elsewhere.example'))[0] === 403, "another site's page stays out")
  check((await knock('elsewhere.example', 'http://elsewhere.example'))[0] === 403, 'and one whose name points here')
  check((await knock(`127.0.0.1:${port}`))[0] === 403, 'and one that does not say what it is')
  check(!log.includes('HELD') && !log.includes('Godot'), 'the game waits for somebody')

  const first = come()
  await until(() => first.words.some((w) => w.state === 'on'), 'the game says it is on', 60)
  await until(() => first.got.filter((g) => g[0] === 2).length > 12, 'pictures come')
  const kinds = first.got.map((g) => g[0]).filter((k) => k < 3)
  check(kinds[0] === 0 && kinds[1] === 1 && kinds[2] === 2, 'how it is coded, a whole picture, then changes: ' + kinds.slice(0, 5))
  first.say({ key: 'W', down: true })
  await until(() => log.includes('HELD true') && log.includes('KEY true true'), 'a key is held, and heard as an event')
  first.say({ look: [0.5, 0.5, 0] })
  first.say({ look: [0.25, 0.5, 1] })
  first.say({ look: [0.5, 1, 1] })
  await until(() => log.includes('BUTTON 1 true') && log.includes('LOOK (16.0, 18.0) 1'), 'a drag turns the view by as much')
  check(!log.includes('LOOK (-16.0, 0.0) 1'), 'a finger that lands has not dragged')
  for (const junk of ['{', 'null', '[]', '{"key":7}', '{"key":"W\\n{}"}', '{"look":[1,2]}', '{"look":[1,"a",0]}', '{"quit":true}']) first.say(junk)

  const second = come()
  await until(() => second.got.some((g) => g[0] === 1), 'somebody who comes later gets a whole picture')
  check(second.got.filter((g) => g[0] < 3).slice(0, 2).map((g) => g[0]).join() === '0,1', 'and nothing before it')
  await until(() => first.words.some((w) => w.watching === true), 'the first one is told')
  await until(() => log.includes('HELD false'), 'nothing stays pressed when the player changes')
  first.say({ key: 'W', down: true })
  second.say({ key: 'Q', down: true })
  await until(() => log.includes('KEY false true'), 'the newest plays')
  await new Promise((next) => setTimeout(next, 300))
  check(log.split('HELD true').length === 2, 'the other one only watches')
  second.socket.close()
  await until(() => first.words.some((w) => w.watching === false), 'and plays again when alone')
  first.say({ key: 'W', down: true })
  await until(() => log.split('HELD true').length === 3, 'with keys that work')
  first.socket.close()
  await until(() => log.includes('SAVED true'), 'the game may save once everybody has left, and it had its own arguments')
  await new Promise((next) => setTimeout(next, 500))

  const third = come()
  await until(() => third.words.some((w) => w.state === 'on'), 'it starts again for the next one', 60)
  third.socket.close()
  await until(() => log.split('SAVED').length === 3, 'and ends again')
  check(!log.includes('ERROR'), 'no error')
} finally {
  server.kill()
  await new Promise((next) => server.on('exit', next))
  rmSync(work, { recursive: true, force: true })
}
if (bad) console.log(log)
console.log(bad ? `FAILED stream: ${bad}` : 'STREAM OK')
process.exit(bad ? 1 : 0)
