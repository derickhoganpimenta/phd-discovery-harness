# frozen_string_literal: true

class ApiAccessEventConsumer
  TOPIC = "api.access"
  GROUP_ID = "platform-api-access-events"

  class << self
    def start
      return if Rails.env.test?
      return if ENV["API_ACCESS_EVENT_CONSUMER"] == "false"
      return if ENV["SECRET_KEY_BASE_DUMMY"].present?
      return if @thread&.alive?

      @thread = Thread.new { run_forever }
    end

    def handle_message(payload)
      return unless payload["event"] == "log"

      slug = payload["target_system_slug"]
      log = payload["log"]
      return if slug.blank? || log.blank?

      stored = ApiAccessLogBuffer.append(slug, log)
      ApiAccessEventBroadcaster.broadcast_log(slug, serialize_log(stored))
    end

    private

    def run_forever
      loop do
        Rails.logger.info("[ApiAccessEventConsumer] Listening on #{TOPIC}")
        consume
      rescue StandardError => e
        Rails.logger.error("[ApiAccessEventConsumer] #{e.class}: #{e.message}")
        Rails.logger.error(e.backtrace.first(5).join("\n"))
      ensure
        sleep 5
      end
    end

    def serialize_log(log)
      {
        id: log[:id],
        level: log[:level],
        event_type: log[:event_type],
        message: log[:message],
        method: log[:method],
        path: log[:path],
        http_status: log[:http_status],
        duration_ms: log[:duration_ms],
        cache_hit: log[:cache_hit],
        session_subject: log[:session_subject],
        platform_key_prefix: log[:platform_key_prefix],
        client_ip: log[:client_ip],
        created_at: log[:created_at]
      }
    end

    def consume
      brokers = ENV.fetch("KAFKA_BROKERS", "localhost:9092").split(",")
      kafka = Kafka.new(brokers, client_id: "platform-api-access-consumer")
      consumer = kafka.consumer(group_id: GROUP_ID)
      consumer.subscribe(TOPIC, start_from_beginning: false)

      consumer.each_message do |message|
        Rails.application.executor.wrap do
          handle_message(JSON.parse(message.value))
        end
      rescue StandardError => e
        Rails.logger.error("[ApiAccessEventConsumer] message error: #{e.class}: #{e.message}")
      end
    ensure
      consumer&.stop
      kafka&.close
    end
  end
end
