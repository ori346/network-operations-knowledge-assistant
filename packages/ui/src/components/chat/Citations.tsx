import { Card, CardHeader, CardTitle, ExpandableSection, Label } from "@patternfly/react-core"
import type { Citation } from "../../services/api"
import { uniqueCitations } from "./citationNumbering"

/**
 * Retrieved-runbook citations attached to an assistant message, as numbered
 * reference notes. Each card is collapsed to its source filename until
 * clicked, then reveals the retrieved passage. Cards are numbered per
 * (file_id, quote) pair — the same numbering the inline `[n]` anchors are
 * re-indexed to — and show the passage relevance score when the backend
 * supplies one. Files the model never cited render in a separate "may also
 * relate" group: the search retrieved them and the answer may draw on them,
 * but they are not asserted sources.
 */
export function Citations({ citations }: { citations: Citation[] }) {
  const unique = uniqueCitations(citations)
  const cited = unique.filter((citation) => !citation.consulted)
  const consulted = unique.filter((citation) => citation.consulted)
  if (unique.length === 0) return null
  return (
    <div className="citations" aria-label="Citations">
      {cited.map((citation, index) => (
        <CitationCard key={`${citation.file_id}-${index}`} citation={citation} index={index} />
      ))}
      {consulted.length > 0 ? (
        <span className="citations-related-heading">Sources that may also relate</span>
      ) : null}
      {consulted.map((citation) => (
        <CitationCard key={`${citation.file_id}`} citation={citation} index={null} />
      ))}
    </div>
  )
}

function CitationCard({ citation, index }: { citation: Citation; index: number | null }) {
  const filename = citation.filename ?? citation.file_id
  return (
    <Card isCompact className="citation-card">
      <CardHeader className="citation-header">
        {index == null ? (
          <Label isCompact color="grey" className="citation-related">
            may relate
          </Label>
        ) : (
          <span className="citation-index" aria-hidden="true">
            {index + 1}
          </span>
        )}
        {citation.quote ? (
          <ExpandableSection
            className="citation-expander"
            toggleContent={<span className="citation-filename">{filename}</span>}
          >
            <blockquote className="citation-quote">{citation.quote}</blockquote>
          </ExpandableSection>
        ) : (
          <CardTitle className="citation-filename">{filename}</CardTitle>
        )}
        {citation.score != null ? (
          <Label isCompact color="blue" className="citation-score">
            {`relevance ${citation.score.toFixed(2)}`}
          </Label>
        ) : null}
      </CardHeader>
    </Card>
  )
}
