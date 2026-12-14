import { useEffect, useRef } from "react";
import type { Message } from "@/lib/api";
import styles from "./Chat.module.css";

const SUGGESTIONS = [
  "Show my open issues",
  "Summarize the current sprint",
  "What is blocked right now?",
];

export default function MessageList({
  messages,
  waiting,
  onSuggestion,
}: {
  messages: Message[];
  waiting: boolean;
  onSuggestion: (text: string) => void;
}) {
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, waiting]);

  if (messages.length === 0) {
    return (
      <div className={styles.empty}>
        <h2>What would you like to know?</h2>
        {SUGGESTIONS.map((text) => (
          <button key={text} type="button" className={styles.secondary} onClick={() => onSuggestion(text)}>
            {text}
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className={styles.messages} role="log" aria-live="polite">
      {messages.map((m) => (
        <div key={m.id} className={m.role === "user" ? styles.mine : styles.theirs}>
          {m.content}
        </div>
      ))}
      {waiting && <div className={styles.theirs}>Thinking…</div>}
      <div ref={end} />
    </div>
  );
}
