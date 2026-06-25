const { spawn } = require('child_process');
const path = require('path');
const { ensureMatplotlibConfigDir, resolvePython } = require('../electron/python-env');

const ROOT_DIR = path.join(__dirname, '..');
const BACKEND_DIR = path.join(ROOT_DIR, 'backend');
const PORT = process.env.CUTSCRIPT_BACKEND_PORT || '8642';

const python = resolvePython(ROOT_DIR, BACKEND_DIR);
console.log(`[backend] Using ${python.executable} (${python.machine})`);

const mplConfigDir = ensureMatplotlibConfigDir();

const args = [
  '-m', 'uvicorn',
  'main:app',
  '--host', '127.0.0.1',
  '--port', PORT,
];

if (process.env.CUTSCRIPT_BACKEND_RELOAD === '1') {
  args.push('--reload');
}

const child = spawn(python.executable, args, {
  cwd: BACKEND_DIR,
  stdio: 'inherit',
  env: {
    ...process.env,
    PYTHONUNBUFFERED: '1',
    MPLCONFIGDIR: mplConfigDir,
  },
});

child.on('exit', (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
  }
  process.exit(code ?? 0);
});
