"use client";

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="rounded-xl border-2 border-danger/30 bg-red-50 p-6 text-center">
      <p className="mb-4 text-danger">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="rounded-lg bg-primary px-4 py-2 font-medium text-white hover:bg-secondary"
        >
          Retry
        </button>
      )}
    </div>
  );
}
