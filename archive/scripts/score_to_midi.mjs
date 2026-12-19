import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { midiFile } from './midi.mjs';

// Convert <project>/score.json into <project>/score.mid.
// Usage: node scripts/score_to_midi.mjs [--check] <project> [project ...]

const args = process.argv.slice(2);
const checkOnly = args.includes('--check');
const projects = args.filter((arg) => arg !== '--check');

if (!projects.length) {
  console.error('Usage: node scripts/score_to_midi.mjs [--check] <project> [project ...]');
  process.exit(1);
}

const stale = [];

for (const project of projects) {
  const scorePath = path.join(project, 'score.json');
  const midiPath = path.join(project, 'score.mid');
  const score = JSON.parse(await readFile(scorePath, 'utf8'));
  const endBeat = score.renderDurationSeconds * score.tempoBpm / 60;
  const tracks = score.voices.map((voice) => ({
    name: voice.name,
    program: voice.gm ?? 0,
    pan: voice.pan ?? 0,
    percussion: Boolean(voice.percussion),
    notes: voice.notes,
  }));
  const bytes = midiFile({ bpm: score.tempoBpm, endBeat, tracks });

  if (checkOnly) {
    const current = await readFile(midiPath).catch((error) => {
      if (error.code !== 'ENOENT') throw error;
      return null;
    });
    if (!current?.equals(bytes)) stale.push(midiPath);
  } else {
    await writeFile(midiPath, bytes);
    console.log(`Wrote ${midiPath} (${tracks.length} tracks, ${score.tempoBpm} BPM)`);
  }
}

if (stale.length) {
  console.error(`MIDI files out of date: ${stale.join(', ')}`);
  process.exitCode = 1;
}
