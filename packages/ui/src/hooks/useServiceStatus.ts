import { useQuery } from "@tanstack/react-query"
import { fetchServiceStatus } from "../services/api"

const STATUS_POLL_INTERVAL_MS = 15_000
const STATUS_RETRY_COUNT = 1

/** Live service statuses from the BFF's dependency probes (GET /api/status). */
export function useServiceStatus() {
  return useQuery({
    queryKey: ["service-status"],
    queryFn: fetchServiceStatus,
    refetchInterval: STATUS_POLL_INTERVAL_MS,
    retry: STATUS_RETRY_COUNT,
  })
}
