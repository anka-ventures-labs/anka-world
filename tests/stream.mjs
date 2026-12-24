// tools/play/stream: the real server and the real host, headless, with a place of ten lines and an encoder that only counts pictures.
import { execFileSync, spawn } from 'node:child_process'
import { chmodSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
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
put('place/project.godot', 'config_version=5\n[application]\nconfig/name="Stream"\nrun/main_scene="res://main.tscn"\n[audio]\ndriver/mix_rate=48000\n')
put('place/main.tscn', '[gd_scene format=3]\n[ext_resource type="Script" path="res://main.gd" id="1"]\n[node name="Main" type="Node3D"]\nscript = ExtResource("1")\n')
put('place/main.gd', `extends Node3D
var held := false
func _ready():
	print("STARTED")
	print("VIEW ", get_viewport().render_target_update_mode == SubViewport.UPDATE_ONCE)
func _process(_dt):
	if Input.is_physical_key_pressed(KEY_F9): get_tree().quit()
	if Input.is_physical_key_pressed(KEY_W) != held:
		held = not held
		print("HELD ", held)
func _unhandled_input(event):
	if event is InputEventKey: print("KEY ", event.keycode == KEY_W, " ", event.pressed)
	if event is InputEventMouseMotion: print("LOOK ", event.relative.round(), " ", event.button_mask)
	if event is InputEventMouseButton: print("BUTTON ", event.button_index, " ", event.pressed)
func _notification(what):
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		OS.delay_msec(700)
		print("SAVED ", OS.get_cmdline_user_args().has("--mine"))
`)
// Speaks as ffmpeg does: a header, how it is coded, then a whole picture for every tenth.
put('bin/ffmpeg.mjs', `const tag = (...body) => { const b = Buffer.from(body), head = Buffer.alloc(11), end = Buffer.alloc(4); head[0] = 9; head.writeUIntBE(b.length, 1, 3); end.writeUInt32BE(11 + b.length); return Buffer.concat([head, b, end]) }
const args = process.argv, [w, h] = args[args.indexOf('-s') + 1].split('x').map(Number)
process.stdout.write(Buffer.from('464c5601010000000900000000', 'hex'))
process.stdout.write(tag(0x17, 0, 0, 0, 0, 1, 77, 0, 31))
let had = 0, n = 0
if (process.env.STALL) process.stdin.pause(), setInterval(() => {}, 1000)
else process.stdin.on('data', (d) => { for (had += d.length; had >= w * h * 4; had -= w * h * 4) process.stdout.write(tag(n++ % 10 ? 0x27 : 0x17, 1, 0, 0, 0, 42)) })
`)
const script = (name, text) => chmodSync(put('bin/' + name, '#!/bin/sh\n' + text + '\n'), 0o755)
script('ffmpeg', `exec "${process.execPath}" "${join(work, 'bin/ffmpeg.mjs')}" "$@"`)
// By its full path: this script is called godot too, and would find itself first.
const godot = execFileSync('sh', ['-c', 'command -v "$1" || echo', 'sh', process.env.GODOT || 'godot'], { encoding: 'utf8' }).trim()
if (!godot) throw Error('No Godot. Say GODOT=... where it is')
script('godot', `exec "${godot}" --headless --no-header "$@"`)

let log = ''
let port = 0
// A server of its own for each part. Everything it and its game print goes into `log`.
async function serve(place, env, ...more) {
  log = ''
  port = await new Promise((ok) => {
    const one = createServer().listen(0, '127.0.0.1', () => {
      const { port } = one.address()
      one.close(() => ok(port))
    })
  })
  // prettier-ignore
  const server = spawn(process.execPath, [join(engine, 'tools/play/stream/serve.mjs'), place, '--port', port, '--name', 'A <place>', '--touch', 'E:Use', '--size', '64x36',
    '--home', join(work, 'home'), '--idle', '1', ...more].map(String), { env: { ...process.env, ...env, PATH: join(work, 'bin') + ':' + process.env.PATH, GODOT: join(work, 'bin/godot') } })
  for (const from of [server.stdout, server.stderr]) from.on('data', (data) => (log += data))
  server.over = new Promise((ok) => server.on('close', ok))
  servers.push(server)
  await until(() => log.includes('http://'), 'it starts')
  return server
}
const servers = []
const wait = (seconds) => new Promise((next) => setTimeout(next, seconds * 1000))
const times = (words) => log.split(words).length - 1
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
const on = (one) => until(() => one.words.some((w) => w.state === 'on'), 'the game says it is on', 60)
const clean = (words) => check(!/ERROR|WARNING/.test(log), words + ': no error')
try {
  let server = await serve(join(work, 'place'), {}, '--', '--mine')
  const [code, page] = await get({})
  check(code === 200 && page.includes('"name":"A \\u003cplace>"') && page.includes('[["E","Use"]]'), 'the page knows the place')
  check((await get({}, '/serve.mjs'))[0] === 404, 'nothing else is served')
  const knock = (host, origin) => get({ connection: 'Upgrade', upgrade: 'websocket', 'sec-websocket-key': 'x', host, ...(origin && { origin }) }, '/play')
  check((await knock(`127.0.0.1:${port}`, 'http://elsewhere.example'))[0] === 403, "another site's page stays out")
  check((await knock('elsewhere.example', 'http://elsewhere.example'))[0] === 403, 'and one whose name points here')
  check((await knock(`127.0.0.1:${port}`))[0] === 403, 'and one that does not say what it is')
  check(!log.includes('STARTED'), 'the game waits for somebody')

  const first = come()
  await on(first)
  check(log.includes('VIEW true'), 'the place is drawn once for each picture, and not again by the engine')
  check(first.words.at(-1).rate === 48000, 'the page hears how many samples a second there are')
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
  first.say({ move: [-0.5, 0.25] })
  await until(() => log.includes('LOOK (-32.0, 9.0) 1'), 'a caught mouse turns it without a place of its own')
  for (const junk of ['{', 'null', '[]', '{"key":7}', '{"key":"W\\n{}"}', '{"look":[1,2]}', '{"look":[1,"a",0]}', '{"move":[1]}', '{"quit":true}']) first.say(junk)

  const second = come()
  await until(() => second.got.some((g) => g[0] === 1), 'somebody who comes later gets a whole picture')
  check(second.got.filter((g) => g[0] < 3).slice(0, 2).map((g) => g[0]).join() === '0,1', 'and nothing before it')
  await until(() => first.words.some((w) => w.watching === true), 'the first one is told')
  await until(() => log.includes('HELD false'), 'nothing stays pressed when the player changes')
  first.say({ key: 'W', down: true })
  second.say({ key: 'Q', down: true })
  await until(() => log.includes('KEY false true'), 'the newest plays')
  await wait(0.3)
  check(times('HELD true') === 1, 'the other one only watches')
  second.socket.close()
  await until(() => first.words.some((w) => w.watching === false), 'and plays again when alone')
  first.say({ key: 'W', down: true })
  await until(() => times('HELD true') === 2, 'with keys that work')
  const third = come()
  await until(() => times('HELD false') === 2, 'a third takes over')
  third.say({ key: 'W', down: true })
  await until(() => times('HELD true') === 3, 'and plays')
  first.socket.close()
  await wait(0.3)
  check(times('HELD false') === 2, 'somebody who only watched may leave without a word')

  // Everybody leaves, and one comes back while the game saves.
  third.socket.close()
  await wait(1.2)
  check(times('STARTED') === 1 && times('SAVED') === 0, 'it is saving')
  const back = come()
  await until(() => times('STARTED') === 2, 'it starts again for the one who came back', 30)
  check(times('SAVED true') === 1 && log.indexOf('SAVED') < log.lastIndexOf('STARTED'), 'and only once the last one had saved. It had its own arguments')
  await on(back)
  await until(() => back.got.some((g) => g[0] === 1), 'with pictures')
  back.say({ key: 'F9', down: true })
  await until(() => back.words.some((w) => w.state === 'over'), 'a game that ends by itself says so')
  await wait(0.5)
  check(times('STARTED') === 2, 'and waits to be asked')
  const last = come()
  await on(last)
  server.kill()
  await server.over
  check(times('SAVED') === 2, 'the game may save when the server is told to end')
  clean('all this')

  server = await serve(join(work, 'place'), { STALL: 1 })
  const stuck = come()
  await on(stuck)
  await wait(1)
  stuck.socket.close()
  await until(() => log.includes('SAVED'), 'the game may save when the encoder takes nothing any more', 6)
  server.kill()
  await server.over

  // A host that has lost its mind ends its game, not the server, and is not started again and again.
  for (const words of ['5', '{"mouse":true}', '{"ready":true,"rate":"a"}', '{"ready":true,"rate":48000}\n{"fps":"a","ms":1,"dropped":0}', '{"ready":true,"rate":48000}\n{"sound":7}', 'x'.repeat(5000)]) {
    put('bin/mad.mjs', `import { connect } from 'node:net'
const port = (name) => Number(process.argv[process.argv.indexOf(name) + 1])
console.log('STARTED')
connect(port('--stream-video'), '127.0.0.1').on('error', () => {})
connect(port('--stream-relay'), '127.0.0.1').on('close', () => process.exit()).on('error', () => {}).write(${JSON.stringify(words + (words[0] === 'x' ? '' : '\n'))})`)
    script('godot', `exec "${process.execPath}" "${join(work, 'bin/mad.mjs')}" "$@"`)
    if (words === '5') server = await serve(join(work, 'place'))
    log = ''
    const one = come()
    await until(() => one.words.some((w) => w.state === 'over'), 'it is over after ' + words.slice(0, 60), 5)
    await wait(0.2)
    check(times('STARTED') === 1 && server.exitCode === null, 'once, and the server lives')
  }
  script('godot', `exec "${godot}" --headless --no-header "$@"`)

  // What every new place begins as. It walks, and keeps where it stood.
  cpSync(join(engine, 'starter/place/game'), join(work, 'starter'), { recursive: true })
  const its = join(work, 'starter/main.gd')
  const leaves = 'func _exit_tree() -> void: '
  if (readFileSync(its, 'utf8').split(leaves).length != 2) throw Error('The starter no longer leaves in one line, which this test adds to')
  writeFileSync(its, readFileSync(its, 'utf8').replace(leaves, leaves + 'print("AT ", walker.body.z, " HOUR ", clock.hour); '))
  mkdirSync(join(work, 'starter/addons'), { recursive: true })
  symlinkSync(join(engine, 'addons/anka_world'), join(work, 'starter/addons/anka_world'))
  await new Promise((ok) => spawn(join(work, 'bin/godot'), ['--import', '--path', join(work, 'starter')]).on('close', ok))
  await serve(join(work, 'starter'))
  const walker = come()
  await on(walker)
  walker.say({ key: 'W', down: true })
  await wait(2)
  walker.socket.close()
  await until(() => log.includes('AT '), 'the starter ends')
  const [, at, hour] = /AT (\S+) HOUR (\S+)/.exec(log) ?? []
  check(at < 5 && hour > 9, `it walked from 6 m, and its clock went on from 9: ${at} ${hour}`)
  clean('the starter')
} finally {
  servers.forEach((s) => s.kill())
  await Promise.all(servers.map((s) => s.over))
  rmSync(work, { recursive: true, force: true })
}
if (bad) console.log(log)
console.log(bad ? `FAILED stream: ${bad}` : 'STREAM OK')
process.exit(bad ? 1 : 0)
