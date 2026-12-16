FROM eclipse-temurin:8-jdk AS applet
WORKDIR /build
COPY src/common ./src/common
COPY src/applet ./src/applet
RUN mkdir -p out \
 && javac -source 1.8 -target 1.8 -d out \
      src/common/com/pilot/json/Json.java \
      src/applet/com/pilot/applet/*.java \
 && jar cf /pilot-applet.jar -C out .

FROM eclipse-temurin:17-jdk AS server
WORKDIR /build
COPY src/common ./src/common
COPY src/server ./src/server
RUN mkdir -p out \
 && javac --release 17 -d out \
      src/common/com/pilot/json/Json.java \
      src/server/com/pilot/server/*.java \
 && jar cfe /server.jar com.pilot.server.Main -C out .

FROM eclipse-temurin:17-jre
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*
COPY web /app/web
COPY --from=applet /pilot-applet.jar /app/web/pilot-applet.jar
COPY --from=server /server.jar /app/server.jar
ENV PORT=8080 WEB_ROOT=/app/web
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD curl -fsS http://localhost:8080/up || exit 1
CMD ["java", "-jar", "/app/server.jar"]
