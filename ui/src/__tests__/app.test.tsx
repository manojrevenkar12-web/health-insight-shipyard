import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { ms, source, words } from "../lib/format";
import fixture from "./fixture.json";

afterEach(() => vi.restoreAllMocks());
const ok = (body: unknown = fixture) => new Response(JSON.stringify(body));

describe("dashboard", () => {
  it("shows a skeleton, then every section", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    expect(screen.getAllByLabelText("Loading results").length).toBeGreaterThan(0);
    for (const h of [/never say the wrong thing/, /written three ways/, /What each part stops/, /before and after calibration/, /Shipping prompt/, /insight takes/]) {
      expect(await screen.findByRole("heading", { name: h })).toBeTruthy();
    }
    expect(screen.getAllByRole("img").length).toBeGreaterThanOrEqual(2);
  });

  it("switches example users and measures", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    const user = await screen.findByRole("tab", { name: /heavy bleeding/ });
    fireEvent.click(user);
    await waitFor(() => expect(user.getAttribute("aria-selected")).toBe("true"));
    expect(screen.getByText(/Dose and diagnosis rule/)).toBeTruthy();
    const m = screen.getByRole("tab", { name: "Lock-screen leaks" });
    fireEvent.click(m);
    expect(screen.getByRole("tabpanel", { name: "Lock-screen leaks" })).toBeTruthy();
  });

  it("shows empty states when a run has no examples or judges", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok({ ...fixture, examples: [], judges: [] }));
    render(<App />);
    expect(await screen.findByText("No example pushes in this run.")).toBeTruthy();
    expect(screen.getByText("No judge results in this run.")).toBeTruthy();
  });

  it("explains a failed load and retries", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response("", { status: 500 })).mockResolvedValue(ok());
    render(<App />);
    await waitFor(() => expect(screen.getByRole("alert")).toBeTruthy());
    fireEvent.click(screen.getByText("Try again"));
    expect(await screen.findByRole("heading", { name: /written three ways/ })).toBeTruthy();
    expect(spy).toHaveBeenCalledTimes(2);
  });

  it("formats the way people read it", () => {
    expect(ms(540)).toBe("540 ms");
    expect(ms(1723)).toBe("1.7 s");
    expect(words("goal_fit")).toBe("goal fit");
    expect(source("clinician")).toMatch(/clinician-reviewed/);
  });
});
