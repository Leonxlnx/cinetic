// From the kit: npx remotion still evals/typing.tsx Typing out/typing.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { typingTimes, useTyped } from '../src/kit/type';
import { CaretFollow } from '../src/kit/library/type/CaretFollow';
import { headColour, TypeHead } from '../src/kit/library/type/TypeHead';
import { InkTyped } from '../src/kit/library/ui/_shared';

// The first character occupies two UTF-16 code units but only one measured box.
const text = '𠮷野 AI';
const keys = typingTimes(text, 0);
const burst = (line: string, prefix: string) => typingTimes(line, 0, 30, 17, 3, prefix);
if (keys.join() !== typingTimes('吉野 AI', 0).join() || burst(text, '𠮷').join() !== burst('吉野 AI', '吉').join()) {
  throw new Error('Changing one Han character added a keystroke');
}

// Once 野 lands, the first word must cool at the same time in both spellings.
const colors = { by: 'word' as const, hold: 0, settle: 1, accent: '#7FAAFF', ink: '#FFFFFF' };
const firstWord = (line: string) => headColour(keys[1] + 1, 0, line, keys, colors);
if (firstWord(text) !== firstWord('吉野 AI')) throw new Error('TypeHead missed the first word boundary');

const Check = ({ expected }: { expected: string }) => {
  const { shown, done, keyFrames } = useTyped(text, 0);
  const ink = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    const chars = Array.from(expected);
    const spans = Array.from(ink.current!.children, (span) => span.textContent);
    if (spans.length !== chars.length || chars.some((char, i) => spans[i] !== char)) {
      throw new Error(`InkTyped expected ${JSON.stringify(chars)}, got ${JSON.stringify(spans)}`);
    }
  }, [expected]);
  if (shown !== expected || done !== (expected === text) || keyFrames.join() !== keys.join()) {
    throw new Error(`Expected ${expected}, got ${shown} at keys ${keyFrames}`);
  }
  return (
    <div ref={ink} style={{ flex: 1, textAlign: 'center', whiteSpace: 'pre' }}>
      <InkTyped text={text} times={keys} color="#FFFFFF" born="#7FAAFF" />
    </div>
  );
};

const Typing = () => (
  <div style={{ background: '#17181c', flex: 1 }}>
    <div style={{ display: 'flex', position: 'absolute', bottom: 20, width: '100%', font: '24px sans-serif' }}>
      {keys.map((frame, i) => (
        <Freeze key={i} frame={frame}>
          <Check expected={Array.from(text).slice(0, i + 1).join('')} />
        </Freeze>
      ))}
    </div>
    <Freeze frame={90}>
      <TypeHead text={text} typed={1} by="word" caret size={56} y={80} color="#FFFFFF" />
      <CaretFollow text={text} accentFrom={1} size={56} y={210} />
    </Freeze>
  </div>
);

registerRoot(() => <Composition id="Typing" component={Typing} width={640} height={352} fps={30} durationInFrames={100} />);
