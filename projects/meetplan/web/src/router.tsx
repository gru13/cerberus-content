/** Intent: Connect the one address of the page to the planner. */

import { createRootRoute, createRoute, createRouter } from "@tanstack/react-router"
import type { RouterHistory } from "@tanstack/react-router"
import { parseAddress } from "@/address"
import { App } from "@/app"

/** Make the router. A test gives its own history; the browser uses the address bar. */
export function createAppRouter(history?: RouterHistory) {
  const rootRoute = createRootRoute()
  const plannerRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: "/",
    validateSearch: parseAddress,
    component: App,
  })
  return createRouter({ routeTree: rootRoute.addChildren([plannerRoute]), history })
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof createAppRouter>
  }
}
