// From the kit: npx remotion still evals/punctuation.tsx Punctuation out/punctuation.png
import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { Words } from '../src/kit/type';

const examples = [
  ['«تحديث', '؟»'], ['「成片', '。」'], ['字幕，字幕', '？！'], ['𠮷野', '、'],
  ['API،v2', '،'], ['Now', '!'], ['100%', ''], ['C#', ''],
];
const Row = ({ word, tail }: { word: string; tail: string }) => {
  const row = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    for (const cell of Array.from(row.current!.children)) {
      const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
      let tinted = '';
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (getComputedStyle(node.parentElement!).color === 'rgb(255, 0, 0)') tinted += node.textContent;
      }
      const expected = cell.hasAttribute('data-tint') ? word + tail : word;
      if (cell.textContent !== word + tail || tinted !== expected) {
        throw new Error(`${cell.getAttribute('data-mode')} tinted "${tinted}" instead of "${expected}"`);
      }
    }
  }, [word, tail]);
  return <div ref={row} style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 320px)', height: 64 }}>
    {(['word', 'char'] as const).map(by => [false, true].map(tint =>
      <div key={by + tint} data-mode={by} data-tint={tint || undefined}>
        <Words text={word + tail} arrive="cut" by={by} gap={0} accent={[word]}
          accentStyle={{ color: 'red' }} tintPunctuation={tint} />
      </div>))}
  </div>;
};
const Punctuation = () => <div style={{ background: 'white', color: 'black', font: '36px sans-serif' }}>
  {examples.map(([word, tail]) => <Row key={word} word={word} tail={tail} />)}
</div>;
registerRoot(() => <Composition id="Punctuation" component={Punctuation} width={1280}
  height={64 * examples.length} fps={30} durationInFrames={1} />);
