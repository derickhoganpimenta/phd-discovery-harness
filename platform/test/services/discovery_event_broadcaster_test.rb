# frozen_string_literal: true

require "test_helper"

class DiscoveryEventBroadcasterTest < ActiveSupport::TestCase
  setup do
    @run = discovery_runs(:one)
    @target = target_systems(:one)
    @broadcasts = []
  end

  test "stream_for names channel by run id" do
    assert_equal "discovery_run_#{@run.id}", DiscoveryEventBroadcaster.stream_for(@run.id)
  end

  test "broadcast_log sends log payload" do
    log = { id: 99, level: "info", event_type: "navigation", message: "Visited /members" }

    ActionCable.server.stub(:broadcast, ->(stream, payload) {
      @broadcasts << { stream: stream, payload: payload }
    }) do
      DiscoveryEventBroadcaster.broadcast_log(@run.id, log)
    end

    assert_equal 1, @broadcasts.size
    assert_equal "discovery_run_#{@run.id}", @broadcasts.first[:stream]
    assert_equal "log", @broadcasts.first[:payload][:type]
    assert_equal log, @broadcasts.first[:payload][:log]
  end

  test "broadcast_finished sends terminal status" do
    ActionCable.server.stub(:broadcast, ->(stream, payload) {
      @broadcasts << { stream: stream, payload: payload }
    }) do
      DiscoveryEventBroadcaster.broadcast_finished(@run, @target)
    end

    payload = @broadcasts.first[:payload]
    assert_equal "status", payload[:type]
    assert payload[:finished]
    assert_not payload[:active]
    assert_equal @run.status, payload[:run_status]
    assert_equal @target.status, payload[:target_status]
  end
end
