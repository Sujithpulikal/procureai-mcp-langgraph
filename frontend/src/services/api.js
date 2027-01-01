export const money = (n) => "₹" + Number(n).toLocaleString("en-IN");
export const when = (s) =>
  new Date(s).toLocaleString("en-IN", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
export async function api(path, data, onEvent) {
  const res = await fetch("/api/" + path, {
    method: data ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + sessionStorage.token,
    },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    if (res.status === 401 && path !== "login") {
      sessionStorage.clear();
      location.reload();
    }
    const info = await res.json().catch(() => ({}));
    throw new Error(
      typeof info.detail === "string"
        ? info.detail
        : "Unable to process this request.",
    );
  }
  if (!onEvent) return res.json();
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "",
    doneFlag = false;
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop();
    for (const b of blocks) {
      if (!b.startsWith("data: ")) continue;
      const update = JSON.parse(b.slice(6));
      if (update.error) throw new Error(update.error);
      if (update.record) doneFlag = true;
      onEvent(update);
    }
  }
  if (!doneFlag)
    throw new Error(
      "The connection closed. Refresh your history to check the request.",
    );
}
