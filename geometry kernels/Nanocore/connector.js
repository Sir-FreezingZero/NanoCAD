// Connects the Nanocore geometry kernel to NanoCAD. NanoCAD runs this function in the kernel's worker;
// what it must return is described at the top of the kernel worker in index.html.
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

        // a sketched spline, given by points along it
        const splineEdge = (s, a, b) => {
            const { curve } = k.approximateCurve([s.p, ...(s.k || [s.m]), s.q], 1e-3, 3);
            return k.edge(curve, 0, 1, a, b);
        };
        // wire from line / arc / spline segments, closed unless `open`; neighbours share their vertex
        const wire = (segs, open) => {
            const v = segs.map(s => k.vertex(s.p));
            if (open) v.push(k.vertex(segs.at(-1).q));
            return k.wire(
                segs.map((s, i) => {
                    const next = v[(i + 1) % v.length];
                    return s.t === 'l' ? k.lineEdge(v[i], next) : s.t === 's' ? splineEdge(s, v[i], next) : k.arc3(v[i], s.m, next);
                })
            );
        };
        // solid from profiles (each a face with its holes), fused. As with Open Cascade, whose references files
        // hold, half circles become whole ones where a profile has holes or there are several
        const fromRegions = (regs, make) => {
            const solid = regs
                .map(r => make(k.planarFace([r.outer, ...r.holes].map(l => wire(l)))))
                .reduce((a, b) => fuse(a, b));
            return regs.length > 1 || regs[0].holes.length ? k.unify(solid) : solid;
        };
        const isEmpty = s => k.explore(s, 'face').length === 0;
        const fuse = (a, b) => k.fuse(a, b);
        const radians = a => (a * Math.PI) / 180;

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
        // the faces as the body uses them: explore() lists them without their sense, and a face may be used
        // the other way round (its surface's normal then points into the body)
        const usedFaces = shape =>
            k.kind(shape) === 'face' ? [shape] : k.children(shape).flatMap(usedFaces);
        const plain = f => (k.isReversed(f) ? k.reversed(f) : f);
        // what was worked out for a shape, by its number: a feature leaves most of a body's faces as they are,
        // so only the new ones cost anything (forgotten when tidy() gives the shapes new numbers)
        const known = { face: new Map(), volume: new Map() };
        const remember = (map, s, make) => {
            if (!map.has(s)) map.set(s, make());
            return map.get(s);
        };
        const describeFace = (f, shape) => {
            const [u0, u1, v0, v1] = k.faceDomain(f).uv;
            const n = k.surfaceEval(k.faceSurface(f), (u0 + u1) / 2, (v0 + v1) / 2).normal;
            const { area, areaCenter } = k.massProperties(f, shape);
            return {
                area,
                c: [...areaCenter],
                n: [...n].map(x => (k.isReversed(f) ? -x : x)),
                t: SURFACES[k.faceType(f)]
            };
        };
        const faces = shape => usedFaces(shape).map(f => ({ ...remember(known.face, f, () => describeFace(f, shape)), f, body: shape }));
        // a body can be several solids: change those that hold the picked edges / faces, keep the rest
        const perSolid = (shape, kind, picked, change) => {
            const solids = k.explore(shape, 'solid').map(s => {
                const own = new Set(k.explore(s, kind).map(k.tag, k)),
                    mine = picked.filter(p => own.has(k.tag(p)));
                return mine.length ? change(s, mine) : s;
            });
            return solids.length === 1 ? solids[0] : k.compound(solids);
        };

        // (a face is measured only if asked, and that is remembered for when the body is shown)
        const colorsOf = solid => {
            const own = k.color(solid),
                area = f => remember(known.face, f, () => describeFace(f, solid)).area;
            return usedFaces(solid).map(f => ({ color: k.color(f) || own, area: () => area(f) }));
        };

        // Several documents can be open, each with its shapes: the kernel may use up to 1 GB (its own limit, 256 MB, already
        // stops at half of that while its largest table has to double)
        k.setMemoryCap(2 ** 30);
        let limit = 128e6; // bytes in use before old shapes are dropped
        return {
            version: k.version,
            from: 'local',
            extrude: (regs, v) => fromRegions(regs, face => k.extrude(face, v)),
            revolve: (regs, o, d, angle) =>
                fromRegions(regs, face => k.revolve(face, o, d, radians(angle))),
            // (told which body the face is of, the kernel makes walls that run along the body's own on their surfaces)
            extrudeFace: ({ f, body }, v, shift) => (shift ? k.extrude(k.translate(f, shift), v) : k.extrude(f, v, body)),
            revolveFace: ({ f }, o, d, angle) => k.revolve(f, o, d, radians(angle)),
            sweep(loops, pts, segs) {
                const spine = wire(segs, true);
                return loops.map(l => k.sweep(k.planarFace([wire(l)]), spine)).reduce(fuse);
            },
            // (a face's first wire is its outline)
            loft: (sections, ruled) => k.loft(sections.map(s => (s.f ? k.children(s.f)[0] : wire(s))), { ruled, solid: true }),
            taper: (solid, walls, angle, origin, direction) =>
                k.draft(solid, walls.map(w => w.f), -radians(angle), { direction, origin }),
            fuse,
            cut: (a, b) => k.cut(a, b),
            common: (a, b) => k.common(a, b),
            unify: s => k.unify(s),
            fillet: (shape, es, r) =>
                perSolid(shape, 'edge', es.map(e => e.e), (s, mine) => k.fillet(s, mine, r)),
            chamfer: (shape, es, d) =>
                perSolid(shape, 'edge', es.map(e => e.e), (s, mine) => k.chamfer(s, mine, d)),
            shell: (shape, fs, t) =>
                perSolid(shape, 'face', fs.map(f => f.f), (s, mine) => k.hollow(s, mine, t)),
            deleteFaces: (shape, fs) => perSolid(shape, 'face', fs.map(f => f.f), (s, mine) => k.removeFaces(s, mine)),
            move: (s, v) => k.translate(s, v),
            turn: (s, angle, o, d) => k.rotate(s, o, d, radians(angle)),
            mirror: (s, o, n) => k.mirror(s, o, n),
            compound: shapes => k.compound(shapes),
            edges,
            faces,
            isEmpty,
            volume: s => remember(known.volume, s, () => k.massProperties(s).volume),
            mass(s) {
                const p = k.massProperties(s);
                return { vol: p.volume, area: p.area, com: [...p.center] };
            },
            faceArea: ({ area }) => area,
            bounds(shape) {
                const b = k.boundingBox(shape);
                return [[...b.min], [...b.max]];
            },
            mesh(shape, tol, angle) {
                const m = k.tessellate(shape, { deflection: tol, angle });
                const index = new Map(usedFaces(shape).map((f, i) => [plain(f), i])),
                    lineOf = new Map(m.edges.map(l => [plain(l.edge), l]));
                return {
                    pos: m.positions,
                    nor: m.normals,
                    idx: m.indices,
                    groups: m.faces.map(g => ({ s: g.start * 3, c: g.count * 3, f: index.get(plain(g.face)) ?? -1 })),
                    lines: edges(shape).map(({ e }) => {
                        const l = lineOf.get(plain(e));
                        return l?.count > 1 ? [...m.edgePoints.subarray(l.start * 3, (l.start + l.count) * 3)] : null;
                    })
                };
            },
            edgePoint: (e, t) => pointAt(e.e, t),
            facePoint({ f }, u, v) {
                const [u0, u1, v0, v1] = k.faceDomain(f).uv;
                return [...k.surfaceEval(k.faceSurface(f), u0 + (u1 - u0) * u, v0 + (v1 - v0) * v).point];
            },
            solids: shape => k.explore(shape, 'solid'),
            readStep(text) {
                const shape = k.importStep(text),
                    solids = k.explore(shape, 'solid'),
                    mine = new Set(solids.flatMap(s => k.explore(s, 'face')).map(plain)),
                    loose = k.explore(shape, 'face').filter(f => !mine.has(plain(f)));
                return {
                    solids,
                    colorsOf: text.includes('STYLED_ITEM') ? colorsOf : null,
                    sheet: !loose.length ? null : solids.length ? k.compound(loose) : shape,
                    missing: k.facesLeftOut,
                    open: solids.filter(s => k.check(s).freeEdges > 0).length
                };
            },
            memory: () => k.memory().used,
            writeStep(bodies) {
                // (names and colours stay on a shape, so each goes on a fresh copy, without those of a file it came from)
                const shapes = bodies.map(({ shape, name, color }) => {
                    const s = k.translate(shape, [0, 0, 0]);
                    k.setName(s, name);
                    for (const f of k.explore(s, 'face')) if (k.color(f)) k.setColor(f, null);
                    k.setColor(s, color || null);
                    return s;
                });
                const root = shapes.length === 1 ? shapes[0] : k.compound(shapes);
                return new TextEncoder().encode(k.exportStep(root)).buffer;
            },
            tidy(holders) {
                if (k.memory().used < limit) return;
                const old = [...new Set(holders.map(h => h.shape))],
                    kept = k.compact(old),
                    now = new Map(old.map((s, i) => [s, kept[i]]));
                holders.forEach(h => (h.shape = now.get(h.shape)));
                Object.values(known).forEach(map => map.clear());
                limit = Math.max(128e6, 3 * k.memory().used);
            }
        };
    }
});
