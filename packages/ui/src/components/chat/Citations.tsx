import { Card, CardBody, CardHeader, CardTitle } from "@patternfly/react-core"
import type { Citation } from "../../services/api"

/** Retrieved-runbook citations attached to an assistant message, as numbered reference notes. */
export function Citations({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null
  return (
    <div className="citations" aria-label="Citations">
      {citations.map((citation, index) => (
        <Card key={`${citation.file_id}-${index}`} isCompact className="citation-card">
          <CardHeader className="citation-header">
            <span className="citation-index" aria-hidden="true">
              {index + 1}
            </span>
            <CardTitle className="citation-filename">
              {citation.filename ?? citation.file_id}
            </CardTitle>
          </CardHeader>
          {citation.quote ? <CardBody>{citation.quote}</CardBody> : null}
        </Card>
      ))}
    </div>
  )
}
