// The kernels in this folder, in the order they appear in NanoCAD's kernel menu.
// To add one, put its folder next to this file and add its name here. A kernel folder holds:
//   connector.js   connects the kernel to NanoCAD (Open Cascade's is built into NanoCAD.html, so that
//                  the page also works on its own)
//   library.js     the kernel itself
nanocadKernels({
    'Open Cascade': ['library.js'],
    Nanocore: ['connector.js', 'library.js']
});
