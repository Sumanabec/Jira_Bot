export type Me = {
  name: string;
  avatarUrl: string | null;
  site: { name: string; url: string };
};

export type Message = { id: string; role: "user" | "assistant"; content: string };

const MAX_HISTORY = 50;
const MAX_LENGTH = 8000; // matches the backend limit

export class UnauthorizedError extends Error {}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(path, init);
  if (response.status === 401) throw new UnauthorizedError();
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response;
}

export async function getMe(): Promise<Me> {
  return (await request("/api/auth/me")).json();
}

export async function logout(): Promise<void> {
  await request("/api/auth/logout", { method: "POST" });
}

/** Sends the conversation and calls onText with the reply as it grows. */
export async function sendChat(history: Message[], onText: (text: string) => void): Promise<void> {
  const messages = history
    .slice(-MAX_HISTORY)
    .map(({ role, content }) => ({ role, content: content.slice(0, MAX_LENGTH) }));
  const response = await request("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });

  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let text = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    text += value;
    onText(text);
  }
  if (!text) throw new Error("Empty reply");
}
