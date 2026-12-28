// Only a letter needs its word kept intact. Script-specific digits, marks and punctuation
// must not turn off character timing for the rest of a token (for example, "API،").
const cursiveLetter = /(?=\p{L})(?:\p{Script=Arabic}|\p{Script=Syriac}|\p{Script=Mandaic}|\p{Script=Nko})/u;

export const hasCursiveLetter = (text: string) => cursiveLetter.test(text);

// Compose letters such as alef with hamza before removing optional marks.
export const accentKey = (word: string) =>
  word.toLowerCase().normalize('NFC').replace(/[\u0640\u064b-\u065f\u0670\u200c\u200d]/gu, '').replace(/[^\p{L}\p{N}]/gu, '');
