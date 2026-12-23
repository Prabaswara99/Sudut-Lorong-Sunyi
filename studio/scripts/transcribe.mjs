import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  downloadWhisperModel,
  installWhisperCpp,
  toCaptions,
  transcribe,
} from '@remotion/install-whisper-cpp';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const STUDIO_DIR = path.resolve(__dirname, '..');
const WHISPER_DIR = path.join(STUDIO_DIR, '.whisper-cpp');
const WHISPER_VERSION = '1.5.5';

const [, , inputWav, outJson, modelArg] = process.argv;
if (!inputWav || !outJson) {
  console.error('Usage: node scripts/transcribe.mjs <input_16k.wav> <out_whisper.json> [model]');
  process.exit(1);
}

const model = modelArg || process.env.SLS_WHISPER_MODEL || 'small';

async function main() {
  await installWhisperCpp({
    to: WHISPER_DIR,
    version: WHISPER_VERSION,
    printOutput: true,
  });

  await downloadWhisperModel({
    model,
    folder: WHISPER_DIR,
    printOutput: true,
  });

  const whisperCppOutput = await transcribe({
    inputPath: path.resolve(inputWav),
    whisperPath: WHISPER_DIR,
    whisperCppVersion: WHISPER_VERSION,
    model,
    tokenLevelTimestamps: true,
    splitOnWord: true,
    language: 'id',
    printOutput: false,
  });

  const { captions } = toCaptions({ whisperCppOutput });
  fs.writeFileSync(
    path.resolve(outJson),
    JSON.stringify({ model, captions, raw: whisperCppOutput.transcription }, null, 2),
    'utf-8',
  );
  console.log(`[OK] Whisper transcription saved (${captions.length} tokens) -> ${outJson}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
