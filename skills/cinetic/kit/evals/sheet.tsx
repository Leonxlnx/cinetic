// Run from the kit after npm ci. The two outer samples land on the film edges.
// node node_modules/@remotion/cli/remotion-cli.js still evals/sheet.tsx Sheet out/edges.png --props='{"film":"clock","frames":[-1,0,60,4320,5399,5400]}'
// node node_modules/@remotion/cli/remotion-cli.js still evals/sheet.tsx Sheet out/single.png --props='{"film":"clock","cols":1,"from":4320}'
import React from 'react';
import { AbsoluteFill, getInputProps, registerRoot, useCurrentFrame, useVideoConfig } from 'remotion';
import { FILMS } from '../src/films';
import { Root } from '../src/Root';

const Clock = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const clock = React.useRef<HTMLDivElement>(null);
  if (fps !== 60 || durationInFrames !== 5400) {
    throw new Error(`Unexpected film time: frame ${frame} of ${durationInFrames} at ${fps} fps`);
  }
  React.useLayoutEffect(() => {
    // Check in sheet order: a real last frame and a clamped one have different labels.
    const { frames, from = 0 } = getInputProps<{ frames?: number[]; from?: number }>();
    const i = Array.from(document.querySelectorAll('[data-clock]')).indexOf(clock.current!);
    const requested = frames?.[i] ?? from;
    const expected = Math.max(0, Math.min(5399, requested));
    const edge = requested === expected ? '' : ' (film edge)';
    const label = `${frame} · ${(frame / fps).toFixed(2)}s${edge}`;
    const labels = document.body.innerText.split('\n').filter((line) => line.includes(' · '));
    if (frame !== expected || labels[i] !== label) throw new Error(`Cell ${i}: expected frame ${expected}, saw ${frame} with label ${labels[i]}`);
  }, [frame, fps]);
  return (
    <AbsoluteFill ref={clock} data-clock="" style={{ background: 'white', justifyContent: 'center', alignItems: 'center', font: '48px monospace' }}>
      {frame} / {(frame / fps).toFixed(2)}s
    </AbsoluteFill>
  );
};

FILMS.clock = { component: Clock, fps: 60, duration: 5400, width: 540, height: 960 };
registerRoot(Root);
