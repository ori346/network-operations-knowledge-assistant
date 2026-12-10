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
 * whose annotation never arrived — is left untouched rather than shifted
 * onto the next card. Legacy citations without `anchor` fall back to
 * file order: anchor `n` refers to the n-th distinct file in the citation
 * list (the BFF sorts citations into anchor order).
 */
export function reindexCitationAnchors(content: string, citations: Citation[]): string {
  const unique = uniqueCitations(citations)
  if (unique.length === 0) return content

  const firstCardByFile = new Map<string, number>()
  const firstCardByAnchor = new Map<number, number>()
  unique.forEach((citation, index) => {
    if (!firstCardByFile.has(citation.file_id)) {
      firstCardByFile.set(citation.file_id, index + 1)
    }
    if (citation.anchor != null && !firstCardByAnchor.has(citation.anchor)) {
      firstCardByAnchor.set(citation.anchor, index + 1)
    }
  })

  // Anchor mode is keyed off the presence of the `anchor` field, not off a
  // non-null value: the new BFF always sets the key (null for orphans), so a
  // list of all-orphan citations must still anchor-bind and leave stamped
  // markers untouched. Legacy stored sessions omit the field entirely and
  // keep the positional fallback.
  const fileOrder = [...firstCardByFile.keys()]
  const useAnchors = unique.some((citation) => citation.anchor !== undefined)
  return content.replace(ANCHOR_PATTERN, (anchor, digits: string) => {
    const fileIndex = Number(digits)
    if (useAnchors) {
      const card = firstCardByAnchor.get(fileIndex)
      return card === undefined ? anchor : `[${card}]`
    }
    if (fileIndex < 1 || fileIndex > fileOrder.length) return anchor
    return `[${firstCardByFile.get(fileOrder[fileIndex - 1])}]`
  })
}
