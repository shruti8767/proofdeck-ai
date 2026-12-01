let session: Promise<void> | undefined;
export async function checked(response: Response) {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(
      typeof body.detail === "string"
        ? body.detail
        : "The request could not be completed.",
    );
  }
  return response;
}
export function workspace() {
  if (!session)
    session = fetch("/api/session", {
      method: "POST",
      headers: { "X-ProofDeck": "studio" },
    })
      .then(checked)
      .then(() => {})
      .catch((error) => {
        session = undefined;
        throw error;
      });
  return session;
}
export async function raw(path: string, method = "GET", body?: unknown) {
  await workspace();
  const options = {
    method,
    headers: { "X-ProofDeck": "studio", "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store" as const,
  };
  let response = await fetch("/api/" + path, options);
  if (response.status === 401) {
    session = undefined;
    await workspace();
    response = await fetch("/api/" + path, options);
  }
  return checked(response);
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  return (await raw(path, method, body)).json();
}
export function message(e: unknown) {
  return e instanceof Error ? e.message : "Something went wrong. Try again.";
}
export async function download(id: string, revision: number, title: string) {
  const blob = await (
    await raw("presentations/" + id + "/export?revision=" + revision, "POST")
  ).blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download =
    (title.replace(/[<>:"/\\|?*]/g, "").trim() || "Presentation") + ".pptx";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
