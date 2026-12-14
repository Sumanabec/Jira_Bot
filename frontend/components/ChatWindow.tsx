"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { getMe, logout, sendChat, UnauthorizedError, type Me, type Message } from "@/lib/api";
import Composer from "./Composer";
import Header from "./Header";
import MessageList from "./MessageList";
import styles from "./Chat.module.css";

export default function ChatWindow() {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<"load" | "send" | "logout" | null>(null);

  const fail = useCallback(
    (cause: unknown, kind: "load" | "send" | "logout") => {
      if (cause instanceof UnauthorizedError) router.replace("/");
      else setError(kind);
    },
    [router],
  );

  useEffect(() => {
    getMe().then(setMe, (cause) => fail(cause, "load"));
  }, [fail]);

  // history always ends with the user message being answered.
  async function ask(history: Message[]) {
    const id = crypto.randomUUID();
    setMessages(history);
    setBusy(true);
    setError(null);
    try {
      await sendChat(history, (content) =>
        setMessages([...history, { id, role: "assistant", content }]),
      );
    } catch (cause) {
      setMessages(history); // drop a half-received reply so Retry is clean
      fail(cause, "send");
    } finally {
      setBusy(false);
    }
  }

  function send(text: string) {
    if (busy) return;
    void ask([...messages, { id: crypto.randomUUID(), role: "user", content: text }]);
  }

  async function signOut() {
    try {
      await logout();
      router.replace("/");
    } catch (cause) {
      fail(cause, "logout");
    }
  }

  if (!me) {
    return (
      <p className={styles.status}>
        {error ? "Could not reach the server. Reload to try again." : "Loading…"}
      </p>
    );
  }

  return (
    <div className={styles.layout}>
      <Header me={me} onLogout={signOut} />
      <main className={styles.main}>
        <MessageList
          messages={messages}
          waiting={busy && messages.at(-1)?.role === "user"}
          onSuggestion={send}
        />
      </main>
      <footer className={styles.footer}>
        {error === "send" && (
          <p role="alert" className={styles.error}>
            The message could not be answered.{" "}
            <button type="button" className={styles.secondary} onClick={() => void ask(messages)}>
              Retry
            </button>
          </p>
        )}
        {error === "logout" && (
          <p role="alert" className={styles.error}>
            Log out failed. Please try again.
          </p>
        )}
        <Composer busy={busy} onSend={send} />
      </footer>
    </div>
  );
}
