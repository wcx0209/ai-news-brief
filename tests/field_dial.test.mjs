import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { TAU, angleDelta, labelPosition, nearest, wrap } from "../web/dial/motion.js";

const root = new URL("../web/public/", import.meta.url);
const read = path => readFile(new URL(path, root), "utf8");
const { domains } = JSON.parse(await read("data/editorial-domains.json"));
const ids = domains.sort((a, b) => a.order - b.order).map(field => field.id);
const n = ids.length;
const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-8, actual + " vs " + expected);

test("previous, next and direct selection take the shortest path around the live field registry", () => {
  assert.ok(n > 1);
  assert.equal(wrap(-1, n), n - 1);
  assert.equal(wrap(n, n), 0);
  assert.equal(nearest(n - 1, 0, n), -1);
  assert.equal(nearest(0, n - 1, n), n);
  for (let i = 0; i < n; i++) {
    for (const position of [-3 * n - .25, -1.2, 0, n / 2, n - .25, 4 * n + .8]) {
      const target = nearest(i, position, n);
      assert.equal(wrap(target, n), i);
      assert.ok(Math.abs(target - position) <= n / 2);
    }
  }
});

test("dragging across the atan2 seam moves a fraction of a turn in either direction", () => {
  const edge = Math.PI - .03;
  near(angleDelta(edge, -edge), .06);
  near(angleDelta(-edge, edge), -.06);
  near(angleDelta(.5, .5 + 4 * TAU), 0);
  near(angleDelta(0, TAU / n), 2 * Math.PI / n);
});

test("moving labels stay inside phone and desktop bounds with dots on the dial", () => {
  for (const [width, height, radius, w, h] of [
    [296, 272, 74, 75, 35], [351, 322, 110, 64, 35], [680, 519, 203, 126, 40],
  ]) {
    for (let step = 0; step < n * 12; step++) {
      const phase = step * TAU / (n * 12);
      const { lx, ly, dx, dy } = labelPosition(phase, radius, width, height, w, h);
      assert.ok(Math.abs(lx) + w / 2 <= width / 2);
      assert.ok(Math.abs(ly) + h / 2 <= height / 2);
      near(lx + dx, Math.sin(phase) * radius);
      near(ly + dy, -Math.cos(phase) * radius);
      if (!step) assert.ok(ly < -radius, "selected label should sit above its marker");
    }
  }
});

test("both homepages keep crawlable field links and load the same local dial assets exclusively", async () => {
  let entries;
  for (const lang of ["en", "zh"]) {
    const home = await read(lang + "/index.html");
    const links = [...home.matchAll(/<a class="field-card" href="([^"]+)"/g)].map(match => match[1]);
    assert.deepEqual(links, ids.map(id => "/" + lang + "/fields/" + id + "/#brief"));
    const css = home.match(/<link rel="stylesheet" href="(\/assets\/dial\/[^"]+\.css)" data-home-dial>/)?.[1];
    const js = home.match(/<script type="module" src="(\/assets\/dial\/[^"]+\.js)" data-home-dial><\/script>/)?.[1];
    assert.ok(css && js);
    entries ??= [css, js];
    assert.deepEqual([css, js], entries);
    const stylesheet = await read(css.slice(1));
    assert.match(stylesheet, /\.pd-wheel\b/);
    assert.doesNotMatch(stylesheet, /(?:@import\s*|url\(\s*)["']?(?:https?:)?\/\//i);
    for (const page of ["tech-news", ...ids.map(id => "fields/" + id)]) {
      for (const file of ["index.html", "rolling.json"]) {
        const path = [lang, page, file].join("/");
        assert.ok(!/data-home-dial|\/assets\/dial\//.test(await read(path)), path);
      }
    }
  }

  // Follow emitted imports so a missing lazy Three.js chunk fails in plain
  // Node before publication, even on runners without node_modules.
  const modules = new Set([new URL(entries[1].slice(1), root).href]);
  let threeBundled = false;
  for (const url of modules) {
    const source = await readFile(new URL(url), "utf8");
    if (/Three\.js Authors/i.test(source)) threeBundled = true;
    for (const [, specifier] of source.matchAll(/(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["']([^"']+)["']/g)) {
      const target = new URL(specifier, url);
      assert.ok(specifier.startsWith("./") && target.href.startsWith(root.href + "assets/dial/"), specifier);
      modules.add(target.href);
    }
  }
  assert.ok(threeBundled, "a reachable bundle must include the local Three.js distribution");
  const license = await read("licenses/three.txt");
  assert.match(license, /MIT License/);
  assert.match(license, /Copyright .*three\.js authors/i);
  assert.match(license, /Permission is hereby granted/);
});
