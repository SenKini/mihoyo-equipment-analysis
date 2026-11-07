/** 唯一 HTTP 出口：统一前缀、错误转成可读中文。 */

const PREFIX = "/api/v1";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

function readDetailMessage(message: string): string {
  const atLeast = message.match(/greater than or equal to (-?\d+(?:\.\d+)?)/);
  if (atLeast) return `数值不能小于 ${atLeast[1]}`;
  const atMost = message.match(/less than or equal to (-?\d+(?:\.\d+)?)/);
  if (atMost) return `数值不能大于 ${atMost[1]}`;
  if (message.includes("valid integer")) return "要填整数";
  if (message.includes("valid number")) return "要填数字";
  return message;
}

async function parseError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string | { msg?: string }[] };
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail.map((d) => readDetailMessage(d.msg ?? "")).join("；");
    }
  } catch {
    /* 非 JSON 响应，退回状态码 */
  }
  if (response.status >= 500) return "服务端出错了，详见 logs/app.log";
  return `请求失败（${response.status}）`;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(PREFIX + path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) throw new ApiError(await parseError(response), response.status);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
