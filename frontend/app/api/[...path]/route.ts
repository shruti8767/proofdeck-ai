import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

async function forward(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const segments = (await context.params).path;
  const isSchema = segments.length === 1 && segments[0] === "openapi.json";
  if (!isSchema && !segments.every((p) => /^[a-z0-9-]+$/i.test(p))) {
    return Response.json({ detail: "Invalid API path." }, { status: 400 });
  }
  const backend =
    process.env.API_BASE_URL ||
    "http://" + (process.env.API_BACKEND_HOSTPORT || "127.0.0.1:8000");
  const headers = new Headers();
  for (const key of ["content-type", "x-proofdeck", "sec-fetch-site"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  const token = request.cookies.get("proofdeck_workspace")?.value;
  if (token && /^[\w-]{1,100}$/.test(token))
    headers.set("cookie", "proofdeck_workspace=" + token);
  try {
    const init: RequestInit & { duplex: "half" } = {
      method: request.method,
      headers,
      cache: "no-store",
      duplex: "half",
      redirect: "manual",
      signal: AbortSignal.timeout(100000),
    };
    if (!["GET", "HEAD"].includes(request.method)) init.body = request.body;
    const upstream = await fetch(
      backend.replace(/\/$/, "") +
        "/api/" +
        segments.join("/") +
        request.nextUrl.search,
      init,
    );
    const outgoing = new Headers({
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
    });
    for (const key of [
      "content-type",
      "content-disposition",
      "set-cookie",
      "retry-after",
    ]) {
      const value = upstream.headers.get(key);
      if (value) outgoing.set(key, value);
    }
    return new Response(upstream.body, {
      status: upstream.status,
      headers: outgoing,
    });
  } catch {
    return Response.json(
      { detail: "The document service is unavailable. Please try again." },
      { status: 503 },
    );
  }
}
export { forward as GET, forward as POST, forward as PUT, forward as DELETE };
