package com.pilot.applet;

import com.pilot.json.Json;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Map;

final class ApiClient {
    private final String documentBase;
    private final String backendUrl;
    private final String sessionToken;

    ApiClient(String documentBase, String backendUrl, String sessionToken) {
        this.documentBase = documentBase == null || documentBase.isEmpty() ? "http://localhost:8080/" : documentBase;
        this.backendUrl = backendUrl == null || backendUrl.isEmpty() ? "/api" : backendUrl;
        this.sessionToken = sessionToken == null ? "" : sessionToken;
    }

    Map<String, Object> get(String path) {
        return request("GET", path, null);
    }

    Map<String, Object> post(String path, Map<String, Object> body) {
        return request("POST", path, body);
    }

    Map<String, Object> put(String path, Map<String, Object> body) {
        return request("PUT", path, body);
    }

    Map<String, Object> delete(String path) {
        return request("DELETE", path, null);
    }

    private Map<String, Object> request(String method, String path, Map<String, Object> body) {
        HttpURLConnection connection = null;
        try {
            URL url = new URL(absolute(path));
            connection = (HttpURLConnection) url.openConnection();
            connection.setRequestMethod(method);
            connection.setRequestProperty("Accept", "application/json");
            if (!sessionToken.isEmpty()) {
                connection.setRequestProperty("Authorization", "Bearer " + sessionToken);
            }
            if (body != null) {
                byte[] payload = Json.stringify(body).getBytes(StandardCharsets.UTF_8);
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                OutputStream os = connection.getOutputStream();
                os.write(payload);
                os.close();
            }
            InputStream stream = connection.getResponseCode() >= 400
                ? connection.getErrorStream()
                : connection.getInputStream();
            String text = read(stream);
            if (text == null || text.isEmpty()) {
                return Json.map("ok", Boolean.TRUE);
            }
            return Json.object(text);
        } catch (Exception ex) {
            return Json.map("error", ex.getMessage());
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    private String absolute(String path) {
        if (path.startsWith("http://") || path.startsWith("https://")) {
            return path;
        }
        String combined = backendUrl;
        if (combined.endsWith("/") && path.startsWith("/")) {
            combined = combined.substring(0, combined.length() - 1) + path;
        } else if (!combined.endsWith("/") && !path.startsWith("/")) {
            combined = combined + "/" + path;
        } else {
            combined = combined + path;
        }
        try {
            return new URL(new URL(documentBase), combined).toString();
        } catch (Exception ex) {
            return combined;
        }
    }

    private static String read(InputStream stream) throws Exception {
        if (stream == null) {
            return "";
        }
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[4096];
        int n;
        while ((n = stream.read(buffer)) >= 0) {
            out.write(buffer, 0, n);
        }
        return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }
}
