// From the kit: npx remotion still evals/typing.tsx Typing out/typing.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { typingTimes, useTyped } from '../src/kit/type';
import { CaretFollow } from '../src/kit/library/type/CaretFollow';
import { headColour, TypeHead } from '../src/kit/library/type/TypeHead';
import { CaretCam, caretTimes } from '../src/kit/library/camera/CaretCam';
import { DotRing } from '../src/kit/library/objects/DotRing';
import { HandleGather } from '../src/kit/library/ui/HandleGather';
import { StickyType } from '../src/kit/library/ui/StickyType';
import { InkTyped, lookDark } from '../src/kit/library/ui/_shared';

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

// Freeze each piece on its first key. DotRing reserves space for the hidden suffix.
const cameraKeys = caretTimes(text, 0);
const FirstKey = () => {
  const row = React.useRef<HTMLDivElement>(null);
  const L = lookDark();
  React.useLayoutEffect(() => {
    const shown = Array.from(row.current!.children, (cell) => (cell as HTMLElement).innerText);
    if (shown.some((s) => s !== '𠮷')) throw new Error(`Incomplete first character: ${JSON.stringify(shown)}`);
    if (cameraKeys.join() !== caretTimes('吉野 AI', 0).join()) throw new Error('CaretCam added a keystroke');
  }, []);
  return (
    <div ref={row} style={{ position: 'absolute', inset: 0, clipPath: 'inset(340px 0 0)' }}>
      <div><Freeze frame={cameraKeys[0]}><CaretCam text={text} at={0} x={116} y={380} w={180} wideSize={24} /></Freeze></div>
      <div><Freeze frame={3}><StickyType L={L} text={text} at={0} x={300} y={380} size={24} color={L.accent} /></Freeze></div>
      <div><Freeze frame={26}><DotRing label="𠮷" x={431} y={384} radius={0.08} /></Freeze></div>
      <div><Freeze frame={2}><HandleGather L={L} text={text} at={0} x={550} y={380} size={24} /></Freeze></div>
    </div>
  );
};

const Typing = () => (
  <div style={{ background: '#17181c', flex: 1 }}>
    <FirstKey />
    <div style={{ display: 'flex', position: 'absolute', top: 296, width: '100%', font: '24px sans-serif' }}>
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

registerRoot(() => <Composition id="Typing" component={Typing} width={640} height={432} fps={30} durationInFrames={100} />);
