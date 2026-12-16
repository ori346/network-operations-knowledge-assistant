import type { Citation } from "../../services/api"

/**
 * Citation numbering shared by the inline `[n]` anchors and the citation
 * cards.
 *
 * The BFF numbers inline anchors per unique `file_id` (first appearance in
 * the answer text), while the cards are numbered per `(file_id, quote)`
 * pair. When one file is cited with several quotes the two numberings
 * disagree, so the UI re-indexes the inline anchors to match the cards.
 */

const ANCHOR_PATTERN = /\[(\d+)\]/g

/**
 * Suffix distinguishing an inline `[n]` no citation card claims. Without it
 * an unclaimed anchor renders byte-identical to a valid card reference and
 * every reader binds it to the nearest card — silent misattribution
 * (APPENG-7272, e.g. `file-b` card 1 reached via the orphaned anchor `[1]`).
 */
const UNCLAIMED_ANCHOR_MARK = "†"

/** Drop duplicate citations (same file_id and quote), keeping first-seen order. */
export function uniqueCitations(citations: Citation[]): Citation[] {
  const seen = new Set<string>()
  const unique: Citation[] = []
  for (const citation of citations) {
    const key = `${citation.file_id}\u0000${citation.quote ?? ""}`
    if (seen.has(key)) continue
    seen.add(key)
    unique.push(citation)
  }
  return unique
}

/**
 * Rewrite inline `[n]` anchors in an assistant message so each anchor
 * points at the number of the first citation card for that file.
 *
 * When the BFF transmits the anchor it stamped per citation (the
 * `anchor` field), each anchor `n` binds to the first card of the file
 * with that anchor; an anchor no card claims — a marker-stamped file
 * whose annotation never arrived — keeps its number with a dagger
 * suffix (`[n]†`) instead of shifting onto the next card or silently
 * passing as a valid reference. Legacy citations without `anchor` fall
 * back to file order: anchor `n` refers to the n-th distinct file in
 * the citation list (the BFF sorts citations into anchor order).
 */
export function reindexCitationAnchors(content: string, citations: Citation[]): string {
  // Only cited cards take numbers; "may also relate" cards must not shift
  // the numbering inline [n] anchors bind to.
  const unique = uniqueCitations(citations.filter((citation) => !citation.consulted))
  if (unique.length === 0) return content

  const firstCardByFile = new Map<string, number>()
  const firstCardByAnchor = new Map<number, number>()
  unique.forEach((citation, index) => {
    if (!firstCardByFile.has(citation.file_id)) {
      firstCardByFile.set(citation.file_id, index + 1)
    }
    // One card per source runbook: every anchor stamped for any of its
    // chunks binds to that card (older payloads carry a single anchor).
    const anchors =
      citation.anchors?.length ? citation.anchors : citation.anchor != null ? [citation.anchor] : []
    for (const anchor of anchors) {
      if (!firstCardByAnchor.has(anchor)) {
        firstCardByAnchor.set(anchor, index + 1)
      }
    }
  })

  // Anchor mode is keyed off the presence of the `anchor` field, not off a
  // non-null value: the new BFF always sets the key (null for orphans), so a
  // list of all-orphan citations must still anchor-bind and leave stamped
  // markers untouched. Legacy stored sessions omit the field entirely and
  // keep the positional fallback.
  const fileOrder = [...firstCardByFile.keys()]
  const useAnchors = unique.some(
    (citation) => citation.anchor !== undefined || citation.anchors !== undefined
  )
  return content.replace(ANCHOR_PATTERN, (anchor, digits: string) => {
    const fileIndex = Number(digits)
    if (useAnchors) {
      const card = firstCardByAnchor.get(fileIndex)
      // An anchor no card claims keeps its number but is dagged so it cannot
      // be mistaken for a live reference to the card that bears that number.
      return card === undefined ? `[${fileIndex}]${UNCLAIMED_ANCHOR_MARK}` : `[${card}]`
    }
    if (fileIndex < 1 || fileIndex > fileOrder.length) return anchor
    return `[${firstCardByFile.get(fileOrder[fileIndex - 1])}]`
  })
}
