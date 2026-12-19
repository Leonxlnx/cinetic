// Only a letter needs its word kept intact. Script-specific digits, marks and punctuation
// must not turn off character timing for the rest of a token (for example, "API،").
const cursiveLetter = /(?=\p{L})(?:\p{Script=Arabic}|\p{Script=Syriac}|\p{Script=Mandaic}|\p{Script=Nko})/u;

export const hasCursiveLetter = (text: string) => cursiveLetter.test(text);
