import { useState } from "react";
import styles from "./Chat.module.css";

export default function Composer({ busy, onSend }: { busy: boolean; onSend: (text: string) => void }) {
  const [text, setText] = useState("");

  function submit() {
    if (busy || !text.trim()) return;
    onSend(text.trim());
    setText("");
  }

  return (
    <form
      className={styles.composer}
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <textarea
        aria-label="Message"
        placeholder="Ask about your Jira work…"
        rows={2}
        maxLength={8000}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            submit();
          }
        }}
      />
      <button type="submit" className={styles.send} disabled={busy || !text.trim()}>
        Send
      </button>
    </form>
  );
}
