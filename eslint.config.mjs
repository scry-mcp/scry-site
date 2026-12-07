import js from "@eslint/js";
import html from "eslint-plugin-html";
import globals from "globals";

const browser = { sourceType: "script", globals: globals.browser };

export default [
  { ignores: ["node_modules/", "_site/", "repos/", ".venv/"] },
  js.configs.recommended,
  { files: ["scry_site/static/*.js"], languageOptions: browser },
  // the scripts written inside the templates, read out of their <script> blocks
  { files: ["scry_site/templates/*.html"], plugins: { html }, languageOptions: browser },
];
