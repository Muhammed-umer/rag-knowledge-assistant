"use client";

import React, { useEffect, useId, useRef } from "react";
import { AlertTriangle, Loader2 } from "lucide-react";

interface ConfirmationDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  busy?: boolean;
  error?: string | null;
  onConfirm: () => void;
  onClose: () => void;
}

export function ConfirmationDialog({
  open, title, description, confirmLabel = "Delete", busy = false, error, onConfirm, onClose,
}: ConfirmationDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const cancelButton = useRef<HTMLButtonElement>(null);
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    const element = dialog.current;
    if (!open || !element) return;
    const previousFocus = document.activeElement;
    if (!element.open) element.showModal();
    cancelButton.current?.focus();
    return () => {
      if (element.open) element.close();
      if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus();
    };
  }, [open]);

  if (!open) return null;

  return <dialog
    ref={dialog}
    role="alertdialog"
    aria-labelledby={titleId}
    aria-describedby={descriptionId}
    aria-busy={busy}
    onCancel={(event) => { event.preventDefault(); if (!busy) onClose(); }}
    onClick={(event) => { if (event.target === event.currentTarget && !busy) onClose(); }}
    className="m-auto w-[calc(100%-2rem)] max-w-md rounded-2xl border border-line bg-surface p-0 text-ink shadow-2xl backdrop:bg-black/40 backdrop:backdrop-blur-sm"
  >
    <div className="p-5 sm:p-6">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-danger-line bg-danger-soft text-danger">
        <AlertTriangle className="h-5 w-5" aria-hidden="true" />
      </div>
      <h2 id={titleId} className="text-lg font-semibold">{title}</h2>
      <p id={descriptionId} className="mt-2 break-words text-sm leading-relaxed text-muted">{description}</p>
      {error && <div role="alert" className="mt-4 rounded-xl border border-danger-line bg-danger-soft/50 p-3 text-sm text-danger">{error}</div>}
      <div className="mt-6 flex justify-end gap-3">
        <button ref={cancelButton} type="button" disabled={busy} onClick={onClose}
          className="rounded-xl border border-line px-4 py-2.5 text-sm font-medium hover:bg-hover disabled:cursor-not-allowed disabled:opacity-50">
          Cancel
        </button>
        <button type="button" disabled={busy} onClick={onConfirm}
          className="inline-flex items-center gap-2 rounded-xl bg-danger px-4 py-2.5 text-sm font-medium text-white hover:brightness-90 disabled:cursor-not-allowed disabled:opacity-60">
          {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
          {busy ? "Deleting…" : confirmLabel}
        </button>
      </div>
    </div>
  </dialog>;
}
