// 树-盘一致性校验模板：ARCHITECTURE.md 首屏「全景文件树」列出项目结构，
// 本脚本保证它与磁盘一致——
//   1) 树中路径真实存在；
//   2) 代码单元在树中逐行标注（目录行不算覆盖子文件——逐行标注才是目的）；
//   3) 树标注「→ 「小节」」引用的小节真实存在。
//
// 适配说明（复制到 <repo>/tools/check-map.mjs 后只改顶部具名常量；逻辑级改动请回流模板）：
//   DOC_PATH / TREE_HEADING   代码地图路径与全景文件树小节标题；
//   UNITS                     代码单元清单 { dir, suffix }，dir 相对仓库根，可多项；
//   IGNORE_DIRS               排噪目录名（依赖/构建产物等），反向检查时整目录跳过。
// 用法：node tools/check-map.mjs（建议挂 package script 或 pre-commit）
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const DOC_PATH = 'ARCHITECTURE.md';
const TREE_HEADING = '## 全景文件树';
const UNITS = [
  // 按项目改写（dir 相对仓库根），示例：
  //   { dir: path.join('src', 'components'), suffix: '.vue' },
  //   { dir: path.join('src', 'lib'), suffix: '.ts' },
];
const IGNORE_DIRS = ['.git', 'node_modules', '.venv', 'venv', '__pycache__', '.pytest_cache'];

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const errors = [];

const doc = fs.readFileSync(path.join(root, DOC_PATH), 'utf8');

// 定位全景文件树小节：整行匹配树标题（元字符转义），取标题行之后到下一个 "## " 之前
const escapedHeading = TREE_HEADING.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const headMatch = doc.match(new RegExp(`^${escapedHeading}\\s*$`, 'm'));
if (!headMatch) {
  console.error(`✗ ${DOC_PATH} 缺少「${TREE_HEADING}」小节`);
  process.exit(1);
}
const section = doc.slice(headMatch.index + headMatch[0].length).split(/^## /m)[0] ?? '';

// 树代码块：取含树形符号最多的 fenced 块（防止章内示例块抢位）
const fences = [...section.matchAll(/```[^\n]*\n([\s\S]*?)```/g)].map((m) => m[1]);
const fence = fences.sort(
  (a, b) => (b.match(/├── |└── /g) ?? []).length - (a.match(/├── |└── /g) ?? []).length,
)[0];
if (!fence) {
  console.error('✗ 全景文件树小节缺少代码块');
  process.exit(1);
}

// 解析树：深度 = "├── "/"└── " 前的前缀长度 ÷ 4（"│   "/"    " 各占一级）；
// 注释（空格+# 起）剔除；续行前缀宽度必须规范，不规范当场报错防静默错位。
const stack = [];
const listed = new Set();
const blanket = []; // 一揽子通配标注（test_*.py 这类行）：按模式覆盖单元，不做存在性检查
// 树可能以 CRLF 保存（Windows 编辑器），按行拆分时一并去掉行尾 \r，
// 否则行尾注释剥离与路径比对都会失效。
for (const raw of fence.split(/\r?\n/)) {
  const line = raw.replace(/\s#.*$/, '').trimEnd();
  if (!line.trim()) continue;
  const idx = line.search(/├── |└── /);
  const prefix = idx === -1 ? '' : line.slice(0, idx);
  if (prefix && !/^(?:│   |    )+$/.test(prefix)) {
    errors.push(`树形符号不规范（续行须用 "│   "/"    " 各 4 字符）：${raw.trim()}`);
    continue;
  }
  const depth = idx === -1 ? 0 : Math.floor(idx / 4) + 1;
  const name = (idx === -1 ? line : line.slice(idx + 4)).trim().replace(/\/+$/, '');
  if (!name) continue;
  stack.length = depth;
  stack[depth] = name;
  if (name.includes('*')) {
    // 通配一揽子行（可空格分隔多模式，可带目录段如 components/*.vue）：
    // 按模式覆盖单元，不做存在性检查；目录段留在 stack 里供更深的通配行继承前缀
    const segs = name.split('/');
    const last = segs.pop();
    const dirParts = [...stack.slice(0, depth), ...segs];
    for (const g of last.split(/\s+/)) blanket.push([...dirParts, g].join('/'));
    if (segs.length) stack[depth] = segs[segs.length - 1];
    continue;
  }
  listed.add(stack.slice(0, depth + 1).join('/'));
}

// 1) 树中路径必须存在
for (const rel of listed) {
  if (!fs.existsSync(path.join(root, rel))) errors.push(`树中路径不存在：${rel}`);
}

// 2) 反向：每个代码单元文件必须在树中占独立一行
const walk = (dir) =>
  fs.readdirSync(dir, { withFileTypes: true }).flatMap((d) => {
    if (IGNORE_DIRS.includes(d.name)) return [];
    const p = path.join(dir, d.name);
    return d.isDirectory() ? walk(p) : [p];
  });
// 一揽子通配行匹配：test_*.py 这类行按模式覆盖单元文件
const blanketMatch = (rel) =>
  blanket.some((pat) => new RegExp(`^${pat.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '[^/]*')}$`).test(rel));
if (!UNITS.length) console.warn('⚠ UNITS 未配置，跳过代码单元反向检查（复制本模板后必填）');
for (const { dir, suffix } of UNITS) {
  const unitAbs = path.join(root, dir);
  if (!fs.existsSync(unitAbs)) {
    errors.push(`UNITS 目录不存在：${dir}`);
    continue;
  }
  for (const abs of walk(unitAbs)) {
    if (!abs.endsWith(suffix)) continue;
    const rel = path.relative(root, abs).replaceAll('\\', '/');
    if (!listed.has(rel) && !blanketMatch(rel)) errors.push(`单元未被全景文件树逐行标注：${rel}（补一行"文件名 # 职责 → 「小节」"；一次性实验脚本可用通配一揽子行）`);
  }
}

// 3) 树标注「→ 「小节」」引用必须真实存在（标题可含嵌套「」，如 顶栏与「我」下拉）。
//    注意用原始行：→ 指针写在注释里，不能先剥注释。
//    标题入库时剥掉尾注括号（如 插件管线（顺序是约定，勿调换） → 插件管线），树引用用裸名。
const headings = new Set(
  [...doc.matchAll(/^#{2,3} (.+)$/gm)].map((m) => m[1].trim().replace(/（[^）]*）\s*$/, '').trim()),
);
const anchorRe = /「((?:[^「」]|「[^「」]*」)+)」/g;
for (const raw of fence.split(/\r?\n/)) {
  const tail = raw.split('→').slice(1).join('→');
  if (!tail.trim()) continue;
  for (const m of tail.matchAll(anchorRe)) {
    if (!headings.has(m[1])) errors.push(`树标注引用的小节不存在：「${m[1]}」`);
  }
}

if (errors.length) {
  console.error(`✗ check:map 失配 ${new Set(errors).size} 处：`);
  for (const e of new Set(errors)) console.error(`  - ${e}`);
  process.exit(1);
}
console.log('✓ check:map 通过 — 全景文件树与磁盘一致，单元逐行标注，小节引用可解析');
