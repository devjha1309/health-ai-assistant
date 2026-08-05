"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Brain,
  ImagePlus,
  Loader2,
  Mic,
  MicOff,
  Send,
  Sparkles,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { useChatStore } from "@/stores/chat-store";
import { useAuthStore } from "@/stores/auth-store";
import { chatApi } from "@/lib/api/chat";
import type { ChatMessage, ChatSource } from "@/types";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

function SourceChips({ sources }: { sources: ChatSource[] }) {
  if (!sources.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5 mt-2" aria-label="Sources">
      {sources.map((source) =>
        source.url ? (
          <a
            key={source.id}
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex"
          >
            <Badge variant="outline" className="text-xs hover:bg-forest/5">
              {source.title}
            </Badge>
          </a>
        ) : (
          <Badge key={source.id} variant="outline" className="text-xs">
            {source.title}
          </Badge>
        ),
      )}
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  return (
    <div
      className={cn("flex", isUser ? "justify-end" : "justify-start")}
      role={isUser ? undefined : "article"}
      aria-label={isUser ? undefined : "Coach message"}
    >
      <div
        className={cn(
          "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed",
          isUser
            ? "bg-forest text-off-white rounded-br-md"
            : "bg-white border border-forest/10 text-charcoal rounded-bl-md shadow-sm",
        )}
      >
        {!isUser && (
          <div className="flex items-center gap-1.5 mb-1.5">
            <Sparkles className="h-3.5 w-3.5 text-forest" aria-hidden="true" />
            <span className="text-xs font-semibold text-forest">VitaCoach</span>
          </div>
        )}
        {message.imagePreviewUrl && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={message.imagePreviewUrl}
            alt="Uploaded meal photo"
            className={cn(
              "mb-2 max-h-48 w-full rounded-xl object-cover",
              isUser ? "ring-1 ring-white/20" : "ring-1 ring-forest/10",
            )}
          />
        )}
        <p className="whitespace-pre-wrap">{message.content}</p>
        {!isUser && message.sources && (
          <SourceChips sources={message.sources} />
        )}
      </div>
    </div>
  );
}

export function AgentModal() {
  const isOpen = useChatStore((s) => s.isModalOpen);
  const setModalOpen = useChatStore((s) => s.setModalOpen);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const setStreaming = useChatStore((s) => s.setStreaming);
  const memoryEnabled = useChatStore((s) => s.memoryEnabled);
  const setMemoryEnabled = useChatStore((s) => s.setMemoryEnabled);
  const sessions = useChatStore((s) => s.sessions);
  const activeSessionId = useChatStore((s) => s.activeSessionId);
  const addSession = useChatStore((s) => s.addSession);
  const addMessage = useChatStore((s) => s.addMessage);
  const appendToLastMessage = useChatStore((s) => s.appendToLastMessage);
  const setMessageSources = useChatStore((s) => s.setMessageSources);
  const setSessions = useChatStore((s) => s.setSessions);
  const setActiveSession = useChatStore((s) => s.setActiveSession);

  const accessToken = useAuthStore((s) => s.accessToken);
  const [input, setInput] = useState("");
  const [pendingImage, setPendingImage] = useState<File | null>(null);
  const [pendingPreview, setPendingPreview] = useState<string | null>(null);
  const [isListening, setIsListening] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const stickToBottomRef = useRef(true);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<SpeechRecognition | null>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const previouslyFocusedRef = useRef<HTMLElement | null>(null);

  const activeSession = sessions.find((s) => s.id === activeSessionId);
  const messages = activeSession?.messages ?? [];

  useEffect(() => {
    if (!isOpen) return;
    previouslyFocusedRef.current = document.activeElement as HTMLElement | null;
    const timer = window.setTimeout(() => {
      closeButtonRef.current?.focus();
    }, 50);

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setModalOpen(false);
        return;
      }
      if (event.key !== "Tab" || !dialogRef.current) return;
      const focusable = dialogRef.current.querySelectorAll<HTMLElement>(
        'button:not([disabled]), [href], textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
      );
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown);
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = previousOverflow;
      previouslyFocusedRef.current?.focus?.();
    };
  }, [isOpen, setModalOpen]);

  useEffect(() => {
    if (!isOpen || !accessToken) return;
    chatApi
      .listSessions(accessToken)
      .then(async (data) => {
        setSessions(data);
        const nextId = activeSessionId ?? data[0]?.id ?? null;
        if (nextId) {
          setActiveSession(nextId);
          try {
            const history = await chatApi.getMessages(accessToken, nextId);
            setSessions(
              data.map((session) =>
                session.id === nextId ? { ...session, messages: history } : session,
              ),
            );
          } catch {
            // Keep empty local transcript if history fetch fails.
          }
        }
      })
      .catch(() => {
        // sessions will be created on first message
      });
  }, [isOpen, accessToken, activeSessionId, setSessions, setActiveSession]);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el || !stickToBottomRef.current) return;
    el.scrollTop = el.scrollHeight;
  }, [messages, isStreaming]);

  const handleMessagesScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    stickToBottomRef.current = distanceFromBottom < 80;
  };

  useEffect(() => {
    return () => {
      if (pendingPreview) URL.revokeObjectURL(pendingPreview);
    };
  }, [pendingPreview]);

  const clearPendingImage = useCallback(() => {
    if (pendingPreview) URL.revokeObjectURL(pendingPreview);
    setPendingImage(null);
    setPendingPreview(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }, [pendingPreview]);

  const ensureSession = useCallback(async (): Promise<string> => {
    if (activeSessionId) return activeSessionId;
    if (!accessToken) throw new Error("Not authenticated");
    const session = await chatApi.createSession(accessToken);
    addSession(session);
    return session.id;
  }, [activeSessionId, accessToken, addSession]);

  const consumeStream = useCallback(
    async (
      response: Response,
      sessionId: string,
      assistantMessageId: string,
    ) => {
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      if (!reader) throw new Error("No response stream");

      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";

        for (const line of lines) {
          const chunk = chatApi.parseStreamChunk(line);
          if (!chunk) continue;
          if (chunk.type === "content") {
            appendToLastMessage(sessionId, chunk.data as string);
          } else if (chunk.type === "sources") {
            setMessageSources(
              sessionId,
              assistantMessageId,
              chunk.data as ChatSource[],
            );
          }
        }
      }
    },
    [appendToLastMessage, setMessageSources],
  );

  const sendMessage = useCallback(async () => {
    if ((!input.trim() && !pendingImage) || !accessToken || isStreaming) return;

    const content = input.trim();
    const imageFile = pendingImage;
    const imagePreview = pendingPreview;
    setInput("");
    clearPendingImage();
    stickToBottomRef.current = true;

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: imageFile
        ? content
          ? `📷 Meal photo\n${content}`
          : "📷 Meal photo — please analyze this meal"
        : content,
      imagePreviewUrl: imagePreview ?? undefined,
      created_at: new Date().toISOString(),
    };

    const assistantMessage: ChatMessage = {
      id: `assistant-${Date.now()}`,
      role: "assistant",
      content: "",
      created_at: new Date().toISOString(),
    };

    let sessionId: string | null = null;
    try {
      sessionId = await ensureSession();
      addMessage(sessionId, userMessage);
      addMessage(sessionId, assistantMessage);
      setStreaming(true);

      const response = imageFile
        ? await chatApi.streamMealImage(
            accessToken,
            sessionId,
            imageFile,
            content || undefined,
          )
        : await chatApi.streamMessage(
            accessToken,
            sessionId,
            content,
            memoryEnabled,
          );

      await consumeStream(response, sessionId, assistantMessage.id);
    } catch (error) {
      const message =
        error instanceof TypeError
          ? "Could not reach the API. Make sure the API is running on http://localhost:8000."
          : error instanceof Error
            ? error.message
            : "Failed to send message";
      toast.error(message);
      if (sessionId) {
        appendToLastMessage(sessionId, `\n\nError: ${message}`);
      }
    } finally {
      setStreaming(false);
    }
  }, [
    input,
    pendingImage,
    pendingPreview,
    accessToken,
    isStreaming,
    clearPendingImage,
    ensureSession,
    addMessage,
    setStreaming,
    memoryEnabled,
    consumeStream,
    appendToLastMessage,
  ]);

  const onPickImage = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      toast.error("Please choose an image file");
      return;
    }
    if (file.size > 4 * 1024 * 1024) {
      toast.error("Image must be under 4MB");
      return;
    }
    if (pendingPreview) URL.revokeObjectURL(pendingPreview);
    setPendingImage(file);
    setPendingPreview(URL.createObjectURL(file));
  };

  const toggleVoice = useCallback(() => {
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
      return;
    }

    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      toast.error("Voice input is not supported in this browser");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0].transcript)
        .join("");
      setInput(transcript);
    };

    recognition.onerror = () => {
      toast.error("Voice recognition failed");
      setIsListening(false);
    };

    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  }, [isListening]);

  return (
    <>
      {!isOpen && (
        <Button
          type="button"
          variant="accent"
          onClick={() => setModalOpen(true)}
          aria-label="Open VitaCoach chat"
          className="fixed z-40 h-14 w-14 rounded-full p-0 shadow-lg bottom-20 right-4 sm:bottom-6 sm:right-6 lg:bottom-8 lg:right-8 [&_svg]:size-6"
        >
          <Sparkles className="h-6 w-6" aria-hidden="true" />
        </Button>
      )}

      <AnimatePresence>
        {isOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 bg-forest/40 backdrop-blur-[2px] sm:bg-forest/30"
              onClick={() => setModalOpen(false)}
              aria-hidden="true"
            />
            <motion.div
              ref={dialogRef}
              role="dialog"
              aria-modal="true"
              aria-labelledby="coach-dialog-title"
              aria-describedby="coach-dialog-description"
              initial={{ opacity: 0, y: 24, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 24, scale: 0.98 }}
              transition={{ type: "spring", damping: 26, stiffness: 320 }}
              onClick={(e) => e.stopPropagation()}
              className="fixed z-[60] flex flex-col overflow-hidden rounded-3xl border border-forest/10 bg-off-white shadow-2xl left-3 right-3 bottom-20 h-[min(72vh,640px)] sm:left-auto sm:right-6 sm:bottom-6 sm:w-[min(100vw-3rem,420px)] sm:h-[min(75vh,680px)] lg:right-8 lg:bottom-8"
            >
            <div className="flex shrink-0 items-center justify-between border-b border-forest/10 bg-white px-5 py-4">
              <div className="flex items-center gap-3">
                <div
                  className="flex h-10 w-10 items-center justify-center rounded-2xl bg-forest"
                  aria-hidden="true"
                >
                  <Sparkles className="h-5 w-5 text-lime" />
                </div>
                <div>
                  <h2
                    id="coach-dialog-title"
                    className="font-display text-lg font-bold text-forest"
                  >
                    VitaCoach AI
                  </h2>
                  <p
                    id="coach-dialog-description"
                    className="text-xs text-muted"
                  >
                    Your personal health coach
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <div className="hidden sm:flex items-center gap-2">
                  <Brain className="h-4 w-4 text-forest/70" aria-hidden="true" />
                  <Label htmlFor="memory-toggle" className="text-xs text-muted">
                    Memory
                  </Label>
                  <Switch
                    id="memory-toggle"
                    checked={memoryEnabled}
                    onCheckedChange={setMemoryEnabled}
                    aria-describedby="memory-help"
                  />
                </div>
                <Button
                  ref={closeButtonRef}
                  variant="ghost"
                  size="icon"
                  onClick={() => setModalOpen(false)}
                  aria-label="Close coach chat"
                >
                  <X className="h-5 w-5" aria-hidden="true" />
                </Button>
              </div>
            </div>

            <div
              ref={scrollRef}
              onScroll={handleMessagesScroll}
              className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 py-4"
              aria-label="Conversation messages"
              tabIndex={0}
            >
              <div className="space-y-4">
                {messages.length === 0 && (
                  <div className="flex flex-col items-center justify-center py-12 text-center">
                    <Sparkles className="h-10 w-10 text-forest mb-3" aria-hidden="true" />
                    <p className="font-display text-lg font-bold text-forest mb-1">
                      How can I help you today?
                    </p>
                    <p className="text-sm text-muted max-w-xs">
                      Ask about nutrition, upload a meal photo, or get personalized advice.
                    </p>
                  </div>
                )}
                {messages.map((msg) => (
                  <MessageBubble key={msg.id} message={msg} />
                ))}
                {isStreaming && (
                  <div
                    className="flex items-center gap-2 text-sm text-muted"
                    role="status"
                    aria-live="polite"
                  >
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    Coach is thinking...
                  </div>
                )}
              </div>
            </div>

            <div className="shrink-0 border-t border-forest/10 bg-white p-4">
              {pendingPreview && (
                <div className="mb-3 flex items-center gap-3 rounded-2xl border border-forest/10 bg-off-white p-2">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={pendingPreview}
                    alt="Selected meal photo ready to send"
                    className="h-16 w-16 rounded-xl object-cover"
                  />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-forest">
                      {pendingImage?.name ?? "Meal photo"}
                    </p>
                    <p className="text-xs text-muted">
                      Ready to analyze foods, calories, and macros
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={clearPendingImage}
                    aria-label="Remove selected meal photo"
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                  </Button>
                </div>
              )}
              <div className="flex items-end gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="sr-only"
                  onChange={onPickImage}
                  aria-label="Choose meal photo"
                />
                <Button
                  variant="outline"
                  size="icon"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isStreaming}
                  className="shrink-0"
                  aria-label="Upload meal photo"
                >
                  <ImagePlus className="h-4 w-4" aria-hidden="true" />
                </Button>
                <Button
                  variant={isListening ? "accent" : "outline"}
                  size="icon"
                  onClick={toggleVoice}
                  className="shrink-0"
                  aria-label={isListening ? "Stop voice input" : "Start voice input"}
                  aria-pressed={isListening}
                >
                  {isListening ? (
                    <MicOff className="h-4 w-4" aria-hidden="true" />
                  ) : (
                    <Mic className="h-4 w-4" aria-hidden="true" />
                  )}
                </Button>
                <label htmlFor="coach-message" className="sr-only">
                  Message to VitaCoach
                </label>
                <Textarea
                  id="coach-message"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      void sendMessage();
                    }
                  }}
                  placeholder={
                    pendingImage
                      ? "Add a note (optional), then send..."
                      : "Ask your coach or upload a meal photo..."
                  }
                  className="min-h-[44px] max-h-32 resize-none"
                  rows={1}
                />
                <Button
                  variant="accent"
                  size="icon"
                  onClick={() => void sendMessage()}
                  disabled={(!input.trim() && !pendingImage) || isStreaming}
                  className="shrink-0"
                  aria-label="Send message"
                >
                  <Send className="h-4 w-4" aria-hidden="true" />
                </Button>
              </div>
              <p id="memory-help" className="mt-2 flex items-center gap-1 text-xs text-muted">
                <Brain className="h-3 w-3" aria-hidden="true" />
                {memoryEnabled
                  ? "Memory enabled — coach remembers your context"
                  : "Memory is off — turn it on to keep longer-term context"}
              </p>
            </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </>
  );
}
