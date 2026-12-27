import React, { useState } from "react";
import { CAPTURE } from "../../data/homeContent";
import { subscriberRecord } from "../../lib/subscribe";

/* ── Email capture ──────────────────────────────────────────────────
   Used by both conversion paths. `intent` distinguishes a low-friction
   checklist download from a high-intent assessment follow-up, so the two
   are never mixed in the same list.                                  */
export default function SubscribeForm({ intent = "checklist", score = null, compact = false }) {
  const [email, setEmail] = useState("");
  const [state, setState] = useState("idle"); // idle | sending | done | error
  const [message, setMessage] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    const value = email.trim();

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      setState("error");
      setMessage("Enter a valid email address.");
      return;
    }

    setState("sending");
    setMessage("");

    // Loaded on submit so the Supabase SDK never weighs down the public pages.
    let supabase = null;
    try {
      ({ supabase } = await import("../../data/supabaseClient"));
    } catch {
      supabase = null;
    }
    if (!supabase) {
      setState("error");
      setMessage("Subscriptions are unavailable right now. Try again shortly.");
      return;
    }

    let error;
    try {
      ({ error } = await supabase.from("subscribers").insert(subscriberRecord({ email: value, intent, sourcePath: window.location.pathname, score })));
    } catch {
      setState("error");
      setMessage("We couldn't save that. Try again in a moment.");
      return;
    }

    // A repeat address is a success from the reader's point of view.
    if (error && error.code !== "23505") {
      setState("error");
      setMessage("We couldn't save that. Try again in a moment.");
      return;
    }

    setState("done");
    setMessage("Your request was saved. Email delivery is not yet enabled.");
  };

  if (state === "done") {
    return (
      <p className="cap-done" role="status">
        <span aria-hidden="true">✓</span> {message}
      </p>
    );
  }

  return (
    <form className={`cap-form ${compact ? "cap-form-compact" : ""}`} onSubmit={submit} noValidate>
      <label className="sr-only" htmlFor={`email-${intent}`}>Email address</label>
      <input
        id={`email-${intent}`}
        className="cap-input"
        type="email"
        inputMode="email"
        autoComplete="email"
        placeholder={CAPTURE.placeholder}
        value={email}
        onChange={(e) => { setEmail(e.target.value); if (state === "error") setState("idle"); }}
        aria-invalid={state === "error"}
        aria-describedby={state === "error" ? `err-${intent}` : undefined}
      />
      <button className="pub-btn pub-btn-primary" type="submit" disabled={state === "sending"}>
        {state === "sending" ? "Sending…" : CAPTURE.cta}
      </button>
      {state === "error" && (
        <p className="cap-error" id={`err-${intent}`} role="alert">{message}</p>
      )}
    </form>
  );
}
