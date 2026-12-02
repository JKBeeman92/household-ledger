// Runs build() from app/web/static/suggest.js on cases read as JSON from stdin; prints the results as JSON.
// usage: echo '[{"repo": "o/r", "version": "1.0.0", "fields": {"title": "..."}, "limit": 2000}]' | node suggest_harness.js <suggest.js>
const fs = require('fs')
const path = require('path')
const { build } = require(path.resolve(process.argv[2]))
const cases = JSON.parse(fs.readFileSync(0, 'utf8'))
console.log(JSON.stringify(cases.map((c) => build(c.repo, c.version, c.fields, c.limit))))
