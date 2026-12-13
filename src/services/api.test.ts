import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, getApiBaseUrl } from "./api";

const storage = new Map<string, string>();
beforeEach(() => {
  storage.clear();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => storage.set(key, value),
    removeItem: (key: string) => storage.delete(key),
    clear: () => storage.clear(),
  });
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe("API service", () => {
  it("uses a browser override for the API origin and removes trailing slashes", () => {
    localStorage.setItem("documind-api-url", "https://api.example.test///");
    expect(getApiBaseUrl()).toBe("https://api.example.test");
  });

  it("reports FastAPI detail errors instead of treating failed requests as success", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "Not available" }), {
      status: 503,
      headers: { "Content-Type": "application/json" },
    })));
    await expect(api.health()).rejects.toMatchObject({ name: "ApiError", message: "Not available", status: 503 });
  });

  it("accepts a successful empty response for mutation endpoints", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    await expect(api.deleteDocument("doc /1")).resolves.toBeUndefined();
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/documents/doc%20%2F1"),
      expect.objectContaining({ method: "DELETE" }),
    );
  });

  it("rejects malformed JSON from a successful API response", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("not-json", { status: 200 })));
    await expect(api.health()).rejects.toBeInstanceOf(ApiError);
  });

  it("creates and deletes conversations through the FastAPI routes", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ id: "conversation-1", title: "New conversation" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ deleted: true, id: "conversation-1" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(api.createConversation()).resolves.toMatchObject({ id: "conversation-1" });
    await expect(api.deleteConversation("conversation-1")).resolves.toMatchObject({ deleted: true, id: "conversation-1" });

    expect(fetchMock).toHaveBeenNthCalledWith(1, expect.stringContaining("/api/conversations"), expect.objectContaining({ method: "POST" }));
    expect(fetchMock).toHaveBeenNthCalledWith(2, expect.stringContaining("/api/chat/conversations/conversation-1"), expect.objectContaining({ method: "DELETE" }));
  });

  it("preserves backend citations from summary and comparison responses", async () => {
    const citations = [{ document_id: "doc-1", document_name: "policy.txt", page: 2, excerpt: "Evidence", quote: "Evidence" }];
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ document_id: "doc-1", summary: "Summary", citations, generated_by: "ollama" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ comparison: "Comparison", citations, abstained: false }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(api.summarize("doc-1")).resolves.toMatchObject({ summary: "Summary", citations });
    await expect(api.compare(["doc-1", "doc-2"])).resolves.toMatchObject({ comparison: "Comparison", citations });

    expect(JSON.parse(fetchMock.mock.calls[0][1].body as string)).toEqual({ document_id: "doc-1" });
    expect(JSON.parse(fetchMock.mock.calls[1][1].body as string)).toEqual({ document_ids: ["doc-1", "doc-2"] });
  });
});
