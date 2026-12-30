/** Intent: Place the meeting blocks of one day so that no block covers another. */

export const HOUR_PIXELS = 56
const MINUTES_PER_DAY = 1440
/** A block is at least 20 pixels high. */
export const MINUTES_MIN = (20 * 60) / HOUR_PIXELS

/** A meeting part in wall clock minutes. */
export type Span = { id: number; start: number; end: number }

/** A block: where it is drawn, and its column among the blocks beside it. */
export type Placed = {
  id: number
  top: number
  bottom: number
  column: number
  columns: number
}

/** Give the drawn top and bottom of a part, with the least height and inside the day. */
function drawn({ id, start, end }: Span): Placed {
  const top = Math.min(start, MINUTES_PER_DAY - MINUTES_MIN)
  return { id, top, bottom: Math.max(end, top + MINUTES_MIN), column: 0, columns: 1 }
}

/** Put each block of one group into the first free column, and give all the same count. */
function fillColumns(group: Placed[]): void {
  const bottoms: number[] = []
  for (const block of group) {
    const free = bottoms.findIndex((bottom) => bottom <= block.top)
    block.column = free === -1 ? bottoms.length : free
    bottoms[block.column] = block.bottom
  }
  for (const block of group) block.columns = bottoms.length
}

/**
 * Place the parts of one day.
 *
 * Functional: Blocks that overlap share the width. Blocks that only touch keep the full width.
 * Technical: Sorts by top, then longer first. A group ends where the next block starts after
 * all blocks before it.
 */
export function placeBlocks(spans: Span[]): Placed[] {
  const blocks = spans
    .map(drawn)
    .sort((one, two) => one.top - two.top || two.bottom - one.bottom || one.id - two.id)
  let group: Placed[] = []
  let groupBottom = 0
  for (const block of blocks) {
    if (block.top >= groupBottom) {
      fillColumns(group)
      group = []
    }
    group.push(block)
    groupBottom = Math.max(groupBottom, block.bottom)
  }
  fillColumns(group)
  return blocks
}
