import React from 'react';
import { Composition } from 'remotion';
import { SudutLorongSunyi } from './compositions/SudutLorongSunyi';
import { loadLocalFonts } from './lib/loadFonts';
import { HEIGHT, WIDTH } from './lib/theme';
import './styles.css';
import { EpisodeProps } from './types';

loadLocalFonts();

const defaultProps: EpisodeProps = {
  id: 'ep07-gunungsalak',
  title: 'Misteri Gunung Salak',
  format: 'standard',
  label: 'FAKTA × LEGENDA',
  maxDurationSec: 75,
  audio: {
    voice: 'Algenib',
    model: 'gemini-3.1-flash-tts-preview',
    finalAudioPath: '',
  },
  sources: [],
  scenes: [
    {
      id: 'hook',
      type: 'hook',
      photo: 'hutan-kabut.jpg',
      headline: [
        { text: 'TIDAK TINGGI.', accent: false, size: 102 },
        { text: 'CUMA 2.211 METER.', accent: true, size: 102 },
      ],
      subline: 'Kenapa gunung ini menyimpan daftar\npanjang orang hilang — bahkan pesawat jatuh?',
      narration: 'Kenapa gunung ini menyimpan daftar panjang orang hilang?',
    },
  ],
  closing: {
    mode: 'poll',
    question: 'KENAPA GUNUNG SALAK',
    questionAccent: 'SERING MENELAN KORBAN?',
    options: [
      'Cuaca & kabut ekstrem',
      'Gas beracun kawah',
      'Medan & jalur rumit',
      'Misteri penunggu gunung',
    ],
    ctaText: 'Pilih nomornya di komentar, dan ikuti Sudut Lorong Sunyi.',
  },
  timings: {
    fps: 30,
    totalSec: 5,
    scenes: [{ id: 'hook', startSec: 0, durationSec: 5, voDurationSec: 4.5 }],
  },
  captions: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="SudutLorongSunyi"
      component={SudutLorongSunyi}
      durationInFrames={150}
      fps={30}
      width={WIDTH}
      height={HEIGHT}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => {
        const ep = props as EpisodeProps;
        const fps = ep.timings?.fps || 30;
        const totalSec = ep.timings?.totalSec || 5;
        return {
          fps,
          durationInFrames: Math.max(30, Math.round(totalSec * fps)),
        };
      }}
    />
  );
};
