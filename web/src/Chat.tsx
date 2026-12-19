// The chat: a list of messages, a text box and a Send button.
// The list lives only in this page: refreshing clears it. What XHR itself remembers is kept by
// the API; typing "reset" clears that.
import { useState, type FormEvent } from "react";
import { MAX_MESSAGE_LENGTH, sendMessage, UserError, type PayslipCard as Card } from "./api";
import PayslipCard from "./PayslipCard";
import ReplyText from "./ReplyText";

// payslip: the card under a reply to a payslip question (T2.8).
type Message = { from: "You" | "XHR"; text: string; payslip?: Card };

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  // Runs for both the Send button and the Enter key, because they are in a <form>.
  async function handleSubmit(event: FormEvent) {
    event.preventDefault(); // stop the browser from reloading the page
    if (sending || text.trim() === "") return;

    const before = messages;
    const withMine: Message[] = [...before, { from: "You", text }];
    setMessages(withMine);
    setText("");
    setError("");
    setSending(true);
    try {
      const { reply, payslip } = await sendMessage(text);
      setMessages([...withMine, { from: "XHR", text: reply, payslip }]);
    } catch (problem) {
      // Put the text back in the box, so the user can try again without retyping.
      setMessages(before);
      setText(text);
      setError(problem instanceof UserError ? problem.message : "Please try again.");
    } finally {
      setSending(false);
    }
  }

  return (
    <section aria-label="Chat">
      <ul aria-label="Messages" aria-live="polite">
        {messages.map((message, index) => (
          <li key={index}>
            <strong>{message.from}:</strong>{" "}
            {message.from === "XHR" ? (
              <ReplyText text={message.text} />
            ) : (
              // The worker's own text keeps its line breaks, and is never read as a list.
              <span style={{ whiteSpace: "pre-wrap" }}>{message.text}</span>
            )}
            {message.payslip && <PayslipCard card={message.payslip} />}
          </li>
        ))}
      </ul>
      {sending && <p role="status">sending...</p>}
      {error && <p role="alert">{error}</p>}
      <form onSubmit={handleSubmit}>
        <input
          aria-label="Message"
          placeholder="Type a message"
          autoComplete="off"
          maxLength={MAX_MESSAGE_LENGTH}
          value={text}
          readOnly={sending}
          onChange={(event) => setText(event.target.value)}
        />
        <button type="submit" disabled={sending || text.trim() === ""}>
          Send
        </button>
      </form>
    </section>
  );
}
