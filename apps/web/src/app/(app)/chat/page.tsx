"use client";

import { useCallback, useEffect, useState } from "react";
import { Brain, Loader2, Plus, Sparkles, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { PageLoading } from "@/components/shared/loading-state";
import { ErrorState } from "@/components/shared/error-state";
import { useAuthStore } from "@/stores/auth-store";
import { useChatStore } from "@/stores/chat-store";
import { chatApi } from "@/lib/api/chat";
import type { ChatMessage, ChatSession } from "@/types";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { format } from "date-fns";

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  return (
    <div className={cn("flex", isUser ? "justify-end" : "justify-start")}>
      <div
        className={cn(
          "max-w-[75%] rounded-2xl px-4 py-3 text-sm",
          isUser
            ? "bg-forest text-off-white"
            : "bg-white border border-forest/10 shadow-sm",
        )}
      >
        {!isUser && (
          <div className="flex items-center gap-1.5 mb-1">
            <Sparkles className="h-3 w-3 text-lime" />
            <span className="text-xs font-semibold text-forest">Coach</span>
          </div>
        )}
        <p className="whitespace-pre-wrap">{message.content}</p>
        {message.sources && message.sources.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-2">
            {message.sources.map((s) => (
              <Badge key={s.id} variant="outline" className="text-xs">
                {s.title}
              </Badge>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function ChatPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const sessions = useChatStore((s) => s.sessions);
  const activeSessionId = useChatStore((s) => s.activeSessionId);
  const setSessions = useChatStore((s) => s.setSessions);
  const setActiveSession = useChatStore((s) => s.setActiveSession);
  const addSession = useChatStore((s) => s.addSession);
  const memoryEnabled = useChatStore((s) => s.memoryEnabled);
  const setMemoryEnabled = useChatStore((s) => s.setMemoryEnabled);
  const setModalOpen = useChatStore((s) => s.setModalOpen);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSessions = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await chatApi.listSessions(accessToken);
      setSessions(data);
      if (data.length > 0 && !activeSessionId) {
        setActiveSession(data[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversations");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeSessionId, setSessions, setActiveSession]);

  useEffect(() => {
    fetchSessions();
  }, [fetchSessions]);

  const handleNewSession = async () => {
    if (!accessToken) return;
    try {
      const session = await chatApi.createSession(accessToken);
      addSession(session);
      setModalOpen(true);
    } catch {
      toast.error("Failed to create conversation");
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    if (!accessToken) return;
    try {
      await chatApi.deleteSession(accessToken, sessionId);
      const updated = sessions.filter((s) => s.id !== sessionId);
      setSessions(updated);
      setActiveSession(updated[0]?.id ?? null);
      toast.success("Conversation deleted");
    } catch {
      toast.error("Failed to delete conversation");
    }
  };

  const activeSession = sessions.find((s) => s.id === activeSessionId);

  if (loading) return <PageLoading />;
  if (error) return <ErrorState message={error} onRetry={fetchSessions} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Coach Chat</h1>
          <p className="page-subtitle">
            Your AI health coach with memory and source citations
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="hidden sm:flex items-center gap-2">
            <Brain className="h-4 w-4 text-forest/50" />
            <Label htmlFor="chat-memory" className="text-sm">Memory</Label>
            <Switch
              id="chat-memory"
              checked={memoryEnabled}
              onCheckedChange={setMemoryEnabled}
            />
          </div>
          <Button variant="accent" onClick={handleNewSession}>
            <Plus className="h-4 w-4" />
            New Chat
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-4 min-h-[60vh]">
        <div className="lg:col-span-1 space-y-2">
          {sessions.length === 0 ? (
            <p className="text-sm text-charcoal/50 p-4 text-center">
              No conversations yet. Start a new chat!
            </p>
          ) : (
            sessions.map((session: ChatSession) => (
              <button
                key={session.id}
                onClick={() => setActiveSession(session.id)}
                className={cn(
                  "w-full text-left rounded-xl px-4 py-3 text-sm transition-colors group",
                  activeSessionId === session.id
                    ? "bg-forest text-lime"
                    : "hover:bg-forest/5 text-charcoal",
                )}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium truncate">{session.title}</span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteSession(session.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
                <p className="text-xs opacity-60 mt-0.5">
                  {format(new Date(session.updated_at), "MMM d, h:mm a")}
                </p>
              </button>
            ))
          )}
        </div>

        <div className="lg:col-span-3 rounded-2xl border border-forest/10 bg-white flex flex-col min-h-[50vh]">
          {activeSession ? (
            <>
              <ScrollArea className="flex-1 p-6">
                <div className="space-y-4">
                  {activeSession.messages.map((msg) => (
                    <MessageBubble key={msg.id} message={msg} />
                  ))}
                  {activeSession.messages.length === 0 && (
                    <div className="text-center py-16">
                      <Sparkles className="h-10 w-10 text-lime mx-auto mb-3" />
                      <p className="font-display text-lg font-bold text-forest">
                        Start a conversation
                      </p>
                      <p className="text-sm text-charcoal/50 mt-1">
                        Ask about nutrition, workouts, or your health goals
                      </p>
                      <Button
                        variant="accent"
                        className="mt-4"
                        onClick={() => setModalOpen(true)}
                      >
                        Open Coach
                      </Button>
                    </div>
                  )}
                </div>
              </ScrollArea>
              <div className="border-t border-forest/10 p-4">
                <Button
                  variant="accent"
                  className="w-full"
                  onClick={() => setModalOpen(true)}
                >
                  <Sparkles className="h-4 w-4" />
                  Continue in Coach Modal
                </Button>
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center flex-1 py-16">
              <Loader2 className="h-8 w-8 text-forest/30 mb-4" />
              <p className="text-charcoal/50">Select or start a conversation</p>
              <Button variant="accent" className="mt-4" onClick={handleNewSession}>
                <Plus className="h-4 w-4" />
                New Chat
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
