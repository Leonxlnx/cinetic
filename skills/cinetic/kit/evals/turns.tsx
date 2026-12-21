// Portrait shots on one sheet. Pink shows any gap between the two shots.
import React from 'react';
import { AbsoluteFill, Composition, Freeze, registerRoot, Sequence } from 'remotion';
import { Iris, Push } from '../src/kit/turns';

const from = <AbsoluteFill style={{ background: 'red' }} />;
const to = <AbsoluteFill style={{ background: 'blue' }} />;
const props = { start: 0, dur: 20, from, to };
const center = [
  ...(['left', 'right', 'up', 'down'] as const).map(dir => <Push {...props} dir={dir} smear={0} />),
  <Iris {...props} />,
  <Iris {...props} shape="rounded" />,
];
const corner = [
  <Iris {...props} x={0} y={0} />,
  <Iris {...props} shape="rounded" x={0} y={0} />,
];
const panels = [...center, ...corner, ...corner];

const Turns = () => (
  <AbsoluteFill style={{ flexDirection: 'row', background: 'hotpink' }}>
    {panels.map((panel, i) => (
      <div key={i} style={{ position: 'relative', width: 180, height: 320, overflow: 'hidden' }}>
        <Sequence layout="none" width={180} height={320}>
          <Freeze frame={i < center.length + corner.length ? 10 : 19}>{panel}</Freeze>
        </Sequence>
      </div>
    ))}
  </AbsoluteFill>
);

registerRoot(() => <Composition id="Turns" component={Turns} width={180 * panels.length} height={320} durationInFrames={21} fps={30} />);
