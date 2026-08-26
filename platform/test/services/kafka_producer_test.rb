# frozen_string_literal: true

require "test_helper"

class KafkaProducerTest < ActiveSupport::TestCase
  test "request_discovery! publishes discovery payload" do
    run = discovery_runs(:one)
    delivered = {}

    fake_kafka = Class.new do
      define_method(:initialize) { @delivered = {} }
      attr_reader :delivered

      define_method(:deliver_message) do |payload, topic:|
        @delivered[:topic] = topic
        @delivered[:payload] = JSON.parse(payload)
        true
      end

      define_method(:close) { true }
    end.new

    Kafka.stub(:new, fake_kafka) do
      KafkaProducer.request_discovery!(run)
    end

    assert_equal "discovery.requested", fake_kafka.delivered[:topic]
    assert_equal run.id, fake_kafka.delivered[:payload]["discovery_run_id"]
    assert_equal run.target_system.slug, fake_kafka.delivered[:payload]["slug"]
  end

  test "reload_gateway! publishes gateway reload payload" do
    fake_kafka = Class.new do
      define_method(:initialize) { @delivered = {} }
      attr_reader :delivered

      define_method(:deliver_message) do |payload, topic:|
        @delivered[:topic] = topic
        @delivered[:payload] = JSON.parse(payload)
        true
      end

      define_method(:close) { true }
    end.new

    Kafka.stub(:new, fake_kafka) do
      KafkaProducer.reload_gateway!("pilot-app")
    end

    assert_equal "gateway.reload", fake_kafka.delivered[:topic]
    assert_equal "pilot-app", fake_kafka.delivered[:payload]["slug"]
  end
end
