import { access, readFile, readdir } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';

const LEGACY_REQUIRED_FILES = ['strudel.html', 'main.scd', 'export_wav.scd', 'main.csd', 'score.mid'];

const RENDERER_FILES = {
  python_dsp: ['score.json'],
  samples: ['score.json'],
  tone: ['score.json'],
  fluidsynth: ['score.mid'],
  strudel: ['strudel.html'],
  supercollider: ['main.scd', 'export_wav.scd'],
  csound: ['main.csd'],
};

const requestedProjects = process.argv.slice(2);
let projectNames = requestedProjects;
if (!projectNames.length) {
  const directories = (await readdir('.', { withFileTypes: true }))
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name);
  const candidates = await Promise.all(directories.map(async (name) => {
    try {
      await access(path.join(name, 'project.json'));
      return name;
    } catch {
      return null;
    }
  }));
  projectNames = candidates.filter(Boolean).sort();
}

if (!projectNames.length) throw new Error('No projects with project.json found');

async function validateScoreJson(projectName, scorePath, config) {
  const score = JSON.parse(await readFile(scorePath, 'utf8'));
  for (const field of ['tempoBpm', 'renderDurationSeconds']) {
    if (!Number.isFinite(score[field]) || score[field] <= 0) {
      throw new Error(`${projectName}/score.json: ${field} must be a positive number`);
    }
  }
  if (Math.abs(score.tempoBpm - config.tempoBpm) > 1e-6) {
    throw new Error(`${projectName}/score.json tempoBpm (${score.tempoBpm}) differs from project.json (${config.tempoBpm})`);
  }
  if (!Array.isArray(score.voices) || !score.voices.length) {
    throw new Error(`${projectName}/score.json must contain a non-empty voices array`);
  }
  let noteCount = 0;
  for (const voice of score.voices) {
    if (!voice.name || !Array.isArray(voice.notes)) {
      throw new Error(`${projectName}/score.json: each voice must have name and notes[]`);
    }
    for (const note of voice.notes) {
      if (!Number.isFinite(note.time) || note.time < 0 || !Number.isFinite(note.duration) || note.duration <= 0) {
        throw new Error(`${projectName}/score.json (${voice.name}): invalid note timing`);
      }
      if (!Number.isInteger(note.note) || note.note < 0 || note.note > 127) {
        throw new Error(`${projectName}/score.json (${voice.name}): invalid MIDI note ${note.note}`);
      }
      if (!Number.isFinite(note.amp) || note.amp <= 0) {
        throw new Error(`${projectName}/score.json (${voice.name}): invalid amp ${note.amp}`);
      }
      noteCount++;
    }
  }
  if (!noteCount) throw new Error(`${projectName}/score.json has no notes`);
}

for (const projectName of projectNames) {
  if (!/^[A-Za-z0-9_]+$/.test(projectName)) throw new Error(`Invalid project name: ${projectName}`);
  const projectDir = path.resolve(projectName);
  const config = JSON.parse(await readFile(path.join(projectDir, 'project.json'), 'utf8'));
  for (const field of ['name', 'tempoBpm', 'renderDurationSeconds', 'smokeDurationSeconds']) {
    if (!(field in config)) throw new Error(`${projectName}/project.json is missing ${field}`);
  }
  for (const field of ['tempoBpm', 'renderDurationSeconds', 'smokeDurationSeconds']) {
    if (!Number.isFinite(config[field]) || config[field] <= 0) {
      throw new Error(`${projectName}/project.json ${field} must be a positive number`);
    }
  }
  if (config.smokeDurationSeconds > config.renderDurationSeconds) {
    throw new Error(`${projectName}: smoke duration exceeds render duration`);
  }

  let requiredFiles;
  if ('renderers' in config) {
    if (!Array.isArray(config.renderers) || !config.renderers.length) {
      throw new Error(`${projectName}/project.json renderers must be a non-empty array`);
    }
    const fileSet = new Set();
    for (const renderer of config.renderers) {
      if (!(renderer in RENDERER_FILES)) {
        throw new Error(`${projectName}/project.json: unknown renderer "${renderer}"`);
      }
      for (const file of RENDERER_FILES[renderer]) fileSet.add(file);
    }
    requiredFiles = [...fileSet];
  } else {
    requiredFiles = LEGACY_REQUIRED_FILES;
  }

  await Promise.all(requiredFiles.map((file) => access(path.join(projectDir, file))));
  if (requiredFiles.includes('score.json')) {
    await validateScoreJson(projectName, path.join(projectDir, 'score.json'), config);
  }
  const label = config.renderers ? config.renderers.join(', ') : 'legacy-4';
  console.log(`Validated ${projectName} (${config.renderDurationSeconds}s; ${label})`);
}
