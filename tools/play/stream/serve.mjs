// Plays a Godot place on this computer and shows it in a browser elsewhere: picture, sound, keys, mouse and fingers.
//
//   node tools/play/stream/serve.mjs PROJECT [--port 8010] [--name "Our place"] [--touch "E:Use,F:In and out,Space:Jump"] [--home FOLDER]
//        [--size 1280x720] [--fps 30] [--rate 8] [--share 100] [--idle 60] [--host NAME] [-- ARGUMENTS OF THE GAME]
//
// GODOT names the program, `godot` otherwise. Needs ffmpeg with a hardware encoder. No package to install.
// It listens on this computer alone. To let other machines of yours in, put a private network with https before it, such as
//   tailscale serve --bg --https=8450 http://127.0.0.1:8010
// and say with --host what it is called there. Under any other name nobody gets in.
// Never put it on the open internet: whoever opens the page plays the game on this computer.
//
// The game starts when somebody opens the page and ends `--idle` seconds after the last one left. One plays, the newest. The others watch.
import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdirSync, readFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { createServer as listen } from 'node:net'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const cut = process.argv.indexOf('--')
const args = process.argv.slice(2, cut < 0 ? undefined : cut)
const extra = cut < 0 ? [] : process.argv.slice(cut + 1)
const option = (name, other) => (args.includes('--' + name) ? args[args.indexOf('--' + name) + 1] : other)
const project = args[0] && !args[0].startsWith('--') && resolve(args[0])
if (!project) throw Error('Say which project: serve.mjs PROJECT')
const [width, height] = option('size', '1280x720').split('x').map(Number)
const fps = Number(option('fps', 30))
const rate = Number(option('rate', 8))
// How much of the picture's width and height the 3D scene is drawn at, in hundredths. Scaled up from there.
const share = Number(option('share', 100))
const idle = Number(option('idle', 60))
const home = option('home') && resolve(option('home'))
// Key and the word on its button.
const touch = option('touch', 'E:Use,Space:Jump').split(',').map((row) => [row.slice(0, row.indexOf(':')), row.slice(row.indexOf(':') + 1)])
const hosts = new Set(['127.0.0.1', 'localhost', ...option('host', '').split(',').filter(Boolean)])
const about = { name: option('name', 'Play'), touch, width, height }

if (home) mkdirSync(home, { recursive: true })

const BIG = 2_000_000
const watchers = new Set()
// The game that runs, also while it saves and ends. There is never a second one: both would write the same save.
let game = null
let leaving = null
let closed = false

// ---- Frames of a WebSocket, as far as this needs them.
function frame(kind, data) {
  const head = data.length < 126 ? Buffer.alloc(2) : data.length < 65536 ? Buffer.alloc(4) : Buffer.alloc(10)
  head[0] = 0x80 | kind
  if (data.length < 126) head[1] = data.length
  else if (data.length < 65536) (head[1] = 126), head.writeUInt16BE(data.length, 2)
  else (head[1] = 127), head.writeBigUInt64BE(BigInt(data.length), 2)
  return Buffer.concat([head, data])
}

// The first byte says what it is: 0 how the video is coded, 1 a whole picture, 2 a change to the last one, 3 sound, 4 words.
function send(to, kind, data) {
  if (to.socket.destroyed) return
  if (kind === 1 || kind === 2) {
    // Too far behind: leave pictures out until a whole one comes, instead of showing old ones.
    if (to.socket.writableLength > BIG) to.waiting = true
    if (kind === 1 && to.socket.writableLength < BIG / 4) to.waiting = false
    if (to.waiting) return
  } else if (kind === 3 && to.socket.writableLength > BIG / 4) return
  to.socket.write(frame(2, Buffer.concat([Buffer.of(kind), data])))
}
const all = (kind, data) => watchers.forEach((to) => send(to, kind, data))
// Sound comes as floats and goes on in half the size.
function short(floats) {
  const out = Buffer.alloc(floats.length / 2)
  for (let i = 0; i < floats.length; i += 4) out.writeInt16LE(Math.round(Math.min(1, Math.max(-1, floats.readFloatLE(i))) * 32767), i / 2)
  return out
}
const words = (to, what) => send(to, 4, Buffer.from(JSON.stringify(what)))
const player = () => [...watchers].at(-1)

const KEY = /^[A-Za-z0-9 ]{1,16}$/
const number = (v) => typeof v === 'number' && Number.isFinite(v)
// Only what the host understands goes on to the game, in the form that it expects.
function clean(what) {
  if (!what || typeof what !== 'object') return null
  if (typeof what.key === 'string' && KEY.test(what.key)) return { key: what.key, down: what.down === true }
  if (Array.isArray(what.look) && what.look.length === 3 && what.look.every(number))
    return { look: [...what.look.slice(0, 2).map((v) => Math.min(9, Math.max(-9, v))), what.look[2] & 3] }
  if (number(what.wheel)) return { wheel: Math.sign(what.wheel) }
  if (Array.isArray(what.move) && what.move.length === 2 && what.move.every(number)) return { move: what.move.map((v) => Math.min(9, Math.max(-9, v))) }
  if (what.release === true) return { release: true }
  return null
}

// What the host says: that it is ready, how it goes, whether the mouse is caught, or how much sound follows. Null if it is none of these.
function said(text, about) {
  let what
  try {
    what = JSON.parse(text)
  } catch {}
  if (!what || typeof what !== 'object') return null
  if (what.ready === true) return !about && what.rate >= 8000 && what.rate <= 192000 ? { ready: true, rate: what.rate } : null
  if (!about) return null
  if (typeof what.mouse === 'boolean') return { mouse: what.mouse }
  if (number(what.fps) && number(what.ms) && number(what.dropped)) return { fps: what.fps, ms: what.ms, dropped: what.dropped }
  if (Number.isInteger(what.sound) && what.sound > 0 && what.sound % 8 === 0 && what.sound <= BIG) return { sound: what.sound }
  return null
}

function hear(from, text) {
  let what
  try {
    what = clean(JSON.parse(text))
  } catch {
    return
  }
  if (what && from === player()) game?.tell(what)
}

function join_(socket) {
  const one = { socket, waiting: true }
  const before = player()
  let data = Buffer.alloc(0)
  if (before) words(before, { watching: true })
  game?.tell({ release: true })
  watchers.add(one)
  clearTimeout(leaving)
  socket.setNoDelay(true)
  words(one, game?.about && !game.over ? game.about : { state: 'starting' })
  if (game?.config && !game.over) send(one, 0, game.config)
  const gone = () => {
    const played = one === player()
    if (!watchers.delete(one) || !played) return
    game?.tell({ release: true })
    const next = player()
    if (next) return words(next, { watching: false })
    clearTimeout(leaving)
    leaving = setTimeout(() => game?.stop(), idle * 1000)
  }
  socket.on('close', gone)
  socket.on('error', gone)
  socket.on('data', (more) => {
    data = Buffer.concat([data, more])
    while (data.length >= 6) {
      const kind = data[0] & 15
      const size = data[1] & 127
      // What a page says here is short, whole and masked. Anything else is not our page.
      if (!(data[0] & 128) || !(data[1] & 128) || size > 125) return socket.destroy()
      if (data.length < 6 + size) return
      const body = Buffer.from(data.subarray(6, 6 + size).map((v, i) => v ^ data[2 + (i & 3)]))
      data = data.subarray(6 + size)
      if (kind === 8) return socket.end(frame(8, Buffer.alloc(0)))
      if (kind === 9) socket.write(frame(10, body))
      if (kind === 1) hear(one, body.toString())
    }
  })
  start()
}

// ---- The game and the encoder.
const port = (server) => new Promise((ok) => server.listen(0, '127.0.0.1', () => ok(server.address().port)))

function start() {
  if (game || closed) return
  const run = { about: null, config: null, over: false, tell() {}, stop() {} }
  game = run
  run.gone = begin(run)
    .catch((wrong) => {
      // Not again and again for somebody who is still there.
      console.error(wrong)
      dismiss('The game could not be started')
    })
    .then(() => {
      game = null
      // Somebody came while it was saving.
      if (watchers.size) start()
    })
}
// Whoever is still there has seen it end by itself, and says when to go on.
function dismiss(why) {
  for (const one of [...watchers]) {
    words(one, { state: 'over', why })
    watchers.delete(one)
    one.socket.end(frame(8, Buffer.alloc(0)))
  }
}
const ended = (child) => new Promise((ok) => child.on('error', ok).on('close', ok))

async function begin(run) {
  const relay = listen()
  const pictures = listen()
  const ports = [await port(pictures), await port(relay)]
  // Low delay also writes into the stream that pictures come in order. Without that, a browser keeps five of them back.
  // prettier-ignore
  const encoder = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${width}x${height}`, '-r', String(fps), '-i', 'pipe:0',
    '-c:v', process.platform === 'darwin' ? 'h264_videotoolbox' : 'libx264', ...(process.platform === 'darwin' ? ['-realtime', '1', '-prio_speed', '1', '-flags', '+low_delay'] : ['-preset', 'ultrafast', '-tune', 'zerolatency']),
    '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-bf', '0', '-g', String(fps * 2), '-b:v', rate + 'M', '-maxrate', rate * 1.5 + 'M', '-bufsize', rate / 2 + 'M',
    '-flush_packets', '1', '-flvflags', 'no_duration_filesize', '-f', 'flv', 'pipe:1'], { stdio: ['pipe', 'pipe', 'inherit'] })
  // prettier-ignore
  const godot = spawn(process.env.GODOT || 'godot', ['--path', project, '--audio-driver', 'Dummy', '--script', join(here, 'host.gd'), '--', '--stream-video', ports[0], '--stream-relay', ports[1],
    '--stream-width', width, '--stream-height', height, '--stream-fps', fps, '--stream-share', share, ...extra, '-NSAppSleepDisabled', 'YES'].map(String),
    { stdio: ['ignore', 'inherit', 'inherit'], env: { ...process.env, ...(home && { HOME: home }) } })
  const out = Promise.all([ended(godot), ended(encoder)])
  let film = null
  run.stop = (why) => {
    if (run.over) return
    run.over = true
    run.tell({ quit: true })
    // The game may be waiting for an encoder that takes nothing any more.
    film?.destroy()
    encoder.stdin.destroy()
    // It gets a moment to save.
    const late = [setTimeout(() => godot.kill('SIGKILL'), 8000), setTimeout(() => encoder.kill('SIGKILL'), 2000)]
    out.then(() => late.forEach(clearTimeout))
    relay.close()
    pictures.close()
    dismiss(why)
  }
  godot.on('exit', (code) => run.stop(code ? 'The game stopped by itself' : undefined))
  godot.on('error', () => run.stop('Godot is not where GODOT says'))
  encoder.on('error', () => run.stop('ffmpeg is not installed'))
  encoder.on('exit', () => run.stop('The encoder stopped'))
  encoder.stdin.on('error', () => {})
  pictures.on('connection', (socket) => {
    if (film) return socket.destroy()
    film = socket
    socket.on('error', () => {}).pipe(encoder.stdin)
  })
  let voice = null
  relay.on('connection', (socket) => {
    if (voice) return socket.destroy()
    voice = socket
    let data = Buffer.alloc(0)
    socket.setNoDelay(true)
    run.tell = (what) => socket.destroyed || socket.write(JSON.stringify(what) + '\n')
    socket.on('error', () => {})
    socket.on('close', () => run.stop('The game stopped by itself'))
    socket.on('data', (more) => {
      if (run.over) return
      data = Buffer.concat([data, more])
      for (;;) {
        const end = data.indexOf(10)
        if (end < 0 && data.length < 4096) return
        const what = end < 0 ? null : said(data.subarray(0, end).toString(), run.about)
        if (!what) {
          run.stop('The game says what nobody understands')
          // Without this line the host saves and ends by itself.
          return socket.destroy()
        }
        const size = what.sound ?? 0
        if (data.length < end + 1 + size) return
        if (size) all(3, short(data.subarray(end + 1, end + 1 + size)))
        else {
          if (what.ready) run.about = { state: 'on', rate: what.rate, mouse: false }
          if ('mouse' in what) run.about.mouse = what.mouse
          if (what.fps) console.log(`${what.fps.toFixed(1)} frames a second, ${what.ms.toFixed(1)} ms each, ${what.dropped} left out`)
          all(4, Buffer.from(JSON.stringify(what.ready ? run.about : what)))
        }
        data = data.subarray(end + 1 + size)
      }
    })
  })
  // FLV says in front of each piece how long it is, so a picture can go on as soon as it is there.
  let flv = Buffer.alloc(0)
  let begun = false
  encoder.stdout.on('data', (more) => {
    if (run.over) return
    flv = Buffer.concat([flv, more])
    if (!begun) {
      if (flv.length < 13) return
      flv = flv.subarray(13)
      begun = true
    }
    while (flv.length >= 11) {
      const size = flv.readUIntBE(1, 3)
      if (flv.length < 15 + size) return
      const [type, body] = [flv[0] & 31, flv.subarray(11, 11 + size)]
      flv = flv.subarray(15 + size)
      if (type !== 9 || size < 5) continue
      if (body[1] === 0) {
        run.config = Buffer.from(body.subarray(5))
        all(0, run.config)
      } else if (body[1] === 1) all(body[0] >> 4 === 1 ? 1 : 2, body.subarray(5))
    }
  })
  await out
  run.stop()
}

const page = createServer((ask, answer) => {
  const plain = { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'x-frame-options': 'DENY' }
  if (ask.url === '/' || ask.url.startsWith('/?')) {
    answer.writeHead(200, { ...plain, 'content-type': 'text/html; charset=utf-8' })
    answer.end(readFileSync(join(here, 'page.html'), 'utf8').replace('/*ABOUT*/', () => JSON.stringify(about).replaceAll('<', '\\u003c')))
  } else answer.writeHead(ask.url === '/favicon.ico' ? 204 : 404, plain).end()
})
page.on('upgrade', (ask, socket) => {
  // A page of somebody else's, open in the same browser, must not play, not even one whose name was made to point here.
  let from = {}
  try {
    from = new URL(ask.headers.origin)
  } catch {}
  if (from.host !== ask.headers.host || !hosts.has(from.hostname) || !ask.headers['sec-websocket-key']) return socket.end('HTTP/1.1 403 Forbidden\r\n\r\n')
  const key = createHash('sha1').update(ask.headers['sec-websocket-key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64')
  if (closed) return socket.destroy()
  socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${key}\r\n\r\n`)
  join_(socket)
})
page.listen(Number(option('port', 8010)), '127.0.0.1', () => console.log('http://127.0.0.1:' + page.address().port))
for (const signal of ['SIGINT', 'SIGTERM'])
  process.on(signal, async () => {
    closed = true
    page.close()
    game?.stop()
    await game?.gone
    process.exit()
  })
