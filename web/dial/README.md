# Homepage field data flow

The two homepages load a small controller and a stylesheet. The controller
imports the local Three.js curve module only when the selector enters the viewport.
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

The active stage uses Three.js cubic curves sampled by arc length and
drawn with Canvas 2D. Its static fibre layer is cached until the selected
field or dimensions change. The animation illustrates routing only. Article
counts remain in the text UI. Rows follow the domain registry automatically.
Manual selection locks the field and keeps particles flowing. Pause and
reduced motion both work without disabling any links.

The earlier miniature scenes stay available to clients with cached HTML.
Preserve the MIT notice under `web/public/licenses/three.txt` when updating
the Three.js dependency.
