# NanoCAD

A parametric 3D CAD program in one HTML file, built to run on the weakest machine possible: a weak CPU, little RAM, no GPU and old hardware.

![NanoCAD in the dark theme: a filleted plate with two holes](docs/screenshots/hero.png)

## Features

- **Sketch:** line, rectangle, circle, ellipse, arc, spline, polygon, slot and point. Also sketch fillet, trim, extend, offset, transform, mirror, rectangular and circular patterns, project, and dimensions.
- **Constraints:** coincident, horizontal, vertical, parallel, perpendicular, collinear, tangent, equal, midpoint, symmetric, concentric and fix, all driven by a built-in solver.
- **Features:** extrude, revolve, sweep, loft, hole, fillet, chamfer, shell, mirror, linear and circular patterns, and offset planes. There's a history timeline you can roll back.
- **Inspect:** measure, and mass properties.
- **Files:** save and open `.nano` projects, and export to STEP, STL or 3MF.
- **Themes:** dark, light, original and neon.

Solid modeling uses OpenCascade through [replicad](https://replicad.xyz). The 3D view uses [three.js](https://threejs.org).

## Screenshots

| Sketching | Extrude |
| --- | --- |
| ![Sketch with a rectangle and two circles](docs/screenshots/sketch.png) | ![Extrude preview with its panel](docs/screenshots/extrude.png) |

| Fillet | Finished part |
| --- | --- |
| ![Fillet on three edges](docs/screenshots/fillet.png) | ![Finished part](docs/screenshots/hero.png) |

### Other themes

| Light | Original |
| --- | --- |
| ![Light theme](docs/screenshots/hero-light.png) | ![Original theme](docs/screenshots/hero-original.png) |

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
