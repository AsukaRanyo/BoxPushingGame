/*
 * PushBoxQA - browser-side validator / solver for the push-box level editor.
 * Mirrors the Python qa_toolkit rules (14 issue codes) so the editor can give
 * immediate feedback without starting a server.
 */
(function (root, factory) {
  const api = factory();
  root.PushBoxQA = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  const VALID_ACTORS = ['Wall', 'Empty', 'Player', 'Box', 'Goal'];
  const REQUIRED_COLUMNS = ['LevelNum', 'X', 'Y', 'ActorType'];
  const DIRECTIONS = [[1, 0], [-1, 0], [0, 1], [0, -1]];

  function makeIssue(code, severity, message, x, y) {
    return { code, severity, message, x: (x === undefined ? null : x), y: (y === undefined ? null : y) };
  }

  function parseCsvLine(line) {
    const out = [];
    let cur = '';
    let quoted = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (quoted) {
        if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
        else if (ch === '"') quoted = false;
        else cur += ch;
      } else if (ch === '"') quoted = true;
      else if (ch === ',') { out.push(cur); cur = ''; }
      else cur += ch;
    }
    out.push(cur);
    return out;
  }

  function parseCsvText(text) {
    text = String(text || '').replace(/^\uFEFF/, '');
    const lines = text.split(/\r?\n/).filter(function (line) { return line.trim() !== ''; });
    const issues = [];
    if (!lines.length) {
      return { grid: null, width: 0, height: 0, levelNum: 0, issues: [makeIssue('CSV005', 'error', '没有有效数据行')] };
    }
    const header = parseCsvLine(lines[0]).map(function (s) { return s.trim(); });
    const index = {};
    header.forEach(function (name, i) { index[name] = i; });
    const missing = REQUIRED_COLUMNS.filter(function (name) { return !(name in index); });
    if (missing.length) {
      return {
        grid: null, width: 0, height: 0, levelNum: 0,
        issues: [makeIssue('CSV001', 'error', '缺少必需列: ' + missing.join(', '))]
      };
    }

    const placed = new Map();
    const levelNums = new Set();
    let maxX = -1;
    let maxY = -1;
    let validCells = 0;

    for (let lineNo = 2; lineNo <= lines.length; lineNo++) {
      const cells = parseCsvLine(lines[lineNo - 1]);
      const x = Number(cells[index.X]);
      const y = Number(cells[index.Y]);
      const levelNum = Number(cells[index.LevelNum]);
      if (!Number.isInteger(x) || !Number.isInteger(y) || !Number.isInteger(levelNum)) {
        issues.push(makeIssue('CSV002', 'error', '第 ' + lineNo + ' 行坐标或关卡号不是整数'));
        continue;
      }
      if (x < 0 || y < 0) {
        issues.push(makeIssue('CSV003', 'error', '第 ' + lineNo + ' 行坐标不能为负', x, y));
        continue;
      }
      levelNums.add(levelNum);
      maxX = Math.max(maxX, x);
      maxY = Math.max(maxY, y);

      const actor = String(cells[index.ActorType] || '').trim();
      if (!VALID_ACTORS.includes(actor)) {
        issues.push(makeIssue('CSV004', 'error', '第 ' + lineNo + ' 行未知 ActorType: ' + actor, x, y));
        continue;
      }
      const key = x + ',' + y;
      if (placed.has(key)) {
        issues.push(makeIssue('GRID001', 'error', '第 ' + lineNo + ' 行坐标重复: (' + x + ',' + y + ')', x, y));
        continue;
      }
      placed.set(key, actor);
      validCells++;
    }

    if (validCells === 0) {
      return { grid: null, width: 0, height: 0, levelNum: 0, issues: issues.concat([makeIssue('CSV005', 'error', '没有有效数据行')]) };
    }

    const width = maxX + 1;
    const height = maxY + 1;
    const grid = Array.from({ length: height }, function () { return Array(width).fill('Empty'); });
    placed.forEach(function (actor, key) {
      const xy = key.split(',');
      grid[Number(xy[1])][Number(xy[0])] = actor;
    });
    const missingCount = width * height - placed.size;
    if (missingCount > 0) {
      issues.push(makeIssue('GRID002', 'error', '网格不完整：' + width + 'x' + height + ' 网格缺少 ' + missingCount + ' 个坐标'));
    }
    if (levelNums.size > 1) {
      issues.push(makeIssue('RULE004', 'error', '同一文件 LevelNum 不一致: ' + Array.from(levelNums).sort(function (a, b) { return a - b; }).join(', ')));
    }
    const levelNum = levelNums.size ? Math.min.apply(null, Array.from(levelNums)) : 0;
    return { grid, width, height, levelNum, issues };
  }

  function stateToLevel(state) {
    const cells = state.grid.map(function (row) {
      return row.map(function (cell) { return typeof cell === 'string' ? cell : cell.type; });
    });
    return { width: state.cols, height: state.rows, levelNum: state.levelNum, cells: cells };
  }

  function coordinates(level, actor) {
    const out = [];
    for (let y = 0; y < level.height; y++) {
      for (let x = 0; x < level.width; x++) {
        if (level.cells[y][x] === actor) out.push(y * level.width + x);
      }
    }
    return out;
  }

  function validateLevel(level) {
    const issues = [];
    const players = coordinates(level, 'Player').length;
    const boxes = coordinates(level, 'Box').length;
    const goals = coordinates(level, 'Goal').length;
    if (players !== 1) issues.push(makeIssue('RULE001', 'error', '玩家数量必须恰好为 1，实际为 ' + players));
    if (boxes === 0 || goals === 0) {
      issues.push(makeIssue('RULE003', 'error', '至少需要 1 个箱子与 1 个目标点（箱子=' + boxes + '，目标=' + goals + '）'));
    } else if (boxes !== goals) {
      issues.push(makeIssue('RULE002', 'error', '箱子数量与目标数量不相等（箱子=' + boxes + '，目标=' + goals + '）'));
    }
    if (level.levelNum <= 0) issues.push(makeIssue('RULE005', 'warning', 'LevelNum 为 ' + level.levelNum + '，通常应从 1 开始'));
    return issues;
  }

  function reachable(player, boxes, walls, width, height) {
    const seen = new Set([player]);
    const queue = [player];
    let head = 0;
    while (head < queue.length) {
      const cur = queue[head++];
      const x = cur % width;
      const y = (cur - x) / width;
      for (let i = 0; i < DIRECTIONS.length; i++) {
        const dx = DIRECTIONS[i][0];
        const dy = DIRECTIONS[i][1];
        const nx = x + dx;
        const ny = y + dy;
        if (nx < 0 || nx >= width || ny < 0 || ny >= height) continue;
        const nxt = ny * width + nx;
        if (seen.has(nxt) || boxes.has(nxt) || walls.has(nxt)) continue;
        seen.add(nxt);
        queue.push(nxt);
      }
    }
    return seen;
  }

  function cornerDeadlock(pos, goals, walls, width) {
    if (goals.has(pos)) return false;
    const x = pos % width;
    const leftRight = walls.has(pos - 1) || walls.has(pos + 1);
    const upDown = walls.has(pos - width) || walls.has(pos + width);
    return leftRight && upDown;
  }

  function solveLevel(level, maxStates) {
    maxStates = maxStates || 200000;
    const players = coordinates(level, 'Player');
    const boxes = coordinates(level, 'Box');
    const goals = new Set(coordinates(level, 'Goal'));
    const walls = new Set(coordinates(level, 'Wall'));
    if (players.length !== 1 || boxes.length !== goals.size || !boxes.length || !goals.size) {
      return { solvable: null, pushes: null, states: 0, note: '关卡结构不符合求解前置条件' };
    }
    const width = level.width;
    const height = level.height;
    const startBoxes = boxes.slice().sort(function (a, b) { return a - b; });
    const start = { player: players[0], boxes: startBoxes, pushes: 0 };
    const queue = [start];
    let head = 0;
    const visited = new Set([start.player + '|' + startBoxes.join(',')]);
    let states = 0;
    while (head < queue.length) {
      const cur = queue[head++];
      states++;
      const boxesSet = new Set(cur.boxes);
      if (boxesSet.size === goals.size && cur.boxes.every(function (b) { return goals.has(b); })) {
        return { solvable: true, pushes: cur.pushes, states: states, note: '' };
      }
      if (states >= maxStates) return { solvable: null, pushes: null, states: states, note: '达到状态上限 ' + maxStates + '，未判定可解性' };
      const reach = reachable(cur.player, boxesSet, walls, width, height);
      for (let bi = 0; bi < cur.boxes.length; bi++) {
        const box = cur.boxes[bi];
        const bx = box % width;
        const by = (box - bx) / width;
        for (let di = 0; di < DIRECTIONS.length; di++) {
          const dx = DIRECTIONS[di][0];
          const dy = DIRECTIONS[di][1];
          const behindX = bx - dx;
          const behindY = by - dy;
          const destX = bx + dx;
          const destY = by + dy;
          if (behindX < 0 || behindX >= width || behindY < 0 || behindY >= height) continue;
          if (destX < 0 || destX >= width || destY < 0 || destY >= height) continue;
          const behind = behindY * width + behindX;
          const dest = destY * width + destX;
          if (!reach.has(behind) || walls.has(dest) || boxesSet.has(dest)) continue;
          if (cornerDeadlock(dest, goals, walls, width)) continue;
          const nextBoxes = cur.boxes.filter(function (_, i) { return i !== bi; });
          nextBoxes.push(dest);
          nextBoxes.sort(function (a, b) { return a - b; });
          const key = box + '|' + nextBoxes.join(',');
          if (visited.has(key)) continue;
          visited.add(key);
          queue.push({ player: box, boxes: nextBoxes, pushes: cur.pushes + 1 });
        }
      }
    }
    return { solvable: false, pushes: null, states: states, note: '搜索空间耗尽，无解' };
  }

  function analyzeState(state) {
    const level = stateToLevel(state);
    const issues = validateLevel(level);
    let solvable = null;
    let pushes = null;
    let states = 0;
    let note = '';
    if (!issues.some(function (i) { return i.severity === 'error'; })) {
      const solve = solveLevel(level);
      solvable = solve.solvable;
      pushes = solve.pushes;
      states = solve.states;
      note = solve.note;
      if (solve.solvable === false) issues.push(makeIssue('SOLVER001', 'error', '关卡无解：在可达推动搜索中找不到所有箱子就位的状态'));
      else if (solve.solvable === null) issues.push(makeIssue('SOLVER002', 'warning', solve.note || '未能在状态上限内判定可解性'));
    }
    return { passed: !issues.some(function (i) { return i.severity === 'error'; }), issues, solvable, pushes, states, note };
  }

  return {
    VERSION: '0.1.0',
    VALID_ACTORS,
    parseCsvText,
    stateToLevel,
    validateLevel,
    solveLevel,
    analyzeState
  };
});
