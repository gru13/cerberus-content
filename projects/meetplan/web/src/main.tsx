/** Intent: Put the page into the HTML document. */

import { QueryClientProvider } from "@tanstack/react-query"
import { RouterProvider } from "@tanstack/react-router"
import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { createQueryClient } from "@/api/query-client"
import "@/index.css"
import { createAppRouter } from "@/router"

const queryClient = createQueryClient()
const router = createAppRouter()
const root = document.getElementById("root")

if (root) {
  createRoot(root).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </StrictMode>,
  )
}
