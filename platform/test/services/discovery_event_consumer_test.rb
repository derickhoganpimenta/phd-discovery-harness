# frozen_string_literal: true

require "test_helper"

class DiscoveryEventConsumerTest < ActiveSupport::TestCase
  setup do
    @run = discovery_runs(:running)
    @broadcasts = []
  end

  test "handle_progress broadcasts log events" do
    DiscoveryEventBroadcaster.stub(:broadcast_log, ->(run_id, log) {
      @broadcasts << { kind: :log, run_id: run_id, log: log }
    }) do
      DiscoveryEventConsumer.handle_message(
        "discovery.progress",
        {
          "discovery_run_id" => @run.id,
          "event" => "log",
          "log" => {
            "id" => 1,
            "level" => "info",
            "event_type" => "navigation",
            "message" => "Visited /members"
          }
        }
      )
    end

    assert_equal 1, @broadcasts.size
    assert_equal :log, @broadcasts.first[:kind]
    assert_equal @run.id, @broadcasts.first[:run_id]
  end

  test "handle_progress broadcasts status events" do
    DiscoveryEventBroadcaster.stub(:broadcast_status, ->(run_id, payload) {
      @broadcasts << { kind: :status, run_id: run_id, payload: payload }
    }) do
      DiscoveryEventConsumer.handle_message(
        "discovery.progress",
        {
          "discovery_run_id" => @run.id,
          "event" => "status",
          "run_status" => "running",
          "target_status" => "discovering"
        }
      )
    end

    payload = @broadcasts.first[:payload]
    assert payload[:active]
    assert_not payload[:finished]
    assert_equal "running", payload[:run_status]
  end

  test "handle_terminal broadcasts finished status" do
    DiscoveryEventBroadcaster.stub(:broadcast_finished, ->(_run, _target) {
      @broadcasts << { kind: :finished }
    }) do
      DiscoveryEventConsumer.handle_message(
        "discovery.completed",
        { "discovery_run_id" => discovery_runs(:one).id }
      )
    end

    assert_equal 1, @broadcasts.size
    assert_equal :finished, @broadcasts.first[:kind]
  end

  test "start is a no-op during asset precompile" do
    previous = ENV["SECRET_KEY_BASE_DUMMY"]
    ENV["SECRET_KEY_BASE_DUMMY"] = "1"
    begin
      DiscoveryEventConsumer.instance_variable_set(:@thread, nil)
      DiscoveryEventConsumer.start
      assert_nil DiscoveryEventConsumer.instance_variable_get(:@thread)
    ensure
      if previous
        ENV["SECRET_KEY_BASE_DUMMY"] = previous
      else
        ENV.delete("SECRET_KEY_BASE_DUMMY")
      end
    end
  end
end
