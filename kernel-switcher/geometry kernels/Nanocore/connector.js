// Connects the Nanocore geometry kernel to NanoCAD. NanoCAD runs this function in the kernel's worker;
// what it must return is described at the top of the kernel worker in NanoCAD.html.
// Shapes are numbers and never change, so there is nothing to copy or free: tidy() drops what is no longer used.
nanocadKernel('Nanocore', {
    connect: async files => {
        const { init } = await import(
            URL.createObjectURL(new Blob([files['nano.js']], { type: 'text/javascript' }))
        );
        const k = await init(files['nano.wasm']);

        // names NanoCAD stores in its files for kinds of curves and surfaces (Open Cascade's)
        const CURVES = { line: 'LINE', circle: 'CIRCLE', ellipse: 'ELLIPSE', spline: 'BSPLINE_CURVE' };
        const SURFACES = {
            plane: 'PLANE',
            cylinder: 'CYLINDRE',
            cone: 'CONE',
            sphere: 'SPHERE',
            torus: 'TORUS',
            spline: 'BSPLINE_SURFACE',
            extrusion: 'EXTRUSION_SURFACE',
            revolution: 'REVOLUTION_SURFACE',
            offset: 'OFFSET_SURFACE'
        };

        // closed wire from line / arc segments; neighbours share their vertex
        const wire = segs => {
            const v = segs.map(s => k.vertex(s.p));
            return k.wire(
                segs.map((s, i) => {
                    const next = v[(i + 1) % segs.length];
                    return s.t === 'l' ? k.lineEdge(v[i], next) : k.arc3(v[i], s.m, next);
                })
            );
        };
        // solid from profiles (each a face with its holes), fused
        const fromRegions = (regs, make) =>
            regs.map(r => make(k.planarFace([r.outer, ...r.holes].map(wire)))).reduce((a, b) => fuse(a, b));
        // as Open Cascade is set up in NanoCAD: faces and edges that continue each other become one
        const isEmpty = s => k.explore(s, 'face').length === 0;
        const merged = s => (isEmpty(s) ? s : k.unify(s));
        const fuse = (a, b) => merged(k.fuse(a, b));

        const pointAt = (e, t) => {
            const { curve, range } = k.edgeInfo(e);
            return [...k.curveEval(curve, range[0] + (range[1] - range[0]) * t).point];
        };
        const edges = shape =>
            k
                .explore(shape, 'edge')
                .filter(e => k.edgeInfo(e).type) // not the tip of a cone
                .map(e => ({
                    a: pointAt(e, 0),
                    b: pointAt(e, 1),
                    m: pointAt(e, 0.5),
                    t: CURVES[k.edgeInfo(e).type],
                    e
                }));
        const faces = shape =>
            k.explore(shape, 'face').map(f => {
                const [u0, u1, v0, v1] = k.faceDomain(f).uv;
                const n = k.surfaceEval(k.faceSurface(f), (u0 + u1) / 2, (v0 + v1) / 2).normal;
                return {
                    c: [...k.massProperties(f).areaCenter],
                    n: [...n].map(x => (k.isReversed(f) ? -x : x)),
                    t: SURFACES[k.faceType(f)],
                    f
                };
            });
        // a body can be several solids: change those that hold the picked edges / faces, keep the rest
        const perSolid = (shape, kind, picked, change) => {
            const solids = k.explore(shape, 'solid').map(s => {
                const own = new Set(k.explore(s, kind).map(k.tag, k)),
                    mine = picked.filter(p => own.has(k.tag(p)));
                return mine.length ? change(s, mine) : s;
            });
            return solids.length === 1 ? solids[0] : k.compound(solids);
        };

        let limit = 128e6; // bytes in use before old shapes are dropped
        return {
            version: k.version,
            extrude: (regs, v) => fromRegions(regs, face => k.extrude(face, v)),
            revolve: (regs, o, d, angle) =>
                fromRegions(regs, face => k.revolve(face, o, d, (angle * Math.PI) / 180)),
            fuse,
            cut: (a, b) => merged(k.cut(a, b)),
            common: (a, b) => merged(k.common(a, b)),
            fillet: (shape, es, r) =>
                perSolid(shape, 'edge', es.map(e => e.e), (s, mine) => k.fillet(s, mine, r)),
            chamfer: (shape, es, d) =>
                perSolid(shape, 'edge', es.map(e => e.e), (s, mine) => k.chamfer(s, mine, d)),
            shell: (shape, fs, t) =>
                perSolid(shape, 'face', fs.map(f => f.f), (s, mine) => k.hollow(s, mine, t)),
            edges,
            faces,
            isEmpty,
            bounds(shape) {
                const b = k.boundingBox(shape);
                return [[...b.min], [...b.max]];
            },
            mesh(shape, tol) {
                const m = k.tessellate(shape, { deflection: tol, angle: 0.25 });
                const index = new Map(k.explore(shape, 'face').map((f, i) => [f, i]));
                return {
                    pos: m.positions,
                    nor: m.normals,
                    idx: m.indices,
                    groups: m.faces.map(g => ({ s: g.start * 3, c: g.count * 3, f: index.get(g.face) ?? -1 }))
                };
            },
            edgePoint: (e, t) => pointAt(e.e, t),
            step(bodies) {
                bodies.forEach(b => k.setName(b.shape, b.name));
                const root = bodies.length === 1 ? bodies[0].shape : k.compound(bodies.map(b => b.shape));
                return new TextEncoder().encode(k.exportStep(root)).buffer;
            },
            tidy(bodies) {
                if (k.memory().used < limit) return;
                const old = [...new Set(bodies.map(b => b.shape))],
                    kept = k.compact(old),
                    now = new Map(old.map((s, i) => [s, kept[i]]));
                bodies.forEach(b => (b.shape = now.get(b.shape)));
                limit = Math.max(128e6, 3 * k.memory().used);
            }
        };
    }
});
