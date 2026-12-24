/* Run with: node HtmlEditor/tests/qa_engine.test.js */
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const QA = require('../qa-engine.js');

const dataDir = path.resolve(__dirname, '..', 'DT_GameDataTable');
const expectations = {
  'demo1.csv': 1,
  'level_1.csv': 4,
  'level_2.csv': 5,
  'level_3.csv': 10,
  'level_4.csv': 11,
};

for (const [name, pushes] of Object.entries(expectations)) {
  const result = QA.parseCsvText(fs.readFileSync(path.join(dataDir, name), 'utf8'));
  assert.strictEqual(result.issues.filter((i) => i.severity === 'error').length, 0, name + ' parsed with errors');
  const level = { width: result.width, height: result.height, levelNum: result.levelNum, cells: result.grid };
  const solved = QA.solveLevel(level);
  assert.strictEqual(solved.solvable, true, name + ' should be solvable');
  assert.strictEqual(solved.pushes, pushes, name + ' minimum pushes');
  assert.strictEqual(QA.analyzeState({ cols: result.width, rows: result.height, levelNum: result.levelNum, grid: result.grid.map((row) => row.map((type) => ({ type }))) }).passed, true);
}

// parser negative cases
assert.ok(QA.parseCsvText('LevelNum,X\n1,1\n').issues.some((i) => i.code === 'CSV001'));
assert.ok(QA.parseCsvText('行命名,LevelNum,X,Y,ActorType\n1,1,0,0,Player\n2,1,1,0,Rock\n').issues.some((i) => i.code === 'CSV004'));
assert.ok(QA.parseCsvText('行命名,LevelNum,X,Y,ActorType\n1,1,0,0,Player\n2,1,0,0,Box\n').issues.some((i) => i.code === 'GRID001'));

// editor-state rule checks
const toCells = (ascii) => ascii.map((row) => [...row].map((ch) => ({ '#': 'Wall', '@': 'Player', '$': 'Box', '.': 'Goal', ' ': 'Empty' }[ch]))).map((r, y) => r.map((type, x) => ({ x, y, type })));
const state = (ascii) => ({ cols: ascii[0].length, rows: ascii.length, levelNum: 1, grid: toCells(ascii) });
assert.ok(QA.analyzeState(state(['#####', '#@$.#', '#####'])).passed);
assert.ok(QA.analyzeState(state(['#####', '#@..#', '#####'])).issues.some((i) => i.code === 'RULE003'));
assert.ok(QA.analyzeState(state(['#####', '#$@.#', '#$..#', '#####'])).issues.some((i) => i.code === 'RULE002'));

console.log('qa-engine.js: all checks passed for', Object.keys(expectations).length, 'CSV files');
