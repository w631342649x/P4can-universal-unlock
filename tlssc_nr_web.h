// ── TLSSC 免重启网页接口（/api/tlssc-nr/*）─────────────────────
// 一个 GET 拿全量状态（开关 + 缓存 + 计数），一个 POST 改开关 / 清缓存。
// 主线 web_api.h 不改动：路由由主程序在 Wi-Fi 启动后、网页服务开始前注册。
#pragma once
static void httpTlsscNrStatus() {
  server.send(200, "application/json", tlsscNrStatusJson());
}

static void httpTlsscNrSet() {
  const char *note = "applied";
  // clear=1：清掉缓存的 0x331（换车或缓存脏了时用），不影响开关状态。
  if (server.hasArg("clear") && server.arg("clear").toInt() != 0) {
    if (!tlssNrClearCache(note)) { server.send(500, "application/json", "{\"ok\":false,\"error\":\"nvs-open-failed\"}"); return; }
    server.send(200, "application/json", tlsscNrStatusJson());
    return;
  }
  if (!server.hasArg("key") || !server.hasArg("enabled")) {
    server.send(400, "application/json", "{\"ok\":false,\"error\":\"missing key or enabled\"}");
    return;
  }
  const String key = server.arg("key");
  const bool value = server.arg("enabled").toInt() != 0;
  if (!tlssNrSet(key.c_str(), value, note)) {
    String j = "{\"ok\":false,\"error\":\"";
    j += note;
    j += "\",\"state\":";
    j += tlsscNrStatusJson();
    j += "}";
    server.send(500, "application/json", j);
    return;
  }
  String j = "{\"ok\":true,\"state\":";
  j += tlsscNrStatusJson();
  j += "}";
  server.send(200, "application/json", j);
}

static void tlsscNrRegisterRoutes() {
  server.on("/api/tlssc-nr/status", HTTP_GET, httpTlsscNrStatus);
  server.on("/api/tlssc-nr/set", HTTP_POST, httpTlsscNrSet);
}
