export class ApiError extends Error {
  constructor(status, detail) {
    super(detail || `Request failed with status ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export async function api(path, options = {}) {
  const {
    method = "GET",
    body,
    redirectOnUnauthorized = true,
  } = options;

  const headers = {};
  let fetchBody;

  if (body instanceof FormData) {
    fetchBody = body;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    fetchBody = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: fetchBody,
      credentials: "same-origin",
    });
  } catch {
    throw new ApiError(0, "Network error. Please check your connection.");
  }

  if (response.status === 204) {
    return null;
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const detail =
      data && typeof data.detail === "string"
        ? data.detail
        : data && Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg || "Invalid value").join("; ")
          : `Request failed (${response.status}).`;

    if (response.status === 401 && redirectOnUnauthorized) {
      window.location.href = "/index.html";
    }
    throw new ApiError(response.status, detail);
  }

  return data;
}
