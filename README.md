# NanoCAD

**A full parametric 3D CAD program in a single 601 KB HTML file, built for the weakest computer you have.**

NanoCAD needs no GPU, no install and no account. It does nothing while you're not using it. If a machine can open a modern browser, it can model real parts.

![NanoCAD in the dark theme: a weld-neck pipe flange with eight bolt holes](docs/screenshots/hero.png)

## Small and light

| | |
| --- | --- |
| **The whole program** | One file, `index.html`: **601 KB**, or **183 KB** gzipped. There's a hard cap of 1 MB. |
| **Install and build steps** | None. Open the file in a browser. |
| **CPU when idle** | **About zero.** Nothing redraws until you move the mouse, press a key or the model changes. Idle for 30 seconds with a part open, it used less than a second of CPU time in total. |
| **GPU** | **Not needed.** Every screenshot here was made on a machine with no GPU, with the 3D view drawn entirely in software. |
| **Memory** | About **6 MB** of JavaScript heap for the interface with the flange above loaded. |
| **Responsiveness** | The geometry kernel runs in a background worker, so the interface stays responsive while solids rebuild. |

How it stays light:

- The 3D view redraws only when something changes. With no input, the animation loop stops completely.
- Dragging redraws at most once per screen frame, however many mouse events arrive.
- Hover highlighting is checked about 30 times a second, not on every mouse movement.
- Sketch profile detection skips pairs of curves whose bounding boxes don't overlap, instead of testing every pair.
- Every feature has to justify the bytes it adds to the file.

### What the size doesn't include

The 601 KB is NanoCAD itself. Solids are built by [OpenCascade](https://dev.opencascade.org) through [replicad](https://replicad.xyz), an industrial geometry kernel that is downloaded once, about 4.7 MB compressed. The 3D view uses [three.js](https://threejs.org), about 0.26 MB compressed. Both can be stored next to the file so NanoCAD runs fully offline (see [Running it](#running-it)). If the kernel isn't available, sketching still works.

The browser tab as a whole, including OpenCascade's working memory, used about 300 MB with the flange loaded. That was measured in Chrome with the 3D view drawn in software. Most of it is the kernel and the browser itself, not NanoCAD.

## Features

- **Sketch:** line, rectangle, circle, ellipse, arc, spline, polygon, slot and point. Also sketch fillet, trim, extend, offset, transform, mirror, rectangular and circular patterns, project, and dimensions.
- **Constraints:** coincident, horizontal, vertical, parallel, perpendicular, collinear, tangent, equal, midpoint, symmetric, concentric and fix, all driven by a built-in solver.
- **Features:** extrude, revolve, sweep, loft, hole, fillet, chamfer, shell, mirror, linear and circular patterns, and offset planes. There's a history timeline you can roll back.
- **Inspect:** measure, and mass properties.
- **Files:** save and open `.nano` projects, open STEP files (`.step`, `.stp`) or import them into the current model (**File → Import STEP**, or drop the file on the window), and export to STEP, STL or 3MF.
- **Themes:** dark, light, original and neon.

## Screenshots

| Spur gear | Electronics enclosure |
| --- | --- |
| ![24-tooth spur gear with keyed hub and lightening holes](docs/screenshots/gear.png) | ![Shelled enclosure with vent slots and screw bosses](docs/screenshots/enclosure.png) |
| 24 involute teeth, a keyed bore, a raised hub and rim, six lightening holes, and chamfers | Box with rounded corners, shelled to 2.5 mm walls, with 14 vent slots, four screw bosses and a filleted base |

| Editing a sketch | Editing a feature |
| --- | --- |
| ![The gear's sketch open for editing](docs/screenshots/sketch.png) | ![The flange's circular pattern panel](docs/screenshots/pattern.png) |
| The gear's profile open in sketch mode | The flange's bolt holes: one cut, repeated eight times by a circular pattern |

The flange at the top is a revolved profile, a bolt hole repeated by a circular pattern, a raised-face groove, a fillet and chamfers. All three parts are in [`examples/`](examples). To open one, drop it on the window or use **File → Open**.

### Other themes

| Light | Original |
| --- | --- |
| ![Gear in the light theme](docs/screenshots/gear-light.png) | ![Enclosure in the original theme](docs/screenshots/enclosure-original.png) |

## Running it

Open `index.html` in a modern browser. Nothing needs to be installed or built.

NanoCAD looks for three.js and the geometry kernel in this order:

1. A folder named in `<meta name="nanocad-three" content="folder/">` or `<meta name="nanocad-kernel" content="folder/">`
2. A `three/` or `kernel/` folder next to the page, when the page is served over HTTP
3. The CDN (unpkg / jsDelivr)

To run fully offline, serve the folder with any static server (for example `python3 -m http.server`) and put these files next to `index.html`:

```
three/three.module.js        # three@0.160.0  build/three.module.js
three/OrbitControls.js       # three@0.160.0  examples/jsm/controls/OrbitControls.js
kernel/replicad_single.js    # replicad-opencascadejs@0.23.0  src/replicad_single.js
kernel/replicad_single.wasm  # replicad-opencascadejs@0.23.0  src/replicad_single.wasm
kernel/replicad.js           # replicad@0.23.0 bundled as one ES module
```

If the kernel can't load, sketching still works but solids don't.

## Basic use

1. Double-click a plane, or press **S** and click a plane, to start a sketch.
2. Draw with **L** (line), **R** (rectangle) and **C** (circle), then click **Finish Sketch**.
3. Press **E** to extrude, click a profile, type a distance, and click **OK**.
4. Add fillets, chamfers, holes and so on from the **Feature** tab.

## Design principles

NanoCAD exists to run on the most low-resource machine possible. That goal outranks everything else.

1. Runs offline. No network, no server, no accounts.
2. One file is the whole program. Everything lives in the HTML.
3. Hard cap of 1 MB for the file. The geometry kernel doesn't count.
4. Styling is utilitarian, minimal and compact. No decoration without a job.
5. The layout is easy to use. Common actions stay one or two clicks deep.
6. The code stays maintainable and readable. A stranger can follow it.
7. Bytes are the budget. Every feature must earn its place.

New tools and layouts take their cues from Fusion 360, Onshape and SolidWorks.
