import React from "react";
import { Send } from "lucide-react";

interface PromptInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  disabled: boolean;
}

const PRESETS = [
  { label: "LOW (Factual)", prompt: "What is a Python variable?" },
  {
    label: "MEDIUM (Coding)",
    prompt: "Write a Python function to find duplicate elements in a list and explain its time complexity.",
  },
  {
    label: "HIGH (Architecture)",
    prompt: "Design a scalable distributed task scheduling system with fault tolerance, load balancing, and failure recovery.",
  },
];

export const PromptInput: React.FC<PromptInputProps> = ({
  value,
  onChange,
  onSubmit,
  disabled,
}) => {
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!disabled && value.trim()) {
        onSubmit();
      }
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!disabled && value.trim()) {
      onSubmit();
    }
  };

  return (
    <div className="chat-composer">
      <div className="preset-row">
        <span style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginRight: 4 }}>
          Presets:
        </span>
        {PRESETS.map((p) => (
          <button
            key={p.label}
            type="button"
            className="preset-chip"
            disabled={disabled}
            onClick={() => onChange(p.prompt)}
          >
            {p.label}
          </button>
        ))}
      </div>

      <form className="composer-form" onSubmit={handleFormSubmit}>
        <textarea
          className="composer-textarea"
          placeholder="Ask a question... (Press Enter to send, Shift+Enter for new line)"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          rows={2}
        />
        <button
          type="submit"
          className="btn btn-primary"
          disabled={disabled || !value.trim()}
          style={{ height: 46, padding: "0 18px" }}
        >
          {disabled ? <span className="spinner" /> : <Send size={15} />}
          <span>{disabled ? "Routing..." : "Send"}</span>
        </button>
      </form>
    </div>
  );
};
