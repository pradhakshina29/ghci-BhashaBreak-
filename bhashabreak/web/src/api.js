async function send(path, body, type = "application/json") {
  let response;
  try {
    response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": type, "X-BhashaBreak": "1" },
      body: type === "application/json" ? JSON.stringify(body) : body,
    });
  } catch {
    throw new Error("The BhashaBreak server is not running. Start it with: python app/server.py");
  }
  if (!response.ok) {
    const answer = await response.json().catch(() => ({}));
    throw new Error(typeof answer.detail === "string" ? answer.detail : "The BhashaBreak server did not answer. Start it with: python app/server.py");
  }
  return response;
}

export const post = async (path, body, type) => (await send(path, body, type)).json();
export const postForAudio = async (path, body) => (await send(path, body)).blob();

/** What can run live here. null means that only the saved study is available. */
export async function getStatus() {
  try {
    const response = await fetch("/api/status");
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}
