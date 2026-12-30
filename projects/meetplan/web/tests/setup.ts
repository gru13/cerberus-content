/** Intent: Prepare each test file: extra checks, and an empty page after each test. */

import "@testing-library/jest-dom/vitest"
import { cleanup } from "@testing-library/react"
import { afterEach } from "vitest"

afterEach(cleanup)
