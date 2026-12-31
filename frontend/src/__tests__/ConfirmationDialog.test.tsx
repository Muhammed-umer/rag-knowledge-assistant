import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ConfirmationDialog } from "@/components/ui/ConfirmationDialog";

describe("confirmation dialog keyboard and pending state", () => {
  it("focuses Cancel and allows Escape before work starts", () => {
    const close = vi.fn();
    render(<ConfirmationDialog open title="Delete item?" description="This cannot be undone." onConfirm={vi.fn()} onClose={close} />);
    expect(screen.getByRole("button", { name: "Cancel" })).toHaveFocus();
    fireEvent(screen.getByRole("alertdialog"), new Event("cancel", { cancelable: true }));
    expect(close).toHaveBeenCalledOnce();
  });

  it("blocks dismissal and repeat submission while deletion is pending", () => {
    const close = vi.fn();
    const confirm = vi.fn();
    render(<ConfirmationDialog open busy title="Delete item?" description="This cannot be undone." onConfirm={confirm} onClose={close} />);
    expect(screen.getByRole("button", { name: "Cancel" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Deleting…" })).toBeDisabled();
    fireEvent(screen.getByRole("alertdialog"), new Event("cancel", { cancelable: true }));
    fireEvent.click(screen.getByRole("button", { name: "Deleting…" }));
    expect(close).not.toHaveBeenCalled();
    expect(confirm).not.toHaveBeenCalled();
  });
});
