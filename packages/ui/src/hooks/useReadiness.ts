import { useQuery } from "@tanstack/react-query"
import { fetchReadiness } from "../services/api"

const READY_POLL_INTERVAL_MS = 10_000
const READY_RETRY_COUNT = 1

export function useReadiness() {
  const query = useQuery({
    queryKey: ["readiness"],
    queryFn: fetchReadiness,
    refetchInterval: READY_POLL_INTERVAL_MS,
    retry: READY_RETRY_COUNT,
  })
  const checks = query.data?.checks ?? {}
  const unavailable = Object.entries(checks)
    .filter(([, ok]) => !ok)
    .map(([name]) => name)
  return { ...query, unavailable }
}
