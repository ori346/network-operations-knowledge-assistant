import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import type { Citation } from "../../services/api"
import { Citations } from "./Citations"

/** One file cited with two quotes plus a second file — the desync fixture. */
const MULTI_QUOTE: Citation[] = [
  { file_id: "file-a", filename: "bgp-flap-recovery.md", quote: "quote A1", score: 0.87 },
  { file_id: "file-a", filename: "bgp-flap-recovery.md", quote: "quote A2", score: 0.42 },
  { file_id: "file-b", filename: "amf-registration.md", quote: "quote B1", score: null },
]

function citationIndexes(container: HTMLElement): string[] {
  return [...container.querySelectorAll(".citation-index")].map((node) => node.textContent)
}

describe("Citations", () => {
  it("numbers one card per (file_id, quote) pair", () => {
    const duplicated = [...MULTI_QUOTE, MULTI_QUOTE[1]]
    const { container } = render(<Citations citations={duplicated} />)

    // Cards are keyed by (file_id, quote), so the duplicate quote-A2 card
    // collapses and numbering stays 1, 2, 3 — matching the re-indexed
    // inline [n] anchors.
    expect(citationIndexes(container)).toEqual(["1", "2", "3"])
    expect(screen.getAllByText("bgp-flap-recovery.md")).toHaveLength(2)
    expect(screen.getByText("amf-registration.md")).toBeInTheDocument()
  })

  it("renders a relevance score badge when the backend supplies a score", () => {
    render(<Citations citations={MULTI_QUOTE} />)

    expect(screen.getByText("relevance 0.87")).toBeInTheDocument()
    expect(screen.getByText("relevance 0.42")).toBeInTheDocument()
  })

  it("omits the score badge when no score is present", () => {
    render(<Citations citations={MULTI_QUOTE} />)

    // file-b's citation has score null — no badge for it.
    const badges = screen.getAllByText(/relevance /)
    expect(badges).toHaveLength(2)
  })

  it("renders nothing without citations", () => {
    const { container } = render(<Citations citations={[]} />)
    expect(container).toBeEmptyDOMElement()
  })

  it("renders consulted files in a hedged group without citation numbers", () => {
    const mixed: Citation[] = [
      { file_id: "file-a", filename: "amf-registration.md", quote: "quote A", score: 0.9 },
      {
        file_id: "file-b",
        filename: "mpls-lsp-congestion.md",
        quote: "quote B",
        score: 0.8,
        consulted: true,
      },
    ]
    const { container } = render(<Citations citations={mixed} />)

    // Only the cited file takes a number; the consulted file renders under
    // the hedged heading with a "may relate" badge instead.
    expect(citationIndexes(container)).toEqual(["1"])
    expect(screen.getByText("Sources that may also relate")).toBeInTheDocument()
    expect(screen.getByText("may relate")).toBeInTheDocument()
    expect(screen.getByText("mpls-lsp-congestion.md")).toBeInTheDocument()
  })
})
