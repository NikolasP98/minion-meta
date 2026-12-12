/** Authenticate a private exact Gateway over its own loopback before paired smoke. */
import { readFileSync } from "node:fs";
import WebSocket from "ws";

const ws = new WebSocket("ws://127.0.0.1:18891", { origin: "http://127.0.0.1:5199" });
let ended = false;
const deadline = setTimeout(() => {
  ended = true;
  ws.terminate();
  process.exitCode = 1;
  console.error("authenticated private Gateway health deadline elapsed");
}, 8000);

ws.on("error", error => {
  ended = true;
  clearTimeout(deadline);
  if (error.code === "ECONNREFUSED" && error.address === "127.0.0.1" && error.port === 18891) {
    console.log(JSON.stringify({ status: "starting" }));
    return;
  }
  console.error(error.message);
  process.exitCode = 1;
});

ws.on("close", () => {
  if (ended) return;
  clearTimeout(deadline);
  console.error("private Gateway closed before authenticated health");
  process.exitCode = 1;
});

let version;
ws.on("message", bytes => {
  const frame = JSON.parse(bytes.toString());
  if (frame.type === "event" && frame.event === "connect.challenge") {
    ws.send(JSON.stringify({ type: "req", id: "connect", method: "connect", params: {
      minProtocol: 3, maxProtocol: 3,
      client: { id: "minion-control-ui", version: "fixture", platform: "linux", mode: "webchat" },
      role: "operator", scopes: ["operator.read"], auth: { token: readFileSync("/bridge/token", "utf8").trim() },
    }}));
    return;
  }
  if (frame.type !== "res") return;
  if (frame.id === "connect") {
    if (!frame.ok || frame.payload.protocol !== 3 || typeof frame.payload.server?.version !== "string") {
      throw new Error("private Gateway did not authenticate protocol 3");
    }
    version = frame.payload.server.version;
    ws.send(JSON.stringify({ type: "req", id: "health", method: "health", params: {} }));
    return;
  }
  if (frame.id === "health") {
    if (!frame.ok || !version) throw new Error("private Gateway authenticated health failed");
    ended = true;
    clearTimeout(deadline);
    console.log(JSON.stringify({ status: "authenticated", version }));
    ws.close();
  }
});
