const { spawnSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

function inspectPython(candidate) {
  const script = [
    'import json, platform, sys',
    'print(json.dumps({"version": sys.version_info[:3], "machine": platform.machine(), "executable": sys.executable}))',
  ].join('; ');

  const result = spawnSync(candidate, ['-c', script], { encoding: 'utf8' });
  if (result.status !== 0) {
    return null;
  }

  try {
    const info = JSON.parse(result.stdout.trim());
    const [major, minor] = info.version;
    const supportedVersion = major === 3 && minor >= 10 && minor <= 12;
    const nativeAppleSilicon = process.platform !== 'darwin'
      || process.arch !== 'arm64'
      || info.machine === 'arm64';

    return {
      ...info,
      candidate,
      supported: supportedVersion && nativeAppleSilicon,
      reason: !supportedVersion
        ? `Python ${major}.${minor} is not supported; use Python 3.10, 3.11, or 3.12.`
        : !nativeAppleSilicon
          ? `Python reports ${info.machine}; use a native arm64 Python on Apple Silicon.`
          : '',
    };
  } catch {
    return null;
  }
}

function getPythonCandidates(rootDir, backendDir) {
  const venvPython = process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python';
  const candidates = [
    process.env.CUTSCRIPT_PYTHON,
    process.env.PYTHON,
    path.join(rootDir, '.venv', venvPython),
    path.join(backendDir, '.venv', venvPython),
    process.platform === 'win32' ? 'python' : 'python3.10',
    process.platform === 'win32' ? 'py' : 'python3.11',
    'python3.12',
    'python3',
    'python',
  ];

  return [...new Set(candidates.filter(Boolean))];
}

function resolvePython(rootDir, backendDir) {
  const inspected = getPythonCandidates(rootDir, backendDir).map(inspectPython).filter(Boolean);
  const supported = inspected.find((info) => info.supported);
  if (supported) {
    return supported;
  }

  const details = inspected.length
    ? inspected.map((info) => `- ${info.candidate}: ${info.reason || 'not usable'}`).join('\n')
    : 'No Python executable was found.';

  throw new Error(
    `CutScript needs a native Python 3.10-3.12 environment for the backend.\n${details}\n\n` +
    'Run `npm run setup:mac`, or set CUTSCRIPT_PYTHON=/path/to/python.'
  );
}

function ensureMatplotlibConfigDir() {
  const mplConfigDir = process.env.MPLCONFIGDIR || path.join(os.tmpdir(), 'cutscript-matplotlib');
  fs.mkdirSync(mplConfigDir, { recursive: true });
  return mplConfigDir;
}

module.exports = {
  ensureMatplotlibConfigDir,
  resolvePython,
};
