/** Intent: Cut a text into the parts that match the searched words and those that do not. */

export type Part = { text: string; match: boolean }

/** Give the words of a search, in small letters. */
export function wordsOf(text: string): string[] {
  return text.toLowerCase().split(/\s+/).filter(Boolean)
}

/** Give the parts of a text in order, with each found word as a matching part. */
export function markParts(text: string, words: string[]): Part[] {
  if (!words.length) return [{ text, match: false }]
  const escaped = words.map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
  // Why: with a group, `split` keeps the found words, at the odd places.
  const parts = text.split(new RegExp(`(${escaped.join("|")})`, "giu"))
  return parts
    .map((part, index) => ({ text: part, match: index % 2 === 1 }))
    .filter((part) => part.text !== "")
}
