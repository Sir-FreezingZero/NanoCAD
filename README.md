# NanoCAD

**A full parametric 3D CAD program in a single 788 KB HTML file, built for the weakest computer you have.**

NanoCAD needs no GPU, no install and no account. It does nothing while you're not using it. If a machine can open a modern browser, it can model real parts.

![NanoCAD in the dark theme: a weld-neck pipe flange with eight bolt holes](docs/screenshots/hero.png)

## Small and light

| | |
| --- | --- |
| **The whole program** | One file, `index.html`: **788 KB**, or **245 KB** gzipped. There's a hard cap of 1 MB. |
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

The 788 KB is NanoCAD itself. Solids are built by a geometry kernel, kept in the folder `geometry kernels`: [Open Cascade](https://dev.opencascade.org) through [replicad](https://replicad.xyz), about 4.7 MB compressed (downloaded once if the folder isn't there), or [Nanocore](https://github.com/Sir-FreezingZero/nanocore), about 0.4 MB compressed. The 3D view uses [three.js](https://threejs.org), about 0.26 MB compressed, kept in the folder `three.js`. With both folders next to the file NanoCAD runs fully offline (see [Running it](#running-it)). If the kernel isn't available, sketching still works.

The browser tab as a whole, including OpenCascade's working memory, used about 300 MB with the flange loaded. That was measured in Chrome with the 3D view drawn in software. Most of it is the kernel and the browser itself, not NanoCAD.

## Features

- **Sketch:** line, rectangle, circle, ellipse, arc, spline, polygon, slot and point. Also sketch fillet, trim, extend, offset, move, copy, rotate, scale, mirror, rectangular and circular patterns, project, and dimensions.
- **Constraints:** coincident, horizontal, vertical, parallel, perpendicular, collinear, tangent, equal, midpoint, symmetric, concentric and fix, all driven by a built-in solver.
- **Features:** extrude (with a loft angle, so the sides lean), revolve (about a sketch line, an edge or an axis), sweep, loft (between sketches and flat faces), hole, fillet, chamfer, shell, delete face (a hole, pocket, boss or fillet goes and the faces around close the gap; also on imported parts; Nanocore only), move / copy / rotate bodies (a gizmo with arrows and arcs to drag, also in sketches), split body (by planes, faces, bodies or sketch curves), Boolean between bodies (combine, remove, intersect), mirror, linear and circular patterns, construction planes (offset, at an angle, midway, through three points) and axes. There's a history timeline you can roll back.
- **Named dimensions:** give a value a name (`wall = 3`) and use it in any number field or sketch dimension (`wall * 2 + 1`). Change it once, and everything that uses it follows.
- **Inspect:** measure, mass properties, and interference (where bodies overlap).
- **Bodies:** right-click one for its appearance (color, opacity), to isolate it or to hide it. Bodies of STEP files come in their own colors, and colors go into STEP and 3MF files.
- **Files:** several documents open at a time, each in a tab at the top; save and open `.nano` projects, open STEP files (`.step`, `.stp`) or import them into the current model (**File → Import STEP**, or drop the file on the window), and export to STEP, STL or 3MF. Whatever could not be read, or does not close, is reported; Nanocore also joins loose faces where they meet.
- **Geometry kernels:** choose Open Cascade or Nanocore in the status bar, or show both side by side: one model, every action done in both, with build times (see [Geometry kernels](#geometry-kernels)).
- **Themes:** dark, light, original and neon.
- **Phone layout:** a phone held upright gets a layout made for fingers; on its side, or on any other screen, the normal layout is used. Settings › General turns it off.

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

## Geometry kernels

Click the kernel's name in the status bar (bottom right). A click on a name uses that kernel; the checkboxes under **Side by side** show kernels next to each other. The model, camera and selection are shared; the view under the mouse is the one you pick in, and exports come from it. A step that fails in one kernel says which.

Kernels live in the folder `geometry kernels` next to `index.html`, one folder each:

```
geometry kernels/kernels.js                 the list, in menu order
geometry kernels/Open Cascade/library.js    the kernel, packed (its connector is built into index.html)
geometry kernels/Nanocore/connector.js      connects the kernel to NanoCAD
geometry kernels/Nanocore/library.js        the kernel, packed
```

They load as plain scripts, so this also works with `index.html` opened straight from the disk. To add a kernel, add its folder and its line in `kernels.js`, or point **Choose folder…** at it. What a connector has to offer is described at the top of the worker in `index.html`.

`index.html` alone still works: Open Cascade then comes from the places below.

`tests/kernels_test.py` clicks through modelling in each kernel and side by side.

## Running it

Open `index.html` in a modern browser. Nothing needs to be installed or built.

The program folder:

```
NanoCAD/
  index.html          the program
  geometry kernels/   Open Cascade and Nanocore (in this repository)
  three.js/           the 3D library, with its license
```

Keep these together and NanoCAD starts without internet, also when `index.html` is opened straight from the disk.

**three.js** draws the 3D view. `three.js/library.js` is three.js 0.160.0 with its OrbitControls, unchanged but packed as one plain script, because browsers don't load the original files for a page opened from the disk. Without the folder, NanoCAD gets three.js from the web (unpkg / jsDelivr), and **Settings → Save for offline use** makes the file again. On a web server the original files work too: `three.js/three.module.js` and `three.js/OrbitControls.js`. A folder can also be named in `<meta name="nanocad-three" content="folder/">`.

**Open Cascade** comes from `geometry kernels`. Without that folder it is looked for in a folder named in `<meta name="nanocad-kernel" content="folder/">`, then in `kernel/` on the same web server (`replicad_single.js`, `replicad_single.wasm`, `replicad.js`), then on the web.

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
