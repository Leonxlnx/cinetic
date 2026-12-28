// From the kit: npx remotion still evals/word-order.tsx Order out/order.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { Words } from '../src/kit/type';

// Compare visual order with plain text. DOM order alone misses reversed inline-blocks.
const order = (element: Element) => {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  const range = document.createRange();
  const positions: number[] = [];
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent!;
    for (let i = 0; i < text.length; i++) {
      if (text[i] === ' ') continue;
      range.setStart(node, i);
      range.setEnd(node, i + 1);
      positions.push(range.getBoundingClientRect().left);
    }
  }
  return positions.map((_, i) => i).sort((a, b) => positions[a] - positions[b]).join(',');
};

const lines = ['واحد اثنان ثلاثة', 'احفظ API 42 الآن', 'نص 中文 AI جديد', 'تحديث 123 متاح',
  'API جاهز الآن', 'مرحبا، بك هنا', '中文 AI 成片', 'One two three'];
const Row = ({ text }: { text: string }) => {
  const row = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    const [reference, ...animated] = Array.from(row.current!.children);
    for (const cell of animated) {
      if (cell.textContent !== text || order(cell) !== order(reference)) {
        throw new Error(`${cell.getAttribute('data-mode')} changed the visual order of ${text}`);
      }
    }
  }, [text]);
  return <div ref={row} style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 480px)', height: 72 }}>
    <div dir="auto" style={{ textAlign: 'center', whiteSpace: 'nowrap', lineHeight: 1.04 }}>{text}</div>
    {(['word', 'char'] as const).map((by) => <div key={by} data-mode={by}>
      <Words text={text} by={by} accent={['مرحبا']} accentStyle={{ color: 'teal' }} />
    </div>)}
  </div>;
};

const Order = () => <Freeze frame={80}>
  <div style={{ width: '100%', background: 'white', font: '36px Arial, sans-serif' }}>
    {lines.map((text) => <Row key={text} text={text} />)}
  </div>
</Freeze>;

registerRoot(() => <Composition id="Order" component={Order} width={1440} height={576} fps={30} durationInFrames={90} />);
