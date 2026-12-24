NanoCAD with a kernel switcher (test version)

Open NanoCAD.html by double-click or from a web server. It still fetches the three.js drawing library
from the web; the geometry kernels come from the folder next to it.

Bottom right, "Kernel: ...":
  click a name       use only that kernel
  tick the box       show that kernel side by side with the others

geometry kernels/
  kernels.js         the list of kernels; add a line to add a kernel
  Open Cascade/      library.js (replicad 0.23.0, gzipped; its connector is built into NanoCAD.html)
  Nanocore/          connector.js, library.js
