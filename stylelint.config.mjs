/** @type {import('stylelint').Config} */
export default {
  extends: ["stylelint-config-standard"],
  rules: {
    // The stylesheet is grouped by component, and this rule compares selectors of unrelated
    // components that end in the same element (`.keybar a` against `.menubar nav a`), which never
    // match the same node: ordering by it would take the grouping apart.
    "no-descending-specificity": null,
    // `min-width` and `max-width`: a Safari that predates the range syntax drops the whole block
    // and gets the phone's layout on a desktop.
    "media-feature-range-notation": "prefix",
    // Safari on a phone reads only the prefixed text-size-adjust, and a Chromium of a few years
    // back only the prefixed mask-image.
    "property-no-vendor-prefix": [true, { ignoreProperties: ["-webkit-text-size-adjust", "-webkit-mask-image"] }],
  },
};
