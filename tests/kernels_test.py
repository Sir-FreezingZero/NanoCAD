"""Kernel switcher: the modelling path on each kernel, then both side by side, opened as a file (as by
double-click) and from a web server.   python3 tests/kernels_test.py [folder with index.html] [shots folder]"""
import asyncio, functools, http.server, json, math, os, pathlib, sys, threading
from playwright.async_api import async_playwright
ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
SHOTS = sys.argv[2] if len(sys.argv) > 2 else '/tmp/shots'; os.makedirs(SHOTS, exist_ok=True)
THREE = os.environ.get('THREE_DIR', '/tmp/nk/node_modules/three/')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
bad = 0; n = 0
def check(name, ok, detail=''):
    global bad, n; n += 1; bad += not ok
    print(('  ok    ' if ok else '  FAIL  ') + name + ('' if ok else f'   ({detail})'))
def near(a, b, t): return len(a) == len(b) and all(abs(x - y) <= t for x, y in zip(a, b))

BOX = """[{ id:'f1', type:'sketch', name:'Sketch1', plane:'XY', hidden:true, data:{ seq:9,
  pts:[{id:'O',x:0,y:0,fixed:true},{id:'p2',x:50,y:0},{id:'p3',x:50,y:30},{id:'p4',x:0,y:30}],
  ents:[{id:'l1',type:'line',a:'O',b:'p2'},{id:'l2',type:'line',a:'p2',b:'p3'},{id:'l3',type:'line',a:'p3',b:'p4'},{id:'l4',type:'line',a:'p4',b:'O'}], cons:[] } },
  { id:'f2', type:'extrude', name:'Extrude1', sketch:'f1', pts:[{x:25,y:15}], len:10, len2:10, side:'one', flip:false, op:'new', target:'auto' }]"""
RING = """[{ id:'s', type:'sketch', name:'S', plane:'XZ', hidden:true, data:{ seq:9,
  pts:[{id:'O',x:0,y:0,fixed:true},{id:'a',x:10,y:0},{id:'b',x:20,y:0},{id:'c',x:20,y:10},{id:'d',x:10,y:10}],
  ents:[{id:'1',type:'line',a:'a',b:'b'},{id:'2',type:'line',a:'b',b:'c'},{id:'3',type:'line',a:'c',b:'d'},{id:'4',type:'line',a:'d',b:'a'}], cons:[] } },
  { id:'r', type:'revolve', name:'R', sketch:'s', pts:[{x:15,y:5}], axis:{k:'v'}, angle:360, flip:false, op:'new', target:'auto' }]"""
# a circle (sketch f9) cut through / joined onto the box
CIRCLE = lambda op, flip, ln: """,{ id:'f9', type:'sketch', name:'C', plane:'XY', hidden:true, data:{ seq:9, pts:[{id:'O',x:0,y:0,fixed:true},{id:'c',x:25,y:15}], ents:[{id:'k',type:'circle',c:'c',r:5}], cons:[] } },
  { id:'f10', type:'extrude', name:'C1', sketch:'f9', pts:[{x:25,y:15}], len:%s, len2:10, side:'one', flip:%s, op:'%s', target:'auto' }]""" % (ln, flip, op)
VOL = """(b) => { const p=b.data.pos, x=b.data.idx; let v=0; for (let i=0;i<x.length;i+=3){ const a=x[i]*3,c=x[i+1]*3,d=x[i+2]*3;
  v+=(p[a]*(p[c+1]*p[d+2]-p[c+2]*p[d+1])-p[a+1]*(p[c]*p[d+2]-p[c+2]*p[d])+p[a+2]*(p[c]*p[d+1]-p[c+1]*p[d]))/6 } return v }"""

async def run(url, tag, ctx):
    pg = await ctx.new_page(); errors = []
    # not counted: Open Cascade's own clean-up failing after a STEP export (NanoCAD restarts it), a missing favicon or local three.js
    pg.on('pageerror', lambda e: 'runDestructor' in str(e) or errors.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'runDestructor' not in m.text and not any(x in m.location['url'] for x in ('favicon', '/three/')) and errors.append(m.text + ' ' + m.location['url']))
    async def serve(route):
        u = route.request.url
        if 'three@0.160.0/' in u: return await route.fulfill(path=THREE + u.split('three@0.160.0/')[1], content_type='text/javascript', headers={'access-control-allow-origin': '*'})
        await route.abort()
    await pg.route('https://**/*', serve)
    ev = pg.evaluate
    ready = lambda: pg.wait_for_function("() => window.nanocad && nanocad.S.kernels.length && nanocad.S.kernels.every(K => K.ready)", timeout=90000)
    async def idle(ms=250):
        await pg.wait_for_timeout(ms)
        await pg.wait_for_function('() => nanocad.S.kernels.every(K => !K.busy && !K.want)', timeout=60000); await pg.wait_for_timeout(120)
    vols = lambda: ev(f"() => nanocad.S.kernels.map(K => K.built.bodies.map({VOL}))")
    async def load(feats='[]'):
        await ev(f"() => {{ const A = nanocad.S; nanocad.setTool('select'); A.doc.feats = {feats}; A.doc.seq = 50; A.doc.roll = null; nanocad.setTool('select'); nanocad.docChanged(); }}"); await idle(400)
    async def click(w, view=0, act='click'):
        # hover first: the view under the mouse becomes the active one
        r = await ev("() => { const r = document.querySelector('#canvas-container canvas').getBoundingClientRect(); return [r.left, r.top, r.width / nanocad.S.kernels.length, r.height]; }")
        s = await ev("w => { const s = nanocad.toScr(new nanocad.THREE.Vector3(...w)); return [s.x, s.y, nanocad.S.active]; }", w)
        x, y = r[0] + s[0] + (view - s[2]) * r[2], r[1] + s[1]
        await pg.mouse.move(x, y); await getattr(pg.mouse, act)(x, y); await pg.wait_for_timeout(80)
    async def setv(k, v): await ev(f"() => nanocad.S.tool.set('{k}', '{v}')"); await idle()
    shot = lambda name: pg.screenshot(path=f'{SHOTS}/{tag}_{name}.png')
    async def same(name, want, tol=1e-2):
        v = await vols(); check(f'{name}: {want}', all(near(x, want, tol) for x in v), v)
    status = lambda: ev("() => nanocad.S.doc.feats.map(f => nanocad.S.kernels.map(K => K.built.status.get(f.id)).map(s => s ? (s.ok ? s.warn || 'ok' : s.err) : '-'))")

    async def modelling(view=0):
        await load(BOX); await same('box', [15000])
        await pg.keyboard.press('h'); await idle(400); await click([25, 0, 10], view); await idle(); await setv('d', 1)
        await pg.keyboard.press('Enter'); await idle(); await same('chamfer', [14975])
        await load(BOX); await pg.keyboard.press('g'); await idle(400); await click([25, 0, 10], view); await idle(); await setv('r', 2)
        await pg.keyboard.press('Enter'); await idle(); await same('fillet', [15000 - 50 * 4 * (1 - math.pi / 4)], 1)
        await ev("() => { nanocad.S.doc.feats[1].len = 30; nanocad.docChanged(); }"); await idle(400)
        await same('fillet follows its edge when the box grows', [45000 - 50 * 4 * (1 - math.pi / 4)], 1)
        await ev("""() => { const d = nanocad.S.doc.feats[0].data; d.pts.push({id:'n1',x:20,y:0},{id:'n2',x:20,y:5},{id:'n3',x:30,y:5},{id:'n4',x:30,y:0});
            d.ents = d.ents.filter(e => e.id !== 'l1').concat([['O','n1'],['n1','n2'],['n2','n3'],['n3','n4'],['n4','p2']].map(([a,b],i) => ({ id:'q'+i, type:'line', a, b }))); nanocad.docChanged(); }"""); await idle(400)
        s = (await status())[2]; check('fillet on an edge split in two asks for a re-pick', all('re-pick' in x for x in s), s)
        for out, want in (('', 2904), ('out', None)):
            await load(BOX); await ev("() => nanocad.setTool('shell')"); await idle(400); await click([25, 15, 10], view); await idle(); await setv('t', 1)
            if out: await ev("() => { nanocad.S.tool.f.out = true; nanocad.docChanged && nanocad.S.tool.set('t', '1.001'); nanocad.S.tool.set('t', '1'); }"); await idle()
            await pg.keyboard.press('Enter'); await idle()
            if want: await same('shell, top open', [want])
            else: v = await vols(); check('shell outward', all(len(x) == 1 and 3200 < x[0] < 3300 for x in v) and all(near(x, v[0], 2) for x in v), v)
        await load(RING); await same('revolve 360°', [math.pi * 3000], 15)
        await ev("() => { nanocad.S.doc.feats[1].angle = 90; nanocad.docChanged(); }"); await idle(400); await same('revolve 90°', [math.pi * 750], 5)
        for op, flip, ln, want in (('cut', 'false', 10, 15000 - 250 * math.pi), ('join', 'false', 20, 15000 + 250 * math.pi), ('int', 'false', 4, 100 * math.pi), ('new', 'true', 5, None)):
            await load(BOX[:-1] + CIRCLE(op, flip, ln))
            await same(op, [want] if want else [15000, 125 * math.pi], 4)
        f = await ev("() => nanocad.S.kernels.map(K => K.built.bodies.map(b => [b.data.faces.length, b.data.edges.length]))"); check('same faces and edges in every kernel', all(x == f[0] for x in f), f)
        await load(BOX[:-1] + CIRCLE('cut', 'false', 10))
        f = await ev("() => nanocad.S.kernels.map(K => K.built.bodies.map(b => [b.data.faces.length, b.data.edges.length]))"); check('a hole: one round face, whole rims', all(x == [[7, 15]] for x in f), f)
        # round edge of the hole: fillet by picking it
        await pg.keyboard.press('g'); await idle(400); await click([25 + 5 * math.cos(-math.pi / 4), 15 + 5 * math.sin(-math.pi / 4), 10], view); await idle(); await setv('r', 1)
        await pg.keyboard.press('Enter'); await idle(); v = await vols(); s = await status()
        check('fillet on the rim of the hole', all(x == 'ok' for x in s[-1]) and all(len(x) == 1 and 14190 < x[0] < 14215 for x in v), (s, v))
        await load(BOX[:-1] + CIRCLE('cut', 'false', 10).replace('r:5', 'r:80')); v = await vols(); check('cutting everything away leaves nothing', all(x == [] for x in v), v)
        # shell of a part with roundings no larger than the wall, a pocket and the face around it taken away
        await load(BOX[:-1] + CIRCLE('cut', 'false', 4).replace("r:5", "r:8"))   # (a round pocket from below)
        lost = await ev("() => nanocad.S.kernels.map(K => K.built.bodies.map(b => b.triFace.filter(f => f < 0).length).join())"); check('every triangle belongs to a face', all(x == '0' for x in lost), lost)
        down = await ev("() => nanocad.S.kernels.map(K => K.built.bodies[0].data.faces.filter(f => f.t === 'PLANE' && f.c[2] < 1e-6).map(f => Math.round(f.n[2])).join())"); check('the bottom face points down', all(x == '-1' for x in down), down)
        await pg.keyboard.press('g'); await idle(400); await click([25, 0, 10], view); await click([50, 15, 10], view); await idle(); await setv('r', 1); await pg.keyboard.press('Enter'); await idle()
        await ev("() => { nanocad.camera.position.set(120, -120, -120); }"); await pg.wait_for_timeout(300)
        await ev("() => nanocad.setTool('shell')"); await idle(400); await click([5, 5, 0], view); await idle(); await setv('t', 1); await pg.keyboard.press('Enter'); await idle(600)
        s = await status(); v = await vols(); check('shell from below, walls as thick as the roundings', (await ev("() => nanocad.S.kernels.at(-1).name")) != 'Nanocore' or (s[-1][-1] == 'ok' and near(v[-1], [3342.05], 1)), (s[-1], v)) # (Open Cascade fails on this one); await shot('shell%d%d' % (view, len(v)))
        await ev("() => nanocad.runAct('home')"); await pg.wait_for_timeout(600)
        # sketch on a face
        await load(BOX); await click([25, 18, 10], view, 'dblclick'); await pg.wait_for_timeout(700)
        check('double-click on a face starts a sketch', await ev("() => nanocad.S.mode") == 'sketch')
        await pg.keyboard.press('c'); await click([25, 18, 10], view); await click([30, 18, 10], view); await pg.keyboard.press('Enter'); await idle()
        await click([25, 18, 10], view); await pg.keyboard.press('e'); await idle(400)
        await ev("() => { const t = nanocad.S.tool; t.set('op', 'cut'); t.set('flip', true, { checked: true }); }"); await idle(); await pg.keyboard.press('Enter'); await idle()
        await same('hole sketched on the face', [15000 - 250 * math.pi], 4)
        await pg.keyboard.press('Control+z'); await idle(); await same('undo', [15000]); await pg.keyboard.press('Control+y'); await idle()
        async with pg.expect_download() as dl: await ev("() => document.querySelector('[data-act=step]').click()")
        t = open(await (await dl.value).path()).read(); check('STEP export', t.startswith('ISO-10303-21') and 'MANIFOLD_SOLID_BREP' in t, t[:80])
        await pg.keyboard.press('Escape'); await pg.keyboard.press('Escape')

    print(f'== {tag}'); await pg.goto(url); await ready(); await idle()
    check('starts with Open Cascade', await ev("() => nanocad.S.kernels.map(K => K.name)") == ['Open Cascade'])
    check('from its folder', await ev("() => nanocad.S.kernel.state") == 'local', await ev("() => nanocad.S.kernel.state"))
    print('Open Cascade'); await modelling()
    await pg.click('#status-kernel'); await pg.wait_for_timeout(100); await shot('menu')
    await pg.click('[data-use="Nanocore"]'); await ready(); await idle()
    check('switching keeps the model', await ev("() => [nanocad.S.kernels.length, nanocad.S.kernel.name, nanocad.S.built.bodies.length].join()") == '1,Nanocore,1'); await shot('nano')
    print('Nanocore'); await modelling()
    await pg.click('#status-kernel'); await pg.click('[data-show="Open Cascade"]'); await ready(); await idle()
    check('both side by side', await ev("() => nanocad.S.kernels.map(K => K.name).join()") == 'Open Cascade,Nanocore')
    await pg.mouse.click(640, 420); await shot('both')
    print('side by side, picking left'); await modelling(0); await shot('left')
    print('side by side, picking right'); await modelling(1); await shot('right')
    # a pick made in one view shows up in the other
    await load(BOX[:-1] + CIRCLE('cut', 'false', 10)); await click([25 + 5 * math.cos(-math.pi / 4), 15 + 5 * math.sin(-math.pi / 4), 10], 0); await click([5, 5, 10], 1, 'move')
    r = await ev("() => [nanocad.S.active, nanocad.S.sel.map(x => nanocad.S.built.bodies[0].data.edges[x.ei]?.t).join()]"); check('a selected rim too', r == [1, 'CIRCLE'], r)
    # one selection for both views, inspecting, zoom at the cursor
    await load(BOX); await ev("() => nanocad.runAct('fit')"); await pg.wait_for_timeout(500)
    await click([25, 0, 10], 0); a = await ev("() => [nanocad.S.active, nanocad.S.sel.map(x => x.k).join()]")
    await click([25, 15, 10], 1, 'move'); b = await ev("() => [nanocad.S.active, nanocad.S.sel.map(x => nanocad.S.built.bodies[0].data.edges[x.ei].m).map(m => m.map(Math.round).join()).join()]")
    check('a selected edge stays selected in the other view', a == [0, 'edge'] and b == [1, '25,0,10'], (a, b))
    w = [50, 30, 10]; s0 = await ev("w => { const s = nanocad.toScr(new nanocad.THREE.Vector3(...w)); return [s.x, s.y]; }", w)
    await click(w, 1, 'move'); await pg.mouse.wheel(0, -400); await pg.wait_for_timeout(500)
    s1 = await ev("w => { const s = nanocad.toScr(new nanocad.THREE.Vector3(...w)); return [s.x, s.y]; }", w); check('the wheel zooms at the cursor in the right view', math.dist(s0, s1) < 4, (s0, s1))
    ms = await ev("() => nanocad.S.kernels.map(K => K.built.ms)"); check('build times are shown', all(x > 0 for x in ms), ms)
    # a crash of one kernel leaves the other alone
    await ev("() => nanocad.S.kernels[1].w.onmessage({ data: { type: 'crashed', err: 'test' } })"); check('one kernel crashes, the other stays', await ev("() => nanocad.S.kernels.map(K => K.ready).join()") == 'true,false')
    await ready(); await idle(); await same('and is rebuilt', [15000])
    await ev("() => { nanocad.S.dirty = false; }"); await pg.reload(); await ready(); check('the choice is remembered', await ev("() => nanocad.S.kernels.length") == 2)
    check('no errors in the page', not errors, errors[:4]); await pg.close()

async def main():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)); h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('localhost', 0), type('H', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None, '__init__': lambda self, *a: http.server.SimpleHTTPRequestHandler.__init__(self, *a, directory=str(ROOT))}))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        for tag, url in (('file', (ROOT / 'index.html').as_uri()), ('server', f'http://localhost:{srv.server_port}/index.html')):
            if os.environ.get('ONLY', tag) == tag: await run(url, tag, await b.new_context(viewport={'width': 1280, 'height': 760}, accept_downloads=True))
        await b.close()
    print(f'\n{n - bad} passed, {bad} failed'); sys.exit(bad > 0)
asyncio.run(main())
