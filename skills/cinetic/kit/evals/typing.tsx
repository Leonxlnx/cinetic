// From the kit: npx remotion still evals/typing.tsx Typing out/typing.png
import React from 'react';
import { Composition, Freeze, registerRoot } from 'remotion';
import { typingTimes, useTyped } from '../src/kit/type';
import { CaretFollow } from '../src/kit/library/type/CaretFollow';
import { TypeHead } from '../src/kit/library/type/TypeHead';

// The first character occupies two UTF-16 code units but only one measured box.
const text = '𠮷野 AI';
const keys = typingTimes(text, 0);
const burst = (line: string, prefix: string) => typingTimes(line, 0, 30, 17, 3, prefix);
if (keys.join() !== typingTimes('吉野 AI', 0).join() || burst(text, '𠮷').join() !== burst('吉野 AI', '吉').join()) {
  throw new Error('Changing one Han character added a keystroke');
}

const Check = ({ expected }: { expected: string }) => {
  const { shown, done, keyFrames } = useTyped(text, 0);
  if (shown !== expected || done !== (expected === text) || keyFrames.join() !== keys.join()) {
    throw new Error(`Expected ${expected}, got ${shown} at keys ${keyFrames}`);
  }
  return null;
};

const Typing = () => (
  <div style={{ background: '#17181c', flex: 1 }}>
    {keys.map((frame, i) => (
      <Freeze key={i} frame={frame}>
        <Check expected={Array.from(text).slice(0, i + 1).join('')} />
      </Freeze>
    ))}
    <Freeze frame={90}>
      <TypeHead text={text} typed={1} by="word" caret size={56} y={80} color="#FFFFFF" />
      <CaretFollow text={text} accentFrom={1} size={56} y={210} />
    </Freeze>
  </div>
);

registerRoot(() => <Composition id="Typing" component={Typing} width={640} height={288} fps={30} durationInFrames={100} />);
