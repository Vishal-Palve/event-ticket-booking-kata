const fs = require("node:fs");
const babel = require(process.env.BABEL_STANDALONE || "@babel/standalone");
const source = fs.readFileSync("frontend/app.jsx", "utf8");
fs.writeFileSync(
  "frontend/app.js",
  babel.transform(source, { presets: ["react"] }).code + "\n",
);
