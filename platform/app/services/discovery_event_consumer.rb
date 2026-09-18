# frozen_string_literal: true

class DiscoveryEventConsumer
  TOPICS = %w[
    discovery.progress
    discovery.completed
    discovery.failed
    discovery.blocked
  ].freeze

  GROUP_ID = "platform-discovery-events"

  class << self
    def start
      return if Rails.env.test?
      return if ENV["DISCOVERY_EVENT_CONSUMER"] == "false"
      return if ENV["SECRET_KEY_BASE_DUMMY"].present?
      return if @thread&.alive?

      @thread = Thread.new { run_forever }
    end

    def handle_message(topic, payload)
      case topic
      when "discovery.progress"
        handle_progress(payload)
      when "discovery.completed", "discovery.failed", "discovery.blocked"
        handle_terminal(payload)
      end
    end

    def handle_progress(payload)
      run_id = payload["discovery_run_id"]
      return unless run_id

      case payload["event"]
      when "log"
        DiscoveryEventBroadcaster.broadcast_log(run_id, payload["log"])
      when "status"
        DiscoveryEventBroadcaster.broadcast_status(
          run_id,
          {
            run_status: payload["run_status"],
            target_status: payload["target_status"],
            active: %w[pending running].include?(payload["run_status"]),
            finished: false,
            error_message: payload["error_message"]
          }
        )
      end
    end

    def handle_terminal(payload)
      run = DiscoveryRun.find_by(id: payload["discovery_run_id"])
      return unless run

      run.reload
      target = run.target_system.reload
      DiscoveryEventBroadcaster.broadcast_finished(run, target)
    end

    private

    def run_forever
      loop do
        Rails.logger.info("[DiscoveryEventConsumer] Listening on #{TOPICS.join(', ')}")
        consume
      rescue StandardError => e
        Rails.logger.error("[DiscoveryEventConsumer] #{e.class}: #{e.message}")
        Rails.logger.error(e.backtrace.first(5).join("\n"))
      ensure
        sleep 5
      end
    end

    def consume
      brokers = ENV.fetch("KAFKA_BROKERS", "localhost:9092").split(",")
      kafka = Kafka.new(brokers, client_id: "platform-discovery-consumer")
      consumer = kafka.consumer(group_id: GROUP_ID)

      TOPICS.each do |topic|
        consumer.subscribe(topic, start_from_beginning: false)
      end

      consumer.each_message do |message|
        Rails.application.executor.wrap do
          handle_message(message.topic, JSON.parse(message.value))
        end
      rescue StandardError => e
        Rails.logger.error("[DiscoveryEventConsumer] message error: #{e.class}: #{e.message}")
      end
    ensure
      consumer&.stop
      kafka&.close
    end
  end
end
