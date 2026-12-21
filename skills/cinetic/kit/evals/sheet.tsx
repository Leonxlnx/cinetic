// Run from the kit after npm ci. Each label should match the time printed by the film.
// node node_modules/@remotion/cli/remotion-cli.js still evals/sheet.tsx Sheet out/pair.png --props='{"film":"clock","frames":[60,4320]}'
// node node_modules/@remotion/cli/remotion-cli.js still evals/sheet.tsx Sheet out/single.png --props='{"film":"clock","cols":1,"from":4320}'
import React from 'react';
import { AbsoluteFill, registerRoot, useCurrentFrame, useVideoConfig } from 'remotion';
import { FILMS } from '../src/films';
import { Root } from '../src/Root';

const Clock = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  if (fps !== 60 || durationInFrames !== 5400 || (frame !== 60 && frame !== 4320)) {
    throw new Error(`Unexpected film time: frame ${frame} of ${durationInFrames} at ${fps} fps`);
  }
  return (
    <AbsoluteFill style={{ background: 'white', justifyContent: 'center', alignItems: 'center', font: '48px monospace' }}>
      {frame} · {(frame / fps).toFixed(2)}s
    </AbsoluteFill>
  );
};

FILMS.clock = { component: Clock, fps: 60, duration: 5400, width: 540, height: 960 };
registerRoot(Root);
