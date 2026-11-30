import { createRootRoute, createRoute, createRouter } from "@tanstack/react-router"
import { AppLayout } from "./components/AppLayout"
import { ChatView } from "./components/chat/ChatView"
import { ServicesView } from "./components/services/ServicesView"

const rootRoute = createRootRoute({ component: AppLayout })

const chatRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: ChatView,
})

const servicesRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/services",
  component: ServicesView,
})

const routeTree = rootRoute.addChildren([chatRoute, servicesRoute])

export const router = createRouter({ routeTree })

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router
  }
}
