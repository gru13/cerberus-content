/** Intent: Set how the page asks the API. */

import { QueryClient } from "@tanstack/react-query"

const ASK_AGAIN_MILLISECONDS = 3000

/** Make the store for all data from the API. */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        // Why: the API is on this computer, so the page also works without internet.
        networkMode: "always",
        // Why: only a failed query asks again, so the page recovers when the API starts later.
        refetchInterval: (query) =>
          query.state.status === "error" ? ASK_AGAIN_MILLISECONDS : false,
      },
      // Why: the API is on this computer, so an action must not wait for internet.
      mutations: { networkMode: "always" },
    },
  })
}
