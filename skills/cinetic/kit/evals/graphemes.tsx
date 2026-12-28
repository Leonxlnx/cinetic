// From the kit: npx remotion still evals/graphemes.tsx Graphemes out/graphemes.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { Words } from '../src/kit/type';

// Two visible characters and one closing mark, timed explicitly.
const rows = [
  ['か\u3099', 'く', '。'], ['葛\u{E0100}', '野', '、'], ['น้ำ', 'ดี', '！'],
  ['한', '글', '.'], ['👩🏽‍💻', 'A', '!'], ['𠮷', '野', '。'], ['A', 'I', '.'],
];
const Cell = ({ parts, frame }: { parts: string[]; frame: number }) => {
  const ref = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    const units = Array.from(ref.current!.querySelectorAll('span')).filter((s) => s.style.opacity === '1');
    const visible = units.map((s) => s.textContent);
    const expected = parts.slice(0, 1 + Math.floor(frame / 10));
    if (JSON.stringify(visible) !== JSON.stringify(expected)) {
      throw new Error(`Frame ${frame}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(visible)}`);
    }
    for (const [i, unit] of units.entries()) {
      const ink = getComputedStyle(unit.firstElementChild ?? unit).color;
      if (ink !== (i < 2 ? 'rgb(0, 85, 255)' : 'rgb(0, 0, 0)')) throw new Error(`Wrong colour on ${visible[i]}`);
    }
  }, [parts, frame]);
  const text = parts.join('');
  return <div ref={ref} style={{ width: 208 }}>
    <Freeze frame={frame}>
      <Words text={text} by="char" times={[0, 10, 20]} arrive="cut"
        accent={[text]} accentStyle={{ color: '#0055ff' }} style={{ color: '#000' }} />
    </Freeze>
  </div>;
};
const Graphemes = () => (
  <div style={{ background: 'white', flex: 1, font: '42px sans-serif' }}>
    {rows.map((parts) => <div key={parts[0]} style={{ display: 'flex', height: 72 }}>
      {[0, 9, 10, 19, 20].map((frame) => <Cell key={frame} parts={parts} frame={frame} />)}
    </div>)}
  </div>
);
registerRoot(() => <Composition id="Graphemes" component={Graphemes}
  width={1040} height={rows.length * 72} fps={30} durationInFrames={21} />);
