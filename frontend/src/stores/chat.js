/**
 * 聊天状态：会话 / 消息 / SSE 流式对话
 */
import { defineStore } from "pinia";
import { api } from "../api/client";

export const useChatStore = defineStore("chat", {
  state: () => ({
    chatMessages: [],
    activeSessionId: null,
  }),

  actions: {
    setActiveSession(sessionId) {
      this.activeSessionId = sessionId;
    },

    async fetchMessages(storyId, sessionId) {
      this.chatMessages = await api.get(
        `/api/stories/${storyId}/sessions/${sessionId}/messages`
      );
      this.activeSessionId = sessionId;
    },

    async sendMessage(storyId, payload) {
      if (!this.activeSessionId) return;

      const body = typeof payload === "string" ? { content: payload } : payload;
      const timestamp = new Date().toISOString();
      const userTempId = `temp-user-${Date.now()}`;
      const assistantTempId = `temp-assistant-${Date.now()}`;

      // 乐观更新：先插入临时消息
      this.chatMessages.push({
        id: userTempId, role: "user", content: body.content,
        message_type: "text", created_at: timestamp,
      });
      this.chatMessages.push({
        id: assistantTempId, role: "assistant", content: "",
        message_type: "text", created_at: timestamp, streaming: true,
      });

      try {
        const response = await fetch(
          `/api/stories/${storyId}/sessions/${this.activeSessionId}/messages/stream`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }
        );

        if (!response.ok || !response.body) {
          throw new Error("Stream request failed");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const parts = buffer.split("\n\n");
          buffer = parts.pop() || "";

          for (const part of parts) {
            const line = part.split("\n").find((item) => item.startsWith("data:"));
            if (!line) continue;

            const event = JSON.parse(line.slice(5).trim());

            if (event.type === "user") {
              const msg = this.chatMessages.find((m) => m.id === userTempId);
              if (msg) msg.id = event.id;
            } else if (event.type === "delta") {
              const msg = this.chatMessages.find((m) => m.id === assistantTempId);
              if (msg) msg.content += event.content;
            } else if (event.type === "done") {
              const msg = this.chatMessages.find((m) => m.id === assistantTempId);
              if (msg) {
                msg.id = event.id;
                msg.streaming = false;
              }
            }
          }
        }
      } catch {
        const msg = this.chatMessages.find((m) => m.id === assistantTempId);
        if (msg) {
          msg.content = "本次回复生成失败，请稍后重试。";
          msg.streaming = false;
        }
      }
    },

    async createSession(storyId, payload) {
      const session = await api.post(`/api/stories/${storyId}/sessions`, payload);
      this.activeSessionId = session.id;
      this.chatMessages = [];
      return session;
    },

    async appendMessageToScript(storyId, messageId) {
      await api.post(`/api/stories/${storyId}/append-message-to-script/${messageId}`);
    },
  },
});
