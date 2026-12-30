/** Intent: Send one request to the API. */

const UNREACHABLE_MESSAGE = "The API cannot be reached. Check that it runs, then try again."

/** The body of an error answer. */
type ErrorBody = {
  code: string
  message: string
  details?: Record<string, string>
}

/** A call that did not work, with a fixed code and a message for the person. */
export class ApiError extends Error {
  readonly code: string
  readonly details: Record<string, string>

  /** Keep the code, the message, and the reasons for each wrong field. */
  constructor(code: string, message: string, details: Record<string, string> = {}) {
    super(message)
    this.name = "ApiError"
    this.code = code
    this.details = details
  }
}

/** Make the error for an API that gives no usable answer. */
function unreachable(): ApiError {
  return new ApiError("api.unreachable", UNREACHABLE_MESSAGE)
}

/** Tell if a JSON value is the body of an error answer. */
function isErrorBody(body: unknown): body is ErrorBody {
  return (
    typeof body === "object" &&
    body !== null &&
    "code" in body &&
    typeof body.code === "string" &&
    "message" in body &&
    typeof body.message === "string"
  )
}

/** Call the API and give the JSON of its answer. Throws ApiError when it does not work. */
export async function request<Answer>(
  path: string,
  options: { method?: "GET" | "POST" | "PUT" | "DELETE"; body?: object } = {},
): Promise<Answer> {
  let response: Response
  let body: unknown
  try {
    response = await fetch(path, {
      method: options.method ?? "GET",
      headers: options.body && { "Content-Type": "application/json" },
      body: options.body && JSON.stringify(options.body),
    })
    // Why: a delete answers 204, which has no body.
    body = response.status === 204 ? undefined : await response.json()
  } catch {
    // Why: no connection, or a body that is not JSON, such as the empty 500 of the Vite proxy.
    throw unreachable()
  }
  if (response.ok) return body as Answer
  if (isErrorBody(body)) throw new ApiError(body.code, body.message, body.details)
  throw unreachable()
}
