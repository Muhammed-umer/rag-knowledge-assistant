import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
const mocks = vi.hoisted(() => ({ list: vi.fn(), remove: vi.fn(), push: vi.fn() }));
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => ({ push: mocks.push }), useSearchParams: () => ({ get: () => null }) }));
vi.mock("@/lib/conversation-api", () => ({ listConversations: mocks.list, deleteConversation: mocks.remove }));
import { Sidebar } from "@/components/layout/Sidebar";

beforeEach(() => {
  vi.clearAllMocks();
  mocks.list.mockResolvedValue({ items: [{ id: "chat-1", title: "My PDF question" }] });
});

describe("conversation deletion", () => {
  it("asks inside the app and deletes only after confirmation", async () => {
    mocks.remove.mockResolvedValue(undefined);
    render(<Sidebar />);
    await screen.findByText("My PDF question");
    fireEvent.click(screen.getByTitle("Delete conversation"));
    const dialog = screen.getByRole("alertdialog", { name: "Delete conversation?" });
    expect(mocks.remove).not.toHaveBeenCalled();
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete conversation" }));
    await waitFor(() => expect(screen.queryByText("My PDF question")).not.toBeInTheDocument());
    expect(mocks.remove).toHaveBeenCalledWith("chat-1");
    expect(screen.getByText("Your workspace")).toBeInTheDocument();
    expect(screen.queryByText("Local development")).not.toBeInTheDocument();
  });

  it("cancels without deleting", async () => {
    render(<Sidebar />);
    await screen.findByText("My PDF question");
    fireEvent.click(screen.getByTitle("Delete conversation"));
    fireEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Cancel" }));
    expect(mocks.remove).not.toHaveBeenCalled();
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("shows a failure in the dialog instead of a browser alert", async () => {
    mocks.remove.mockRejectedValue(new Error("Couldn't delete the conversation."));
    render(<Sidebar />);
    await screen.findByText("My PDF question");
    fireEvent.click(screen.getByTitle("Delete conversation"));
    fireEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Delete conversation" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Couldn't delete the conversation.");
    expect(screen.getByRole("alertdialog")).toBeInTheDocument();
  });
});
