import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { RouterProvider } from "@tanstack/react-router"
import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { router } from "./router"
import "@patternfly/react-core/dist/styles/base.css"
import "@patternfly/chatbot/dist/css/main.css"
import "./styles.css"

const queryClient = new QueryClient()

const rootElement = document.getElementById("root")
if (!rootElement) throw new Error("missing #root element")

createRoot(rootElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)
