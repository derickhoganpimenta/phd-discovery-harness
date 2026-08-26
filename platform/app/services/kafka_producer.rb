# frozen_string_literal: true

class KafkaProducer
  TOPICS = {
    discovery_requested: "discovery.requested",
    gateway_reload: "gateway.reload"
  }.freeze

  def self.publish(topic, payload)
    brokers = ENV.fetch("KAFKA_BROKERS", "localhost:9092").split(",")
    kafka = Kafka.new(brokers, client_id: "harness-platform")
    kafka.deliver_message(payload.to_json, topic: topic)
    kafka.close
  rescue Kafka::Error => e
    Rails.logger.error("[KafkaProducer] #{e.message}")
    raise
  end

  def self.request_discovery!(discovery_run)
    publish(TOPICS[:discovery_requested], {
      discovery_run_id: discovery_run.id,
      target_system_id: discovery_run.target_system_id,
      slug: discovery_run.target_system.slug
    })
  end

  def self.reload_gateway!(slug)
    publish(TOPICS[:gateway_reload], { slug: slug })
  end
end
