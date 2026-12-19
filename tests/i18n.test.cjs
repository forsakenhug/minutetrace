const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const context = {window:{}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"..","web","i18n.js"),"utf8"), context);
const dictionaries = context.window.MINUTE_TRACE_I18N;
const keys = Object.keys(dictionaries["pt-BR"]).sort();

test("all interface locales translate the exact same nonempty source keys", () => {
  assert.deepEqual(Object.keys(dictionaries).sort(), ["en","es","pt-BR"]);
  assert.ok(keys.length > 90);
  for (const [locale, dictionary] of Object.entries(dictionaries)) {
    assert.deepEqual(Object.keys(dictionary).sort(), keys);
    for (const value of Object.values(dictionary)) assert.equal(typeof value === "string" && value.trim().length > 0,true,locale);
  }
});

test("privacy and sharing labels are clear in each of the three locales", () => {
  const source = "Por padrão, a ata inclui texto e referências, sem áudio.";
  assert.equal(dictionaries["pt-BR"][source],source);
  assert.match(dictionaries.en[source], /no audio/);
  assert.match(dictionaries.es[source], /no audio/);
});
