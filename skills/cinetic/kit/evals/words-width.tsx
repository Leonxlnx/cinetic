// From the kit: npx remotion still evals/words-width.tsx Width out/width.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { Words } from '../src/kit/type';

const width = 212;
const rowHeight = 184;
const samples = [
  '一句話，變成一部片。', '一鍵AI剪輯，立即成片。', '「字幕」をかく。', 'CineticStudio', '「Remotion」上线了。',
  '開始「OpenAPI」剪輯', '先試用「AI」', '「OpenAPI」（新版）',
  '试试“AI Assistant”，然后继续', '用“ZipDrive-X Max”',
  '试试“H.264”，然后继续', '使用“Wi-Fi”版本', '“StudioPro3.1”完成',
  '「OpenAPI」!', '「USB-C」!', '「OpenAPI」，下一步', '《VideoX》，下一步', '使用“FFmpeg”版本', '试试“Studio”，然后继续',
];

const Row = ({ text }: { text: string }) => {
  const row = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    for (const cell of Array.from(row.current!.children)) {
      const box = cell.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(cell);
      const ink = range.getBoundingClientRect();
      const lineHeight = parseFloat(getComputedStyle(cell).lineHeight);
      // Keep closing punctuation and separators in product names off the start of a row.
      const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
      let previous: number | undefined;
      // A short name should move to the next line intact instead of breaking to fill the first.
      let shortName = false;
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        for (let i = 0; i < node.textContent!.length; i++) {
          range.setStart(node, i);
          range.setEnd(node, i + 1);
          const glyph = range.getBoundingClientRect();
          const ch = node.textContent![i];
          // A preserved space at a soft wrap can hang outside the line box.
          if (ch !== ' ' && (glyph.left < box.left - 1 || glyph.right > box.right + 1)) {
            throw new Error('Character outside the title box in ' + text);
          }
          if ((/[」》，”!,.-]/u.test(ch) || shortName) && previous !== undefined && glyph.top - previous > lineHeight / 2) {
            throw new Error('Unexpected break inside the name in ' + text);
          }
          if ((ch === '「' && text.endsWith('「AI」')) || (ch === '“' && /“(?:FFmpeg|Wi-Fi)”/u.test(text))) shortName = true;
          if (ch === '”') shortName = false;
          previous = glyph.top;
        }
      }
      if (cell.textContent !== text || ink.height < lineHeight * 1.5) {
        throw new Error(`Expected ${text} to wrap inside ${width}px, got ${ink.width} × ${ink.height}`);
      }
    }
  }, [text]);
  return <div ref={row} style={{ display: 'flex', gap: 12, height: rowHeight }}>
    <Words text={text} width={width} />
    {/* The settling colour puts the final punctuation in its own span. */}
    <Words text={text} width={width} by="line" arrive="cut" born={text.endsWith('!') ? '#05f' : undefined} />
  </div>;
};

const Width = () => {
  const pair = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    const [a, b] = Array.from(pair.current!.children, el => el.getBoundingClientRect().height);
    if (!a || a !== b) throw new Error(`Height changed from ${a} to ${b} as the colour settled`);
  }, []);
  return <div style={{ width: 436, background: 'white', color: '#111', font: '40px Arial, sans-serif' }}>
    <Freeze frame={50}>{samples.map(text => <Row key={text} text={text} />)}</Freeze>
    <div ref={pair} style={{ display: 'flex', alignItems: 'start', gap: 12, fontSize: 36 }}>
      {[22, 40].map(frame => <Freeze key={frame} frame={frame}>
        <Words text="AI字幕." width={116} born="#05f" />
      </Freeze>)}
    </div>
  </div>;
};

registerRoot(() => <Composition id="Width" component={Width} width={436} height={rowHeight * samples.length + 90} fps={30} durationInFrames={60} />);
