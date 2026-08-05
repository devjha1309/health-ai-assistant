"use client";

import { create } from "zustand";
import type { ChatMessage, ChatSession } from "@/types";

interface ChatState {
  sessions: ChatSession[];
  activeSessionId: string | null;
  isModalOpen: boolean;
  isStreaming: boolean;
  memoryEnabled: boolean;
  setModalOpen: (open: boolean) => void;
  setStreaming: (streaming: boolean) => void;
  setMemoryEnabled: (enabled: boolean) => void;
  setActiveSession: (sessionId: string | null) => void;
  setSessions: (sessions: ChatSession[]) => void;
  addSession: (session: ChatSession) => void;
  updateSession: (sessionId: string, updates: Partial<ChatSession>) => void;
  addMessage: (sessionId: string, message: ChatMessage) => void;
  updateLastMessage: (sessionId: string, content: string) => void;
  appendToLastMessage: (sessionId: string, chunk: string) => void;
  setMessageSources: (
    sessionId: string,
    messageId: string,
    sources: ChatMessage["sources"],
  ) => void;
}

export const useChatStore = create<ChatState>()((set, get) => ({
  sessions: [],
  activeSessionId: null,
  isModalOpen: false,
  isStreaming: false,
  memoryEnabled: true,
  setModalOpen: (open) => set({ isModalOpen: open }),
  setStreaming: (streaming) => set({ isStreaming: streaming }),
  setMemoryEnabled: (enabled) => set({ memoryEnabled: enabled }),
  setActiveSession: (sessionId) => set({ activeSessionId: sessionId }),
  setSessions: (sessions) => set({ sessions }),
  addSession: (session) =>
    set((state) => ({
      sessions: [session, ...state.sessions],
      activeSessionId: session.id,
    })),
  updateSession: (sessionId, updates) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === sessionId ? { ...s, ...updates } : s,
      ),
    })),
  addMessage: (sessionId, message) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === sessionId
          ? { ...s, messages: [...s.messages, message] }
          : s,
      ),
    })),
  updateLastMessage: (sessionId, content) =>
    set((state) => ({
      sessions: state.sessions.map((s) => {
        if (s.id !== sessionId || s.messages.length === 0) return s;
        const messages = [...s.messages];
        messages[messages.length - 1] = {
          ...messages[messages.length - 1],
          content,
        };
        return { ...s, messages };
      }),
    })),
  appendToLastMessage: (sessionId, chunk) => {
    const state = get();
    const session = state.sessions.find((s) => s.id === sessionId);
    if (!session || session.messages.length === 0) return;
    const last = session.messages[session.messages.length - 1];
    state.updateLastMessage(sessionId, last.content + chunk);
  },
  setMessageSources: (sessionId, messageId, sources) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === sessionId
          ? {
              ...s,
              messages: s.messages.map((m) =>
                m.id === messageId ? { ...m, sources } : m,
              ),
            }
          : s,
      ),
    })),
}));
