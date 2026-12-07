export default {
  extends: ["html-validate:recommended"],
  rules: {
    // The demos' pictures are muted, looping videos, the one kind a browser starts by itself and
    // the site's whole point. The rule cannot tell a muted video from a loud one, so it checks
    // audio only.
    "no-autoplay": ["error", { include: ["audio"] }],
  },
};
