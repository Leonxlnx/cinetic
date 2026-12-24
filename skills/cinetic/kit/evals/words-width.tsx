// From the kit: npx remotion still evals/words-width.tsx Width out/width.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { Words } from '../src/kit/type';

const width = 212;
const samples = ['一句話，變成一部片。', '一鍵AI剪輯，立即成片。', '「字幕」をかく。', 'CineticStudio'];

const Row = ({ text }: { text: string }) => {
  const row = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    for (const cell of Array.from(row.current!.children)) {
      const box = cell.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(cell);
      const ink = range.getBoundingClientRect();
      if (cell.textContent !== text || ink.left < box.left - 1 || ink.right > box.right + 1 ||
          ink.height < parseFloat(getComputedStyle(cell).lineHeight) * 1.5) {
        throw new Error(`Expected ${text} to wrap inside ${width}px, got ${ink.width} × ${ink.height}`);
      }
    }
  }, [text]);
  return <div ref={row} style={{ display: 'flex', gap: 12, height: 160 }}>
    <Words text={text} width={width} />
    <Words text={text} width={width} by="line" arrive="cut" />
  </div>;
};

const Width = () => <Freeze frame={50}>
  <div style={{ background: 'white', color: '#111', font: '40px Arial, sans-serif' }}>
    {samples.map(text => <Row key={text} text={text} />)}
  </div>
</Freeze>;

registerRoot(() => <Composition id="Width" component={Width} width={436} height={160 * samples.length} fps={30} durationInFrames={60} />);
