# Homepage field dial

The two homepages load a small controller and a stylesheet. The controller
imports the local Three.js scene only when the dial enters the viewport.
All labels, counts and destinations come from the same links in
`#field-grid` used by the plain HTML index. The domain exporter omits both
tags from the other pages.

Run `npm ci`, `npm test` and `npm run build` in this directory to update the
committed assets under `web/public/assets/dial/`. Daily publication needs
no Node dependencies. The layout stylesheet lives alongside the built JS.

The site and its offline worker cache files under /assets by pathname.
For a subsequent release, increase the version in the controller filename
in package.json and in the two homepage script tags. Rename the stylesheet
and both references when changing its contents. The scene chunk uses a
content hash. Keep the existing deployed chunk available for older clients.

Each entry in `exhibits` in `sculptures.js` pairs a model builder with its
initial pitch and yaw. The builder uses the workshop primitives. Each mesh
has its own geometry and a finish (sRGB and surface type). These parts are
combined into one indexed geometry for both WebGL and the software fallback.
Unrecognized domains use the three-layer brand mark and remain selectable.
Preserve the MIT notice under `web/public/licenses/three.txt` when updating
the Three.js dependency.
