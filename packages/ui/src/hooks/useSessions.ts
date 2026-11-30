import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { deleteSession, fetchSessions } from "../services/api"

const SESSIONS_POLL_INTERVAL_MS = 15_000
const SESSIONS_RETRY_COUNT = 1

/** Conversation list for the history sidebar, with delete support. */
export function useSessions() {
  const queryClient = useQueryClient()
  const query = useQuery({
    queryKey: ["sessions"],
    queryFn: fetchSessions,
    refetchInterval: SESSIONS_POLL_INTERVAL_MS,
    retry: SESSIONS_RETRY_COUNT,
  })
  const remove = useMutation({
    mutationFn: deleteSession,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["sessions"] }),
  })
  return { sessions: query.data ?? [], isLoading: query.isLoading, remove }
}
