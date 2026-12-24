import { createParser } from "eventsource-parser";
import { apiRequest, ApiError } from "@/lib/api";
import type { InterviewStatus } from "@/types/api";

type Events = {
  stage: { stage: number; name: string };
  status: { text: string };
  token: { text: string };
  done: { message_id: number; interview_status: InterviewStatus };
  error: { code: number; message: string };
};

type StreamEvent = { [K in keyof Events]: { event: K; data: Events[K] } }[keyof Events];

export async function postStream(
  path: string,
  json: unknown,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
) {
  const response = await apiRequest(path, { method: "POST", json, signal });
  if (!response.body || !response.headers.get("content-type")?.includes("text/event-stream")) {
    throw new Error("服务器未返回面试事件流");
  }
  let finished = false;
  const parser = createParser({ onEvent: ({ event, data }) => {
    const frame = { event, data: JSON.parse(data) } as StreamEvent;
    if (frame.event === "error") throw new ApiError(frame.data.message, frame.data.code, 0);
    if (frame.event === "done") finished = true;
    onEvent(frame);
  } });
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parser.feed(value);
    }
    if (!finished) throw new Error("连接中断，正在同步已保存的对话");
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}
