package com.pilot.server;

import java.nio.file.Path;

public final class Main {
    public static void main(String[] args) throws Exception {
        int port = Integer.parseInt(env("PORT", "8080"));
        Path webRoot = Path.of(env("WEB_ROOT", "web")).toAbsolutePath();
        Server.start(port, webRoot);
        System.out.println("PhD Pilot Java Applet listening on http://0.0.0.0:" + port);
        System.out.println("Web root: " + webRoot);
        Thread.currentThread().join();
    }

    private static String env(String name, String fallback) {
        String value = System.getenv(name);
        return value == null || value.isBlank() ? fallback : value;
    }
}
